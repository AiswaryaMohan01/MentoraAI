import os
import uuid
import hashlib
import aiofiles
from fastapi import UploadFile, HTTPException
from ..config import settings

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".pptx", ".md"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "text/plain",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/markdown",
}


def validate_file(file: UploadFile) -> None:
    """Validate file type. No size limit."""
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )


def generate_file_path(original_filename: str, course_id: int) -> str:
    ext = os.path.splitext(original_filename)[1].lower()
    unique_name = f"{course_id}_{uuid.uuid4().hex}{ext}"
    course_dir = os.path.join(settings.UPLOAD_DIR, str(course_id))
    os.makedirs(course_dir, exist_ok=True)
    return os.path.join(course_dir, unique_name)


async def save_upload_file(file: UploadFile, file_path: str) -> tuple[int, str]:
    """Save uploaded file to disk. Returns (file_size, file_hash)."""
    content = await file.read()
    
    # Calculate SHA-256 hash
    file_hash = hashlib.sha256(content).hexdigest()
    
    # Save file
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)
    
    return len(content), file_hash


def delete_file(file_path: str) -> None:
    if os.path.exists(file_path):
        os.remove(file_path)
