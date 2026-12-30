from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database.connection import Base
from .course_teacher import course_teachers


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    course_name = Column(String(255), nullable=False, unique=True)  # Globally unique
    description = Column(Text, nullable=True)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # Original creator
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    dify_dataset_id = Column(String(100), nullable=True)

    # Relationships
    teacher = relationship("User", back_populates="courses_taught", foreign_keys=[teacher_id])  # Original creator
    teachers = relationship("User", secondary=course_teachers, back_populates="shared_courses")  # All teachers with access
    enrollments = relationship("Enrollment", back_populates="course", cascade="all, delete-orphan")
    materials = relationship("Material", back_populates="course", cascade="all, delete-orphan")
    exams = relationship("Exam", back_populates="course", cascade="all, delete-orphan")
    assignments = relationship("Assignment", back_populates="course", cascade="all, delete-orphan")
    qa_pairs = relationship("GeneratedQA", back_populates="course", cascade="all, delete-orphan")
    pyq_documents = relationship("PYQDocument", back_populates="course", cascade="all, delete-orphan")
    document_chunks = relationship("DocumentChunk", back_populates="course", cascade="all, delete-orphan")


class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    enrolled_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    student = relationship("User", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")
