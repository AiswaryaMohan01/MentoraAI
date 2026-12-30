"""
Dedicated Student API router.
All endpoints here are student-only (role=student enforced).
Covers: courses, materials, chat, exams, results, analytics.
"""
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database.connection import get_db
from ..models.user import User
from ..models.course import Course, Enrollment
from ..models.material import Material
from ..models.exam import Exam, Question, Result
from ..models.chat import ChatSession, ChatMessage
from ..schemas.course import CourseResponse, MaterialResponse
from ..schemas.exam import ExamResponse, QuestionResponse, ResultResponse, ExamSubmit
from ..schemas.chat import ChatQuery, ChatResponse
from ..utils.security import get_current_user
from ..services.rag_service import rag_service
from pydantic import BaseModel

router = APIRouter(prefix="/student", tags=["Student"])


# ── Dependency: ensure caller is a student ──────────────────────────────────

def require_student(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role.value != "student":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Student access required")
    return current_user


# ── Schemas local to student ─────────────────────────────────────────────────

class StudentAnalytics(BaseModel):
    total_enrolled: int
    courses_enrolled: int        # alias for total_enrolled
    exams_taken: int
    average_score: float
    best_score: float
    worst_score: float
    best_rank: Optional[int]
    pass_rate: float
    pass_count: int
    fail_count: int
    scores_over_time: List[dict]        # [{exam_title, score_pct, submitted_at}]
    per_course_avg: List[dict]          # [{course_name, avg_score}]


class PYQAnalysis(BaseModel):
    key_topics: List[str]
    difficulty_distribution: dict
    question_types: dict
    study_recommendations: List[str]
    important_concepts: List[str]


class ChatSessionItem(BaseModel):
    id: int
    title: str
    created_at: str

    class Config:
        from_attributes = True


class ChatSessionsByCourse(BaseModel):
    course_id: int
    course_name: str
    sessions: List[ChatSessionItem]


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: str

    class Config:
        from_attributes = True


# ── 1. Enrolled courses ───────────────────────────────────────────────────────

@router.get("/courses", response_model=List[CourseResponse])
def get_enrolled_courses(
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """All courses the student is enrolled in."""
    enrollments = db.query(Enrollment).filter(
        Enrollment.student_id == student.id
    ).all()
    ids = [e.course_id for e in enrollments]
    return db.query(Course).filter(Course.id.in_(ids)).all()


@router.get("/courses/available", response_model=List[CourseResponse])
def get_available_courses(
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """All courses not yet enrolled in."""
    enrolled_ids = [
        e.course_id for e in
        db.query(Enrollment).filter(Enrollment.student_id == student.id).all()
    ]
    return db.query(Course).filter(Course.id.notin_(enrolled_ids)).all()


@router.post("/courses/{course_id}/enroll", status_code=status.HTTP_201_CREATED)
def enroll(
    course_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """Enroll the student in a course."""
    if not db.query(Course).filter(Course.id == course_id).first():
        raise HTTPException(status_code=404, detail="Course not found")
    existing = db.query(Enrollment).filter(
        Enrollment.student_id == student.id,
        Enrollment.course_id == course_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already enrolled")
    db.add(Enrollment(student_id=student.id, course_id=course_id))
    db.commit()
    return {"message": "Enrolled successfully"}


# ── 2. Materials ──────────────────────────────────────────────────────────────

@router.get("/courses/{course_id}/materials", response_model=List[MaterialResponse])
def get_materials(
    course_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """Get all materials for an enrolled course."""
    _assert_enrolled(db, student.id, course_id)
    return db.query(Material).filter(Material.course_id == course_id).all()


# ── 3. AI Chat (RAG) ──────────────────────────────────────────────────────────

@router.post("/chat", response_model=ChatResponse)
def chat(
    query: ChatQuery,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """
    RAG-powered AI tutor with LLM.
    Pipeline: embed question → vector search → LLM generates contextual answer with citations.
    """
    if not query.course_id:
        raise HTTPException(status_code=400, detail="course_id is required")
    _assert_enrolled(db, student.id, query.course_id)

    if query.answer is not None:
        session = _get_or_create_session(
            db=db,
            student_id=student.id,
            course_id=query.course_id,
            session_id=query.session_id,
            title=query.question,
        )
        db.add_all([
            ChatMessage(
                session_id=session.id,
                student_id=student.id,
                course_id=query.course_id,
                role="user",
                content=query.question,
            ),
            ChatMessage(
                session_id=session.id,
                student_id=student.id,
                course_id=query.course_id,
                role="assistant",
                content=query.answer,
            ),
        ])
        db.commit()
        return ChatResponse(
            answer=query.answer,
            sources=[],
            course_id=query.course_id,
            session_id=session.id,
        )

    try:
        result = rag_service.query(
            question=query.question,
            course_id=query.course_id,
            chat_history=query.chat_history or [],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
        course_id=query.course_id,
    )


@router.get("/chat-sessions", response_model=List[ChatSessionsByCourse])
def list_chat_sessions(
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    rows = db.query(ChatSession, Course).join(
        Course, ChatSession.course_id == Course.id
    ).filter(ChatSession.student_id == student.id).order_by(
        ChatSession.created_at.desc()
    ).all()

    grouped: dict[int, dict] = {}
    for session, course in rows:
        if course.id not in grouped:
            grouped[course.id] = {
                "course_id": course.id,
                "course_name": course.course_name,
                "sessions": [],
            }
        grouped[course.id]["sessions"].append(
            ChatSessionItem(
                id=session.id,
                title=session.title or "Untitled",
                created_at=session.created_at.isoformat(),
            )
        )

    return list(grouped.values())


@router.get("/chat-sessions/{session_id}", response_model=List[ChatMessageOut])
def get_chat_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.student_id == student.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at.asc()).all()

    return [
        ChatMessageOut(
            id=m.id,
            role=m.role,
            content=m.content,
            created_at=m.created_at.isoformat(),
        )
        for m in messages
    ]


# ── 4. Exams ──────────────────────────────────────────────────────────────────

@router.get("/courses/{course_id}/exams", response_model=List[ExamResponse])
def get_exams(
    course_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """All exams for a course the student is enrolled in."""
    _assert_enrolled(db, student.id, course_id)
    return db.query(Exam).filter(Exam.course_id == course_id).all()


@router.get("/exams/{exam_id}", response_model=ExamResponse)
def get_exam_detail(
    exam_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """Get exam with questions (correct_answer hidden)."""
    exam = _get_exam_or_404(db, exam_id)
    _assert_enrolled(db, student.id, exam.course_id)

    # Check not already submitted
    already = db.query(Result).filter(
        Result.student_id == student.id,
        Result.exam_id == exam_id,
    ).first()
    if already:
        raise HTTPException(status_code=400, detail="You have already submitted this exam")
    return exam


@router.get("/exams/{exam_id}/questions", response_model=List[QuestionResponse])
def get_exam_questions(
    exam_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """Return questions for an exam (correct_answer hidden)."""
    exam = _get_exam_or_404(db, exam_id)
    _assert_enrolled(db, student.id, exam.course_id)
    if db.query(Result).filter(
        Result.student_id == student.id,
        Result.exam_id == exam_id,
    ).first():
        raise HTTPException(status_code=400, detail="You have already submitted this exam")
    return db.query(Question).filter(Question.exam_id == exam_id).all()



@router.post("/exams/submit", response_model=ResultResponse, status_code=201)
def submit_exam(
    submission: ExamSubmit,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """
    Submit exam answers.
    Auto-grades, stores score, recalculates ranks for all students.
    """
    exam = _get_exam_or_404(db, submission.exam_id)
    _assert_enrolled(db, student.id, exam.course_id)

    if db.query(Result).filter(
        Result.student_id == student.id,
        Result.exam_id == submission.exam_id,
    ).first():
        raise HTTPException(status_code=400, detail="Exam already submitted")

    questions = db.query(Question).filter(Question.exam_id == submission.exam_id).all()
    if not questions:
        raise HTTPException(status_code=400, detail="No questions in this exam")

    # Normalize answers: accept list[{question_id, selected_answer}] or dict{str: str}
    answers_dict: dict = {}
    raw = submission.answers
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                answers_dict[str(item.get("question_id", ""))] = str(item.get("selected_answer", ""))
    else:
        answers_dict = {str(k): str(v) for k, v in raw.items()}

    score = sum(
        q.marks for q in questions
        if answers_dict.get(str(q.id), "").upper() == q.correct_answer.upper()
    )
    total = sum(q.marks for q in questions)

    result = Result(
        student_id=student.id,
        exam_id=submission.exam_id,
        score=float(score),
        total_marks=float(total),
        answers=json.dumps(answers_dict),
    )
    db.add(result)
    db.commit()

    # Recalculate ranks
    all_results = db.query(Result).filter(
        Result.exam_id == submission.exam_id
    ).order_by(Result.score.desc()).all()
    for rank, r in enumerate(all_results, start=1):
        r.rank = rank
    db.commit()
    db.refresh(result)
    return result


# ── 5. Results ────────────────────────────────────────────────────────────────

@router.get("/results", response_model=List[ResultResponse])
def get_my_results(
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """All exam results for the logged-in student."""
    return db.query(Result).filter(
        Result.student_id == student.id
    ).order_by(Result.submitted_at.desc()).all()


@router.get("/results/{exam_id}/leaderboard")
def get_leaderboard(
    exam_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """Leaderboard for a specific exam — shows all students' scores."""
    exam = _get_exam_or_404(db, exam_id)
    _assert_enrolled(db, student.id, exam.course_id)

    rows = db.query(Result, User).join(
        User, Result.student_id == User.id
    ).filter(Result.exam_id == exam_id).order_by(Result.score.desc()).all()

    return [
        {
            "rank": r.Result.rank,
            "student_name": r.User.name,
            "score": r.Result.score,
            "total_marks": r.Result.total_marks,
            "percentage": round((r.Result.score / r.Result.total_marks) * 100, 1)
            if r.Result.total_marks else 0,
            "is_me": r.Result.student_id == student.id,
        }
        for r in rows
    ]


# ── 6. Student Analytics ──────────────────────────────────────────────────────

@router.get("/analytics", response_model=StudentAnalytics)
def get_analytics(
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """Full performance analytics for the logged-in student."""
    enrollments = db.query(Enrollment).filter(
        Enrollment.student_id == student.id
    ).all()
    course_ids = [e.course_id for e in enrollments]

    results = db.query(Result).filter(
        Result.student_id == student.id
    ).order_by(Result.submitted_at.asc()).all()

    if not results:
        return StudentAnalytics(
            total_enrolled=len(course_ids),
            courses_enrolled=len(course_ids),
            exams_taken=0,
            average_score=0.0,
            best_score=0.0,
            worst_score=0.0,
            best_rank=None,
            pass_rate=0.0,
            pass_count=0,
            fail_count=0,
            scores_over_time=[],
            per_course_avg=[],
        )

    pct_scores = [
        (r.score / r.total_marks * 100) for r in results if r.total_marks > 0
    ]
    passed = sum(1 for s in pct_scores if s >= 50)

    # scores over time — attach exam title
    scores_over_time = []
    for r in results:
        exam = db.query(Exam).filter(Exam.id == r.exam_id).first()
        pct = round((r.score / r.total_marks) * 100, 1) if r.total_marks else 0
        scores_over_time.append({
            "exam_id": r.exam_id,
            "exam_title": exam.exam_title if exam else f"Exam {r.exam_id}",
            "score_pct": pct,
            "score": r.score,
            "total_marks": r.total_marks,
            "rank": r.rank,
            "submitted_at": r.submitted_at.isoformat(),
        })

    # per-course average
    per_course_avg = []
    for cid in course_ids:
        course = db.query(Course).filter(Course.id == cid).first()
        exam_ids = [e.id for e in db.query(Exam).filter(Exam.course_id == cid).all()]
        course_results = [r for r in results if r.exam_id in exam_ids]
        if course_results:
            avg = round(
                sum((r.score / r.total_marks * 100) for r in course_results if r.total_marks) /
                len(course_results), 1
            )
        else:
            avg = 0.0
        if course:
            per_course_avg.append({"course_name": course.course_name, "avg_score": avg})

    ranks = [r.rank for r in results if r.rank]

    return StudentAnalytics(
        total_enrolled=len(course_ids),
        courses_enrolled=len(course_ids),
        exams_taken=len(results),
        average_score=round(sum(pct_scores) / len(pct_scores), 1),
        best_score=round(max(pct_scores), 1),
        worst_score=round(min(pct_scores), 1),
        best_rank=min(ranks) if ranks else None,
        pass_rate=round((passed / len(results)) * 100, 1),
        pass_count=passed,
        fail_count=len(results) - passed,
        scores_over_time=scores_over_time,
        per_course_avg=per_course_avg,
    )


# ── 7. Previous Year Question (PYQ) Analysis ─────────────────────────────────

@router.post("/courses/{course_id}/pyq-analysis")
def analyze_pyq(
    course_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_student),
):
    """
    AI analysis of all exam questions for a course.
    Identifies key topics, patterns, difficulty distribution.
    """
    _assert_enrolled(db, student.id, course_id)

    exams = db.query(Exam).filter(Exam.course_id == course_id).all()
    if not exams:
        raise HTTPException(status_code=404, detail="No exams found for this course")

    all_questions = []
    for exam in exams:
        questions = db.query(Question).filter(Question.exam_id == exam.id).all()
        for q in questions:
            all_questions.append(f"[{exam.exam_title}] {q.question_text}")

    if not all_questions:
        raise HTTPException(status_code=404, detail="No questions found")

    questions_text = "\n".join(all_questions[:50])  # limit for token safety

    try:
        from ..services.ai_service import analyze_previous_year_questions
        analysis = analyze_previous_year_questions(questions_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI analysis failed: {str(e)}")

    return {
        "course_id": course_id,
        "total_questions_analyzed": len(all_questions),
        "analysis": analysis,
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _assert_enrolled(db: Session, student_id: int, course_id: int):
    if not db.query(Enrollment).filter(
        Enrollment.student_id == student_id,
        Enrollment.course_id == course_id,
    ).first():
        raise HTTPException(status_code=403, detail="Not enrolled in this course")


def _get_exam_or_404(db: Session, exam_id: int) -> Exam:
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    return exam


def _get_or_create_session(
    db: Session,
    student_id: int,
    course_id: int,
    session_id: Optional[int],
    title: str,
) -> ChatSession:
    if session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.student_id == student_id,
        ).first()
        if session:
            return session
        raise HTTPException(status_code=404, detail="Chat session not found")

    session = ChatSession(
        student_id=student_id,
        course_id=course_id,
        title=(title or "").strip()[:50] or "New Chat",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session
