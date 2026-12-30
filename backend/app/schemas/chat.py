from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class ChatQuery(BaseModel):
    question: str
    course_id: Optional[int] = None
    chat_history: Optional[List[dict]] = []
    session_id: Optional[int] = None
    answer: Optional[str] = None


class ChatSource(BaseModel):
    content: str
    source: str
    page: Optional[int] = None


class ChatResponse(BaseModel):
    answer: str
    sources: List[ChatSource] = []
    course_id: Optional[int] = None
    confidence: Optional[str] = "Medium"  # NEW: High/Medium/Low confidence
    metadata: Optional[Dict[str, Any]] = {}  # NEW: Additional metadata
    session_id: Optional[int] = None
