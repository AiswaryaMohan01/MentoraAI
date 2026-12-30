from pydantic import BaseModel
from typing import List, Optional


class CourseAnalytics(BaseModel):
    course_id: int
    course_name: str
    total_students: int
    total_materials: int
    total_exams: int
    average_score: Optional[float]
    top_scorer: Optional[str]
    exam_pass_rate: Optional[float]


class StudentProgress(BaseModel):
    student_id: int
    student_name: str
    exams_taken: int
    average_score: float
    rank: Optional[int]


class ExamStats(BaseModel):
    exam_id: int
    exam_title: str
    total_submissions: int
    average_score: float
    highest_score: float
    lowest_score: float
    pass_rate: float
