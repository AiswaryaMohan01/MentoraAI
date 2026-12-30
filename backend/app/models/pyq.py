"""Previous Year Question Paper (PYQ) models"""
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean, Float, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database.connection import Base


class PYQDocument(Base):
    """Stores uploaded previous year question papers"""
    __tablename__ = "pyq_documents"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_type = Column(String(20), nullable=False)  # pdf, docx, pptx, jpg, png
    file_size = Column(Integer, nullable=True)  # bytes
    file_hash = Column(String(64), nullable=False, unique=True)  # SHA-256 for duplicate detection
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)  # teacher_id
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    is_processed = Column(Boolean, default=False)
    processing_status = Column(String(20), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)

    # Relationships
    course = relationship("Course", back_populates="pyq_documents")
    uploader = relationship("User")
    extracted_questions = relationship("ExtractedQuestion", back_populates="source_document", cascade="all, delete-orphan")


class ExtractedQuestion(Base):
    """Questions extracted from PYQ documents"""
    __tablename__ = "extracted_questions"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    document_id = Column(Integer, ForeignKey("pyq_documents.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    question_hash = Column(String(64), nullable=True)  # Deprecated - kept for backward compatibility
    question_type = Column(String(50), nullable=True)  # MCQ, Short Answer, Long Answer
    cluster_id = Column(Integer, ForeignKey("question_clusters.id"), nullable=True)
    extracted_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    course = relationship("Course")
    source_document = relationship("PYQDocument", back_populates="extracted_questions")
    cluster = relationship("QuestionCluster", back_populates="questions")


class QuestionCluster(Base):
    """Groups similar/repeated questions together"""
    __tablename__ = "question_clusters"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    representative_question = Column(Text, nullable=False)  # Main question text
    total_occurrences = Column(Integer, default=1)
    importance_score = Column(Float, default=0.0)  # Calculated based on frequency + recency
    source_doc_ids = Column(JSON, nullable=True)  # List of document IDs
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    course = relationship("Course")
    questions = relationship("ExtractedQuestion", back_populates="cluster")
