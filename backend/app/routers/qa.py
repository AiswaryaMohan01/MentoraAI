from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from ..database.connection import get_db
from ..models.user import User
from ..models.course import Course
from ..models.qa import GeneratedQA
from ..schemas.qa import QAResponse, QAStatsResponse
from ..utils.security import get_current_user, require_teacher

router = APIRouter(prefix="/qa", tags=["Q&A Management"])


@router.get("/course/{course_id}/stats", response_model=QAStatsResponse)
def get_qa_stats(
    course_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Get Q&A generation statistics for a course (teachers only)"""
    course = db.query(Course).filter(
        Course.id == course_id,
        Course.teacher_id == teacher.id
    ).first()
    
    if not course:
        raise HTTPException(status_code=404, detail="Course not found or access denied")
    
    # Total Q&A pairs
    total_qa = db.query(func.count(GeneratedQA.id)).filter(
        GeneratedQA.course_id == course_id
    ).scalar()
    
    # Count by type
    qa_by_type_raw = db.query(
        GeneratedQA.question_type,
        func.count(GeneratedQA.id)
    ).filter(
        GeneratedQA.course_id == course_id
    ).group_by(GeneratedQA.question_type).all()
    
    qa_by_type = {qtype or "general": count for qtype, count in qa_by_type_raw}
    
    # Count by material
    qa_by_material_raw = db.query(
        GeneratedQA.source,
        func.count(GeneratedQA.id)
    ).filter(
        GeneratedQA.course_id == course_id
    ).group_by(GeneratedQA.source).all()
    
    qa_by_material = [
        {"source": source, "count": count}
        for source, count in qa_by_material_raw
    ]
    
    # Total materials
    total_materials = len(qa_by_material)
    
    return QAStatsResponse(
        course_id=course_id,
        total_qa_pairs=total_qa,
        total_materials=total_materials,
        qa_by_type=qa_by_type,
        qa_by_material=qa_by_material
    )


@router.get("/course/{course_id}/list", response_model=List[QAResponse])
def list_qa_pairs(
    course_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all Q&A pairs for a course (paginated)"""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Access control
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    qa_pairs = db.query(GeneratedQA).filter(
        GeneratedQA.course_id == course_id
    ).offset(skip).limit(limit).all()
    
    return qa_pairs


@router.delete("/{qa_id}")
def delete_qa_pair(
    qa_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Delete a specific Q&A pair (teachers only)"""
    qa_pair = db.query(GeneratedQA).filter(GeneratedQA.id == qa_id).first()
    
    if not qa_pair:
        raise HTTPException(status_code=404, detail="Q&A pair not found")
    
    # Check teacher owns the course
    course = db.query(Course).filter(
        Course.id == qa_pair.course_id,
        Course.teacher_id == teacher.id
    ).first()
    
    if not course:
        raise HTTPException(status_code=403, detail="Access denied")
    
    db.delete(qa_pair)
    db.commit()
    
    return {"message": "Q&A pair deleted"}
