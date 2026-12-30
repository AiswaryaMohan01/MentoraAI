# Models package - import all models to ensure they're registered with SQLAlchemy
from .user import User, UserRole
from .course import Course, Enrollment
from .material import Material
from .exam import Exam, Question, Result, Assignment
from .qa import GeneratedQA
from .pyq import PYQDocument, ExtractedQuestion, QuestionCluster
from .document_chunk import DocumentChunk
from .query_cache import QueryCache
from .chat import ChatSession, ChatMessage

__all__ = [
    "User", "UserRole",
    "Course", "Enrollment",
    "Material",
    "Exam", "Question", "Result", "Assignment",
    "GeneratedQA",
    "PYQDocument", "ExtractedQuestion", "QuestionCluster",
    "DocumentChunk", "QueryCache",
    "ChatSession", "ChatMessage",
]
