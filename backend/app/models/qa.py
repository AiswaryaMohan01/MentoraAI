from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database.connection import Base


class GeneratedQA(Base):
    """
    Pre-generated Question-Answer pairs from course materials.
    Used for fast, consistent responses in chat.
    """
    __tablename__ = "generated_qa"
    
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False, index=True)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    
    # Content
    chunk_text = Column(Text, nullable=False)  # Original chunk
    question = Column(Text, nullable=False)  # Generated question
    answer = Column(Text, nullable=False)  # Generated answer
    
    # Metadata
    source = Column(String(255), nullable=False)  # File name
    page = Column(Integer, nullable=True)  # Page number (for PDFs)
    question_type = Column(String(50), nullable=True)  # factual, conceptual, application
    confidence_score = Column(Float, default=1.0)  # Quality score
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    course = relationship("Course", back_populates="qa_pairs")
    material = relationship("Material", back_populates="qa_pairs")


# Update Course model to add relationship
# Add this to backend/app/models/course.py:
# qa_pairs = relationship("GeneratedQA", back_populates="course")

# Update Material model to add relationship  
# Add this to backend/app/models/material.py:
# qa_pairs = relationship("GeneratedQA", back_populates="material")
