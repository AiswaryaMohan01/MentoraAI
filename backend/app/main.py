from dotenv import load_dotenv
from pathlib import Path
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env", override=True)
import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from contextlib import asynccontextmanager


from .config import settings
from .database.connection import engine, Base
from .routers import (
    auth_router, courses_router, materials_router,
    chat_router, exams_router, results_router, analytics_router,
    student_router, qa_router, pyq_router,
)

# Create upload directories
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_PERSIST_DIRECTORY, exist_ok=True)

# Lifespan context manager for startup and shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup
    print("="*60)
    print("MENTORA AI BACKEND STARTING")
    print("="*60)
    
    # Import all models to register them
    from .models import User, Course, Enrollment, Material, Exam, Question, Result, Assignment
    from .models.qa import GeneratedQA
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE courses ADD COLUMN IF NOT EXISTS dify_dataset_id VARCHAR(100)"))
        conn.execute(text("ALTER TABLE materials ADD COLUMN IF NOT EXISTS dify_document_id VARCHAR(100)"))
        conn.execute(
            text(
                """
                UPDATE courses
                SET dify_dataset_id = CASE
                    WHEN id = 5 THEN '90609112-13a1-4f90-9f0c-abc035e7941d'
                    WHEN id = 7 THEN 'abf75fa5-cea9-4610-b3bd-51bba3912d64'
                    ELSE dify_dataset_id
                END
                WHERE id IN (5, 7)
                """
            )
        )
    
    # Start progressive indexing queue
    from .services.indexing_queue_progressive import progressive_indexing_queue as indexing_queue
    indexing_queue.start()
    
    print(f"Docs available at: http://localhost:8000/docs")
    print("="*60)
    
    yield  # Application runs here
    
    # Shutdown
    print("Shutting down...")
    indexing_queue.stop()


# Rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Mentora AI API",
    description="AI-powered learning platform with RAG-based tutoring",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS — allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins in development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(auth_router)
app.include_router(courses_router)
app.include_router(materials_router)
app.include_router(chat_router)
app.include_router(exams_router)
app.include_router(results_router)
app.include_router(analytics_router)
app.include_router(student_router)
app.include_router(qa_router)
app.include_router(pyq_router)


@app.get("/", tags=["Health"])
def root():
    return {
        "message": "Mentora AI API is running",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy", "service": "mentora-ai"}


@app.get("/indexing-status", tags=["Health"])
def indexing_status():
    """Check indexing queue status"""
    from .services.indexing_queue_progressive import progressive_indexing_queue
    return {
        "queue_running": progressive_indexing_queue.running,
        "queue_size": progressive_indexing_queue.queue.qsize(),
        "worker_alive": progressive_indexing_queue.worker_thread.is_alive() if progressive_indexing_queue.worker_thread else False
    }

