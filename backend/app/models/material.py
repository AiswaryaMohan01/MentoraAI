from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database.connection import Base


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_type = Column(String(50), nullable=True)
    file_size = Column(Integer, nullable=True)  # bytes
    file_hash = Column(String(64), nullable=True)  # SHA-256 hash for duplicate detection
    is_indexed = Column(Integer, default=0)  # 0=pending, 1=indexed, 2=partial, -1=failed
    progress = Column(Integer, default=0)  # 0-100 percentage for progress tracking
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    error_message = Column(String(500), nullable=True)  # Error details on failure
    failure_stage = Column(String(50), nullable=True)  # Which stage failed (TEXT_EXTRACTION, CHUNKING, etc)
    last_processed_chunk = Column(Integer, default=0)  # For resume capability
    dify_document_id = Column(String(100), nullable=True)

    # Relationships
    course = relationship("Course", back_populates="materials")
    qa_pairs = relationship("GeneratedQA", back_populates="material", cascade="all, delete-orphan")
    document_chunks = relationship("DocumentChunk", back_populates="material", cascade="all, delete-orphan")
