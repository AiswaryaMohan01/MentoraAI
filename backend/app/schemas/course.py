from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CourseCreate(BaseModel):
    course_name: str
    description: Optional[str] = None


class CourseResponse(BaseModel):
    id: int
    course_name: str
    description: Optional[str]
    teacher_id: int
    created_at: datetime
    dify_dataset_id: Optional[str] = None

    class Config:
        from_attributes = True


class EnrollmentCreate(BaseModel):
    course_id: int


class EnrollmentResponse(BaseModel):
    id: int
    student_id: int
    course_id: int
    enrolled_at: datetime

    class Config:
        from_attributes = True


class MaterialResponse(BaseModel):
    id: int
    course_id: int
    file_name: str
    file_type: Optional[str]
    file_size: Optional[int]
    is_indexed: int
    uploaded_at: datetime
    dify_document_id: Optional[str] = None

    class Config:
        from_attributes = True


class AssignmentCreate(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: Optional[datetime] = None


class AssignmentResponse(BaseModel):
    id: int
    course_id: int
    title: str
    description: Optional[str]
    due_date: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True
