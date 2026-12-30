"""
Document Chunk Model for Hybrid RAG System
Stores document chunks with full-text search support
"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey, Index, Float
from sqlalchemy.orm import relationship
from ..database.connection import Base


class DocumentChunk(Base):
    """
    Stores document chunks with metadata for hybrid retrieval.
    Supports both PostgreSQL full-text search and vector similarity.
    """
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False, index=True)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False, index=True)
    
    # Content
    content = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    chunk_index = Column(Integer, nullable=False)  # Position in document
    
    # Metadata
    source = Column(String(500), nullable=False)  # Document filename
    chunk_hash = Column(String(64), nullable=False, index=True)  # For deduplication
    
    # Vector search metadata (FAISS index position)
    faiss_index = Column(Integer, nullable=True, index=True)
    
    # Full-text search vector (PostgreSQL)
    # This will be populated using to_tsvector on content
    
    # Relationships
    course = relationship("Course", back_populates="document_chunks")
    material = relationship("Material", back_populates="document_chunks")

    # Indexes for performance
    __table_args__ = (
        Index('idx_course_material', 'course_id', 'material_id'),
        Index('idx_chunk_hash', 'chunk_hash'),
    )

    def __repr__(self):
        return f"<DocumentChunk {self.id}: {self.source} (page {self.page_number})>"
