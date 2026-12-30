from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class QuestionCreate(BaseModel):
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_answer: str  # A, B, C, or D
    marks: int = 1


class QuestionResponse(BaseModel):
    id: int
    exam_id: int
    question_text: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    marks: int

    class Config:
        from_attributes = True


class QuestionWithAnswer(QuestionResponse):
    correct_answer: str


class ExamCreate(BaseModel):
    exam_title: str
    exam_date: Optional[datetime] = None
    duration_minutes: int = 60


class ExamResponse(BaseModel):
    id: int
    course_id: int
    exam_title: str
    exam_date: Optional[datetime]
    duration_minutes: int
    created_at: datetime
    questions: List[QuestionResponse] = []

    class Config:
        from_attributes = True


class ExamSubmit(BaseModel):
    exam_id: int
    answers: dict  # {question_id: "A"/"B"/"C"/"D"}


class ResultResponse(BaseModel):
    id: int
    student_id: int
    exam_id: int
    score: float
    total_marks: float
    rank: Optional[int]
    submitted_at: datetime

    class Config:
        from_attributes = True
