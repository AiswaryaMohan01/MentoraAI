from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..database.connection import get_db
from ..models.user import User
from ..models.course import Course, Enrollment
from ..models.material import Material
from ..models.exam import Exam, Result
from ..schemas.analytics import CourseAnalytics, StudentProgress, ExamStats
from ..utils.security import get_current_user, require_teacher
from typing import List

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/course/{course_id}", response_model=CourseAnalytics)
def course_analytics(
    course_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Comprehensive analytics for a course (teachers only)."""
    course = db.query(Course).filter(
        Course.id == course_id, Course.teacher_id == teacher.id
    ).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found or access denied")

    total_students = db.query(Enrollment).filter(Enrollment.course_id == course_id).count()
    total_materials = db.query(Material).filter(Material.course_id == course_id).count()
    total_exams = db.query(Exam).filter(Exam.course_id == course_id).count()

    # Average score across all exams in this course
    exam_ids = [e.id for e in db.query(Exam).filter(Exam.course_id == course_id).all()]
    avg_score = None
    top_scorer = None
    pass_rate = None

    if exam_ids:
        avg_result = db.query(func.avg(Result.score)).filter(
            Result.exam_id.in_(exam_ids)
        ).scalar()
        avg_score = round(float(avg_result), 2) if avg_result else None

        # Top scorer
        top_result = (
            db.query(Result, User)
            .join(User, Result.student_id == User.id)
            .filter(Result.exam_id.in_(exam_ids))
            .order_by(Result.score.desc())
            .first()
        )
        if top_result:
            top_scorer = top_result[1].name

        # Pass rate (score >= 50% of total_marks)
        all_results = db.query(Result).filter(Result.exam_id.in_(exam_ids)).all()
        if all_results:
            passed = sum(1 for r in all_results if r.total_marks > 0 and (r.score / r.total_marks) >= 0.5)
            pass_rate = round((passed / len(all_results)) * 100, 1)

    return CourseAnalytics(
        course_id=course_id,
        course_name=course.course_name,
        total_students=total_students,
        total_materials=total_materials,
        total_exams=total_exams,
        average_score=avg_score,
        top_scorer=top_scorer,
        exam_pass_rate=pass_rate,
    )


@router.get("/course/{course_id}/students", response_model=List[StudentProgress])
def student_progress(
    course_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Per-student progress breakdown for a course."""
    course = db.query(Course).filter(
        Course.id == course_id, Course.teacher_id == teacher.id
    ).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found or access denied")

    enrollments = db.query(Enrollment).filter(Enrollment.course_id == course_id).all()
    exam_ids = [e.id for e in db.query(Exam).filter(Exam.course_id == course_id).all()]

    progress = []
    for enrollment in enrollments:
        student = db.query(User).filter(User.id == enrollment.student_id).first()
        if not student:
            continue

        student_results = db.query(Result).filter(
            Result.student_id == student.id,
            Result.exam_id.in_(exam_ids),
        ).all() if exam_ids else []

        avg = 0.0
        if student_results:
            pct_scores = [
                (r.score / r.total_marks * 100) for r in student_results if r.total_marks > 0
            ]
            avg = round(sum(pct_scores) / len(pct_scores), 1) if pct_scores else 0.0

        best_rank = min((r.rank for r in student_results if r.rank), default=None)

        progress.append(StudentProgress(
            student_id=student.id,
            student_name=student.name,
            exams_taken=len(student_results),
            average_score=avg,
            rank=best_rank,
        ))

    return sorted(progress, key=lambda x: x.average_score, reverse=True)


@router.get("/exam/{exam_id}/stats", response_model=ExamStats)
def exam_stats(
    exam_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Detailed statistics for a specific exam."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")

    course = db.query(Course).filter(
        Course.id == exam.course_id, Course.teacher_id == teacher.id
    ).first()
    if not course:
        raise HTTPException(status_code=403, detail="Access denied")

    results = db.query(Result).filter(Result.exam_id == exam_id).all()
    if not results:
        return ExamStats(
            exam_id=exam_id,
            exam_title=exam.exam_title,
            total_submissions=0,
            average_score=0,
            highest_score=0,
            lowest_score=0,
            pass_rate=0,
        )

    scores_pct = [(r.score / r.total_marks * 100) for r in results if r.total_marks > 0]
    passed = sum(1 for s in scores_pct if s >= 50)

    return ExamStats(
        exam_id=exam_id,
        exam_title=exam.exam_title,
        total_submissions=len(results),
        average_score=round(sum(scores_pct) / len(scores_pct), 1),
        highest_score=round(max(scores_pct), 1),
        lowest_score=round(min(scores_pct), 1),
        pass_rate=round((passed / len(results)) * 100, 1),
    )
