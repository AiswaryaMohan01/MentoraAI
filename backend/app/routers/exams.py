import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from ..database.connection import get_db
from ..models.user import User
from ..models.course import Course
from ..models.course_teacher import course_teachers
from ..models.exam import Exam, Question, Result
from ..schemas.exam import (
    ExamCreate, ExamResponse, QuestionCreate,
    QuestionResponse, ExamSubmit, ResultResponse,
)
from ..utils.security import get_current_user, require_teacher
from ..services.ai_service import generate_mcq_questions

router = APIRouter(prefix="/exams", tags=["Exams"])


@router.post("/create", response_model=ExamResponse, status_code=status.HTTP_201_CREATED)
def create_exam(
    course_id: int,
    exam_data: ExamCreate,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Teacher creates an exam for a course."""
    # Check if teacher has access to this course
    has_access = db.execute(
        course_teachers.select().where(
            course_teachers.c.course_id == course_id,
            course_teachers.c.teacher_id == teacher.id
        )
    ).first()
    
    if not has_access:
        raise HTTPException(status_code=404, detail="Course not found or access denied")

    exam = Exam(
        course_id=course_id,
        exam_title=exam_data.exam_title,
        exam_date=exam_data.exam_date,
        duration_minutes=exam_data.duration_minutes,
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return exam


@router.post("/{exam_id}/add-question", response_model=QuestionResponse, status_code=201)
def add_question(
    exam_id: int,
    question_data: QuestionCreate,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Teacher manually adds a question to an exam."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")

    # Check if teacher has access to this course
    has_access = db.execute(
        course_teachers.select().where(
            course_teachers.c.course_id == exam.course_id,
            course_teachers.c.teacher_id == teacher.id
        )
    ).first()
    
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")

    if question_data.correct_answer.upper() not in ["A", "B", "C", "D"]:
        raise HTTPException(status_code=400, detail="correct_answer must be A, B, C, or D")

    question = Question(
        exam_id=exam_id,
        question_text=question_data.question_text,
        option_a=question_data.option_a,
        option_b=question_data.option_b,
        option_c=question_data.option_c,
        option_d=question_data.option_d,
        correct_answer=question_data.correct_answer.upper(),
        marks=question_data.marks,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@router.post("/{exam_id}/generate-questions", response_model=List[QuestionResponse], status_code=201)
def ai_generate_questions(
    exam_id: int,
    topic: str,
    num_questions: int = 5,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """AI auto-generates MCQ questions for the exam."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")

    # Check if teacher has access to this course
    has_access = db.execute(
        course_teachers.select().where(
            course_teachers.c.course_id == exam.course_id,
            course_teachers.c.teacher_id == teacher.id
        )
    ).first()
    
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")
    
    course = db.query(Course).filter(Course.id == exam.course_id).first()

    try:
        generated = generate_mcq_questions(
            topic=topic,
            course_context=course.description or course.course_name,
            num_questions=num_questions,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")

    created = []
    for q in generated:
        question = Question(
            exam_id=exam_id,
            question_text=q["question_text"],
            option_a=q["option_a"],
            option_b=q["option_b"],
            option_c=q["option_c"],
            option_d=q["option_d"],
            correct_answer=q["correct_answer"].upper(),
            marks=q.get("marks", 1),
        )
        db.add(question)
        created.append(question)

    db.commit()
    for q in created:
        db.refresh(q)
    return created


@router.get("/course/{course_id}", response_model=List[ExamResponse])
def list_course_exams(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all exams for a course."""
    exams = db.query(Exam).filter(Exam.course_id == course_id).all()
    return exams


@router.get("/{exam_id}", response_model=ExamResponse)
def get_exam(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get exam details with questions (without correct answers for students)."""
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    return exam


@router.post("/submit", response_model=ResultResponse, status_code=201)
def submit_exam(
    submission: ExamSubmit,
    db: Session = Depends(get_db),
    student: User = Depends(get_current_user),
):
    """Student submits exam answers. Score is auto-calculated."""
    exam = db.query(Exam).filter(Exam.id == submission.exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")

    # Prevent duplicate submissions
    existing = db.query(Result).filter(
        Result.student_id == student.id,
        Result.exam_id == submission.exam_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Exam already submitted")

    questions = db.query(Question).filter(Question.exam_id == submission.exam_id).all()
    if not questions:
        raise HTTPException(status_code=400, detail="No questions found for this exam")

    # Auto-grade
    score = 0.0
    total_marks = sum(q.marks for q in questions)

    for question in questions:
        student_answer = submission.answers.get(str(question.id), "").upper()
        if student_answer == question.correct_answer.upper():
            score += question.marks

    result = Result(
        student_id=student.id,
        exam_id=submission.exam_id,
        score=score,
        total_marks=total_marks,
        answers=json.dumps(submission.answers),
    )
    db.add(result)
    db.commit()

    # Update ranks for all students in this exam
    _update_ranks(db, submission.exam_id)
    db.refresh(result)
    return result


def _update_ranks(db: Session, exam_id: int):
    """Recalculate rank for all students in an exam after each submission."""
    results = db.query(Result).filter(Result.exam_id == exam_id).order_by(
        Result.score.desc()
    ).all()
    for rank, result in enumerate(results, start=1):
        result.rank = rank
    db.commit()
