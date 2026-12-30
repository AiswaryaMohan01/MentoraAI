from pydantic import BaseModel
from typing import Optional


class QAResponse(BaseModel):
    """Response schema for generated Q&A pair"""
    id: int
    question: str
    answer: str
    source: str
    page: Optional[int]
    question_type: Optional[str]
    
    class Config:
        from_attributes = True


class QAStatsResponse(BaseModel):
    """Statistics for Q&A generation per course"""
    course_id: int
    total_qa_pairs: int
    total_materials: int
    qa_by_type: dict  # e.g., {"factual": 10, "conceptual": 15}
    qa_by_material: list  # e.g., [{"source": "file.pdf", "count": 25}]
