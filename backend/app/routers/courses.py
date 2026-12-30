import logging
logger = logging.getLogger(__name__)
import os
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from ..database.connection import get_db
from ..models.user import User
from ..models.course import Course, Enrollment
from ..models.course_teacher import course_teachers
from ..models.exam import Assignment
from ..models.material import Material
from ..models.pyq import PYQDocument
from ..schemas.course import (
    CourseCreate, CourseResponse,
    EnrollmentCreate, EnrollmentResponse,
    AssignmentCreate, AssignmentResponse,
    MaterialResponse,
)
from ..utils.security import get_current_user, require_teacher
from ..services import dify_service

router = APIRouter(prefix="/courses", tags=["Courses"])


class CoursePYQResponse(BaseModel):
    id: int
    course_id: int
    file_name: str
    file_type: str
    file_size: int | None = None
    uploaded_at: str

    class Config:
        from_attributes = True


@router.post("/create-or-join", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
async def create_or_join_course(
    course_data: CourseCreate,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Teacher creates a new course or joins an existing one with the same name."""
    # Check if course name already exists globally
    existing = db.query(Course).filter(
        Course.course_name == course_data.course_name
    ).first()
    
    if existing:
        # Check if teacher is already assigned to this course
        is_assigned = db.execute(
            course_teachers.select().where(
                course_teachers.c.course_id == existing.id,
                course_teachers.c.teacher_id == teacher.id
            )
        ).first()
        
        if is_assigned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"You are already assigned to the course '{course_data.course_name}'.",
            )
        
        # Add teacher to the existing course
        db.execute(
            course_teachers.insert().values(
                course_id=existing.id,
                teacher_id=teacher.id
            )
        )
        db.commit()
        db.refresh(existing)
        return existing
    
    # Create new course
    course = Course(
        course_name=course_data.course_name,
        description=course_data.description,
        teacher_id=teacher.id,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    
    # Add creator to course_teachers table
    db.execute(
        course_teachers.insert().values(
            course_id=course.id,
            teacher_id=teacher.id
        )
    )
    db.commit()
    db.refresh(course)
    # Create Dify Knowledge Base for new course
    try:
        dataset_id = await dify_service.create_knowledge_base(course_data.course_name)
        course.dify_dataset_id = dataset_id
        db.commit()
        db.refresh(course)
    except Exception as e:
        logger.warning(f"⚠️ Dify KB creation failed for '{course_data.course_name}': {e}")
        # Non-blocking — course still created even if Dify fails

    
    return course


@router.get("/available", response_model=List[CourseResponse])
def get_available_courses(
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Get all existing courses (for teacher to see which ones they can join)."""
    return db.query(Course).all()


@router.get("/list", response_model=List[CourseResponse])
def list_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Teachers see courses they have access to (created or joined).
    Students see all available courses.
    """
    if current_user.role == "teacher":
        # Get all courses where teacher has access (via course_teachers table)
        teacher_courses = db.execute(
            course_teachers.select().where(
                course_teachers.c.teacher_id == current_user.id
            )
        ).all()
        course_ids = [tc.course_id for tc in teacher_courses]
        return db.query(Course).filter(Course.id.in_(course_ids)).all() if course_ids else []
    else:
        return db.query(Course).all()


@router.get("/enrolled", response_model=List[CourseResponse])
def get_enrolled_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get courses a student is enrolled in."""
    enrollments = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id
    ).all()
    course_ids = [e.course_id for e in enrollments]
    return db.query(Course).filter(Course.id.in_(course_ids)).all()


@router.post("/enroll", response_model=EnrollmentResponse, status_code=status.HTTP_201_CREATED)
def enroll_course(
    enrollment_data: EnrollmentCreate,
    db: Session = Depends(get_db),
    student: User = Depends(get_current_user),
):
    """Student enrolls in a course."""
    course = db.query(Course).filter(Course.id == enrollment_data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    existing = db.query(Enrollment).filter(
        Enrollment.student_id == student.id,
        Enrollment.course_id == enrollment_data.course_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already enrolled in this course")

    enrollment = Enrollment(student_id=student.id, course_id=enrollment_data.course_id)
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


@router.get("/{course_id}/materials", response_model=List[MaterialResponse])
def get_course_materials(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if current_user.role == "teacher":
        has_access = db.execute(
            course_teachers.select().where(
                course_teachers.c.course_id == course_id,
                course_teachers.c.teacher_id == current_user.id,
            )
        ).first()
        if not has_access:
            raise HTTPException(status_code=403, detail="Access denied")
    else:
        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == course_id,
        ).first()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Not enrolled in this course")

    return db.query(Material).filter(Material.course_id == course_id).order_by(Material.uploaded_at.desc()).all()


@router.get("/{course_id}/pyqs", response_model=List[CoursePYQResponse])
def get_course_pyqs(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if current_user.role == "teacher":
        has_access = db.execute(
            course_teachers.select().where(
                course_teachers.c.course_id == course_id,
                course_teachers.c.teacher_id == current_user.id,
            )
        ).first()
        if not has_access:
            raise HTTPException(status_code=403, detail="Access denied")
    else:
        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == course_id,
        ).first()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Not enrolled in this course")

    docs = db.query(PYQDocument).filter(PYQDocument.course_id == course_id).order_by(PYQDocument.uploaded_at.desc()).all()
    return [
        CoursePYQResponse(
            id=doc.id,
            course_id=doc.course_id,
            file_name=doc.file_name,
            file_type=doc.file_type,
            file_size=doc.file_size,
            uploaded_at=doc.uploaded_at.isoformat(),
        )
        for doc in docs
    ]


@router.post("/{course_id}/assignments", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def create_assignment(
    course_id: int,
    data: AssignmentCreate,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Teacher adds an assignment to a course."""
    # Check if teacher has access to this course
    has_access = db.execute(
        course_teachers.select().where(
            course_teachers.c.course_id == course_id,
            course_teachers.c.teacher_id == teacher.id
        )
    ).first()
    
    if not has_access:
        raise HTTPException(status_code=404, detail="Course not found or access denied")

    assignment = Assignment(
        course_id=course_id,
        title=data.title,
        description=data.description,
        due_date=data.due_date,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


@router.get("/{course_id}/assignments", response_model=List[AssignmentResponse])
def list_assignments(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Assignment).filter(Assignment.course_id == course_id).all()


@router.delete("/{course_id}", status_code=204)
async def delete_course(
    course_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Teacher deletes a course and its Dify KB."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Only original creator can delete
    if course.teacher_id != teacher.id:
        raise HTTPException(status_code=403, detail="Access denied")

    # Sync delete Dify KB
    if course.dify_dataset_id:
        await dify_service.delete_knowledge_base(course.dify_dataset_id)

    db.delete(course)
    db.commit()


@router.delete("/{course_id}/materials/{material_id}", status_code=204)
async def delete_course_material(
    course_id: int,
    material_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    has_access = db.execute(
        course_teachers.select().where(
            course_teachers.c.course_id == course_id,
            course_teachers.c.teacher_id == teacher.id,
        )
    ).first()
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")

    material = db.query(Material).filter(
        Material.id == material_id,
        Material.course_id == course_id,
    ).first()
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")

    if os.path.exists(material.file_path):
        os.remove(material.file_path)

    course = db.query(Course).filter(Course.id == course_id).first()
    if material.dify_document_id and course and course.dify_dataset_id:
        await dify_service.delete_document(
            dataset_id=course.dify_dataset_id,
            document_id=material.dify_document_id,
        )

    db.delete(material)
    db.commit()


@router.delete("/{course_id}/pyqs/{pyq_id}", status_code=204)
async def delete_course_pyq(
    course_id: int,
    pyq_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    has_access = db.execute(
        course_teachers.select().where(
            course_teachers.c.course_id == course_id,
            course_teachers.c.teacher_id == teacher.id,
        )
    ).first()
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")

    pyq_doc = db.query(PYQDocument).filter(
        PYQDocument.id == pyq_id,
        PYQDocument.course_id == course_id,
    ).first()
    if not pyq_doc:
        raise HTTPException(status_code=404, detail="PYQ document not found")

    if os.path.exists(pyq_doc.file_path):
        os.remove(pyq_doc.file_path)

    db.delete(pyq_doc)
    db.commit()
