# Routers package
from .auth import router as auth_router
from .courses import router as courses_router
from .materials import router as materials_router
from .chat import router as chat_router
from .exams import router as exams_router
from .results import router as results_router
from .analytics import router as analytics_router
from .student import router as student_router
from .qa import router as qa_router
from .pyq import router as pyq_router

__all__ = [
    "auth_router", "courses_router", "materials_router",
    "chat_router", "exams_router", "results_router", "analytics_router",
    "student_router", "qa_router", "pyq_router",
]
