from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database.connection import get_db
from ..models.user import User
from ..models.exam import Result, Exam
from ..schemas.exam import ResultResponse
from ..utils.security import get_current_user

router = APIRouter(prefix="/results", tags=["Results"])


@router.get("/student/{student_id}", response_model=List[ResultResponse])
def get_student_results(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all exam results for a student. Students can only see their own."""
    if current_user.role == "student" and current_user.id != student_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return db.query(Result).filter(Result.student_id == student_id).all()


@router.get("/my", response_model=List[ResultResponse])
def get_my_results(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get current user's exam results."""
    return db.query(Result).filter(Result.student_id == current_user.id).all()


@router.get("/exam/{exam_id}", response_model=List[ResultResponse])
def get_exam_results(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all results for an exam (teachers see all; students see own)."""
    if current_user.role == "student":
        return db.query(Result).filter(
            Result.exam_id == exam_id,
            Result.student_id == current_user.id,
        ).all()

    return db.query(Result).filter(Result.exam_id == exam_id).order_by(
        Result.score.desc()
    ).all()
