"""
Query Cache Model for Performance Optimization
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from datetime import datetime
from ..database.connection import Base


class QueryCache(Base):
    """
    Caches query results for faster retrieval.
    Stores embeddings, retrieval results, and final answers.
    """
    __tablename__ = "query_cache"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, nullable=False, index=True)
    
    # Query information
    query_text = Column(Text, nullable=False)
    query_hash = Column(String(64), nullable=False, unique=True, index=True)
    query_type = Column(String(50), nullable=True)  # definition, explanation, etc.
    
    # Cached data
    embedding_vector = Column(Text, nullable=True)  # JSON serialized
    retrieved_chunks = Column(JSON, nullable=True)  # List of chunk IDs
    answer = Column(Text, nullable=True)
    sources = Column(JSON, nullable=True)
    
    # Metadata
    hit_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_accessed = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<QueryCache {self.id}: {self.query_text[:50]}... (hits: {self.hit_count})>"
