"""API routes for Previous Year Question Papers (PYQ)"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path
import shutil
import os

from ..database.connection import get_db
from ..models.user import User
from ..models.pyq import PYQDocument, ExtractedQuestion, QuestionCluster
from ..models.course import Course
from ..utils.security import get_current_user
from ..services.pyq_service import PYQService
from pydantic import BaseModel

router = APIRouter(prefix="/pyq", tags=["PYQ"])
pyq_service = PYQService()


# Pydantic models for responses
class PYQDocumentResponse(BaseModel):
    id: int
    course_id: int
    course_name: str
    file_name: str
    file_type: str
    file_size: Optional[int]
    uploaded_by: int
    uploader_name: str
    uploaded_at: str
    is_processed: bool
    processing_status: str
    error_message: Optional[str]
    
    class Config:
        from_attributes = True


class ExtractedQuestionResponse(BaseModel):
    id: int
    question_text: str
    question_type: Optional[str]
    
    class Config:
        from_attributes = True


class QuestionClusterResponse(BaseModel):
    id: int
    representative_question: str
    total_occurrences: int
    importance_score: float
    source_doc_count: int
    question_type: Optional[str]
    source_documents: Optional[List[dict]]  # List of {id, file_name}
    importance_label: str  # "Highly Important" or "Important"
    
    class Config:
        from_attributes = True


class ProcessingStatusResponse(BaseModel):
    success: bool
    message: str


# ==================== TEACHER ENDPOINTS ====================

@router.post("/upload", response_model=PYQDocumentResponse)
async def upload_pyq(
    background_tasks: BackgroundTasks,
    course_id: int = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a Previous Year Question Paper document (Teacher only)"""
    # Check if user is a teacher
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can upload PYQ documents")
    
    # Verify course exists and user has access
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check if teacher owns or has access to this course
    if course.teacher_id != current_user.id and current_user not in course.teachers:
        raise HTTPException(status_code=403, detail="You don't have access to this course")
    
    # Validate file type
    allowed_extensions = ['pdf', 'doc', 'docx', 'ppt', 'pptx', 'jpg', 'jpeg', 'png']
    file_ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )
    
    # Create upload directory if it doesn't exist
    upload_dir = Path("uploads/pyqs") / str(course_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Save file temporarily to calculate hash
    temp_path = upload_dir / f"temp_{file.filename}"
    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Calculate file hash
        file_hash = pyq_service.calculate_file_hash(str(temp_path))
        
        # Check for duplicates
        existing = db.query(PYQDocument).filter(
            PYQDocument.file_hash == file_hash,
            PYQDocument.course_id == course_id
        ).first()
        
        if existing:
            os.remove(temp_path)
            raise HTTPException(status_code=400, detail="This file has already been uploaded")
        
        # Rename to final path
        final_path = upload_dir / f"{file_hash[:16]}_{file.filename}"
        os.rename(temp_path, final_path)
        
        # Get file size
        file_size = os.path.getsize(final_path)
        
        # Create database record
        pyq_doc = PYQDocument(
            course_id=course_id,
            file_name=file.filename,
            file_path=str(final_path),
            file_type=file_ext,
            file_size=file_size,
            file_hash=file_hash,
            uploaded_by=current_user.id,
            processing_status="pending"
        )
        
        db.add(pyq_doc)
        db.commit()
        db.refresh(pyq_doc)
        
        # Schedule background processing
        background_tasks.add_task(pyq_service.process_document, pyq_doc, db)
        
        # Prepare response
        return PYQDocumentResponse(
            id=pyq_doc.id,
            course_id=pyq_doc.course_id,
            course_name=course.course_name,
            file_name=pyq_doc.file_name,
            file_type=pyq_doc.file_type,
            file_size=pyq_doc.file_size,
            uploaded_by=pyq_doc.uploaded_by,
            uploader_name=current_user.name or current_user.email,
            uploaded_at=pyq_doc.uploaded_at.isoformat(),
            is_processed=pyq_doc.is_processed,
            processing_status=pyq_doc.processing_status,
            error_message=pyq_doc.error_message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        if temp_path.exists():
            os.remove(temp_path)
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")


@router.get("/course/{course_id}", response_model=List[PYQDocumentResponse])
async def list_pyqs_by_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all PYQ documents for a course"""
    # Verify course exists
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check access
    is_teacher = current_user.role == "teacher" and (
        course.teacher_id == current_user.id or current_user in course.teachers
    )
    is_enrolled_student = any(e.student_id == current_user.id for e in course.enrollments)
    
    if not (is_teacher or is_enrolled_student):
        raise HTTPException(status_code=403, detail="You don't have access to this course")
    
    # Get PYQ documents
    pyq_docs = db.query(PYQDocument).filter(
        PYQDocument.course_id == course_id
    ).order_by(PYQDocument.uploaded_at.desc()).all()
    
    # Prepare response
    response = []
    for doc in pyq_docs:
        uploader = db.query(User).filter(User.id == doc.uploaded_by).first()
        response.append(PYQDocumentResponse(
            id=doc.id,
            course_id=doc.course_id,
            course_name=course.course_name,
            file_name=doc.file_name,
            file_type=doc.file_type,
            file_size=doc.file_size,
            uploaded_by=doc.uploaded_by,
            uploader_name=uploader.name or uploader.email if uploader else "Unknown",
            uploaded_at=doc.uploaded_at.isoformat(),
            is_processed=doc.is_processed,
            processing_status=doc.processing_status,
            error_message=doc.error_message
        ))
    
    return response


@router.delete("/{doc_id}", response_model=dict)
async def delete_pyq(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a PYQ document (Teacher only)"""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can delete PYQ documents")
    
    # Get document
    pyq_doc = db.query(PYQDocument).filter(PYQDocument.id == doc_id).first()
    if not pyq_doc:
        raise HTTPException(status_code=404, detail="PYQ document not found")
    
    # Check access
    course = db.query(Course).filter(Course.id == pyq_doc.course_id).first()
    if course.teacher_id != current_user.id and current_user not in course.teachers:
        raise HTTPException(status_code=403, detail="You don't have permission to delete this document")
    
    # Delete file from disk
    try:
        if os.path.exists(pyq_doc.file_path):
            os.remove(pyq_doc.file_path)
    except Exception as e:
        print(f"Warning: Could not delete file from disk: {e}")
    
    # Delete from database (cascade will delete extracted questions)
    db.delete(pyq_doc)
    db.commit()
    
    return {"success": True, "message": "PYQ document deleted successfully"}


@router.get("/download/{doc_id}")
async def download_pyq(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Download a PYQ document"""
    # Get document
    pyq_doc = db.query(PYQDocument).filter(PYQDocument.id == doc_id).first()
    if not pyq_doc:
        raise HTTPException(status_code=404, detail="PYQ document not found")
    
    # Check access
    course = db.query(Course).filter(Course.id == pyq_doc.course_id).first()
    is_teacher = current_user.role == "teacher" and (
        course.teacher_id == current_user.id or current_user in course.teachers
    )
    is_enrolled_student = any(e.student_id == current_user.id for e in course.enrollments)
    
    if not (is_teacher or is_enrolled_student):
        raise HTTPException(status_code=403, detail="You don't have access to this document")
    
    # Check if file exists
    if not os.path.exists(pyq_doc.file_path):
        raise HTTPException(status_code=404, detail="File not found on server")
    
    # Return file
    return FileResponse(
        path=pyq_doc.file_path,
        filename=pyq_doc.file_name,
        media_type='application/octet-stream'
    )


@router.get("/important-questions/{course_id}", response_model=List[QuestionClusterResponse])
async def get_important_questions(
    course_id: int,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get most important questions for a course based on frequency"""
    # Verify course exists
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check access
    is_teacher = current_user.role == "teacher" and (
        course.teacher_id == current_user.id or current_user in course.teachers
    )
    is_enrolled_student = any(e.student_id == current_user.id for e in course.enrollments)
    
    if not (is_teacher or is_enrolled_student):
        raise HTTPException(status_code=403, detail="You don't have access to this course")
    
    # Get clusters with minimum 2 occurrences, sorted by occurrences DESC, then importance DESC
    clusters = db.query(QuestionCluster).filter(
        QuestionCluster.course_id == course_id,
        QuestionCluster.total_occurrences >= 2  # Minimum threshold
    ).order_by(
        QuestionCluster.total_occurrences.desc(),
        QuestionCluster.importance_score.desc()
    ).limit(limit).all()
    
    # Prepare response
    response = []
    for cluster in clusters:
        # Get one question from this cluster to determine type
        sample_question = db.query(ExtractedQuestion).filter(
            ExtractedQuestion.cluster_id == cluster.id
        ).first()
        
        # Determine importance label based on occurrences
        if cluster.total_occurrences >= 3:
            importance_label = "Highly Important"
        else:  # occurrences == 2 (due to filter)
            importance_label = "Important"
        
        # Get source document details
        source_docs = []
        if cluster.source_doc_ids:
            for doc_id in cluster.source_doc_ids:
                doc = db.query(PYQDocument).filter(PYQDocument.id == doc_id).first()
                if doc:
                    source_docs.append({
                        "id": doc.id,
                        "file_name": doc.file_name
                    })
        
        response.append(QuestionClusterResponse(
            id=cluster.id,
            representative_question=cluster.representative_question,
            total_occurrences=cluster.total_occurrences,
            importance_score=cluster.importance_score,
            source_doc_count=len(cluster.source_doc_ids) if cluster.source_doc_ids else 0,
            question_type=sample_question.question_type if sample_question else None,
            source_documents=source_docs,
            importance_label=importance_label
        ))
    
    return response


@router.post("/process/{doc_id}", response_model=ProcessingStatusResponse)
async def trigger_processing(
    doc_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Manually trigger processing of a PYQ document (Teacher only)"""
    if current_user.role != "teacher":
        raise HTTPException(status_code=403, detail="Only teachers can trigger processing")
    
    # Get document
    pyq_doc = db.query(PYQDocument).filter(PYQDocument.id == doc_id).first()
    if not pyq_doc:
        raise HTTPException(status_code=404, detail="PYQ document not found")
    
    # Check access
    course = db.query(Course).filter(Course.id == pyq_doc.course_id).first()
    if course.teacher_id != current_user.id and current_user not in course.teachers:
        raise HTTPException(status_code=403, detail="You don't have permission to process this document")
    
    # Reset status
    pyq_doc.processing_status = "pending"
    pyq_doc.is_processed = False
    pyq_doc.error_message = None
    db.commit()
    
    # Schedule background processing
    background_tasks.add_task(pyq_service.process_document, pyq_doc, db)
    
    return ProcessingStatusResponse(
        success=True,
        message="Processing started in background"
    )
