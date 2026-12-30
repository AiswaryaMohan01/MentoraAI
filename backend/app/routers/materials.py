import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from ..database.connection import get_db
from ..models.user import User
from ..models.course import Course
from ..models.course_teacher import course_teachers
from ..models.material import Material
from ..schemas.course import MaterialResponse
from ..utils.security import get_current_user, require_teacher
from ..utils.file_utils import validate_file, generate_file_path, save_upload_file
from ..services.rag_service import rag_service
from ..services import dify_service
router = APIRouter(prefix="/materials", tags=["Materials"])


async def _ingest_document_background(
    file_path: str,
    course_id: int,
    material_id: int,
    file_name: str,
    db_url: str,
):
    """Background task: ingest document with Q&A generation and update DB."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from ..models.material import Material as Mat

    engine = None
    db = None
    try:
        # Create completely separate engine with its own pool for background task
        engine = create_engine(
            db_url, 
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            poolclass=None  # Don't use connection pooling for background tasks
        )
        SessionLocal = sessionmaker(bind=engine)
        db = SessionLocal()

        # Use new Q&A generation method
        result = rag_service.ingest_document_with_qa(
            file_path, 
            course_id, 
            material_id, 
            file_name
        )

        mat = db.query(Mat).filter(Mat.id == material_id).first()
        if mat:
            mat.is_indexed = 1
            db.commit()
        
        print(f"[RAG] Successfully indexed {file_name}: {result['chunks']} chunks, {result['qa_pairs']} Q&A pairs")
        
    except Exception as e:
        print(f"[RAG] Ingestion error for material {material_id}: {e}")
        import traceback
        traceback.print_exc()
        
        # Mark as failed
        try:
            if db is None:
                engine_temp = create_engine(db_url, poolclass=None)
                SessionLocal = sessionmaker(bind=engine_temp)
                db = SessionLocal()
            
            mat = db.query(Mat).filter(Mat.id == material_id).first()
            if mat:
                mat.is_indexed = -1  # -1 = failed
                db.commit()
        except Exception as e2:
            print(f"[RAG] Failed to mark material as failed: {e2}")
    finally:
        # Always clean up database connections
        if db:
            try:
                db.close()
            except:
                pass
        if engine:
            try:
                engine.dispose()
            except:
                pass


@router.post("/upload", response_model=MaterialResponse, status_code=201)
async def upload_material(
    course_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Teacher uploads a course material (PDF/DOCX/PPTX/TXT/MD). RAG ingestion runs in background."""
    
    # Validate course_id is provided
    if not course_id:
        raise HTTPException(status_code=400, detail="Course ID is required")
    
    # Check if teacher has access to this course
    has_access = db.execute(
        course_teachers.select().where(
            course_teachers.c.course_id == course_id,
            course_teachers.c.teacher_id == teacher.id
        )
    ).first()
    
    if not has_access:
        raise HTTPException(status_code=404, detail="Course not found or access denied")

    validate_file(file)
    
    # Check for duplicate by filename in this course
    existing_by_name = db.query(Material).filter(
        Material.course_id == course_id,
        Material.file_name == file.filename
    ).first()
    
    if existing_by_name:
        raise HTTPException(
            status_code=409, 
            detail=f"A file named '{file.filename}' already exists in this course"
        )

    file_path = generate_file_path(file.filename, course_id)
    file_size, file_hash = await save_upload_file(file, file_path)
    
    # Check for duplicate by content hash in this course
    existing_by_hash = db.query(Material).filter(
        Material.course_id == course_id,
        Material.file_hash == file_hash
    ).first()
    
    if existing_by_hash:
        # Remove the file we just saved since it's a duplicate
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=409,
            detail=f"This file content already exists as '{existing_by_hash.file_name}'"
        )

    material = Material(
        course_id=course_id,
        file_name=file.filename,
        file_path=file_path,
        file_type=os.path.splitext(file.filename)[1].lower(),
        file_size=file_size,
        file_hash=file_hash,
        is_indexed=0,  # Will be indexed by background queue
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    # Auto-upload to Dify KB (non-blocking)
    course_obj = db.query(Course).filter(Course.id == course_id).first()
    if course_obj and course_obj.dify_dataset_id:
        try:
            dify_result = await dify_service.upload_document(
                dataset_id=course_obj.dify_dataset_id,
                file_path=file_path,
                file_name=file.filename,
            )
            doc_id = dify_result.get("document", {}).get("id")
            if doc_id:
                material.dify_document_id = doc_id
                db.commit()
                db.refresh(material)
        except Exception as e:
            print(f"[DIFY] Upload failed for '{file.filename}': {e}")
            # Non-blocking — material still saved even if Dify fails
    else:
        print(f"[DIFY] No dataset_id for course {course_id}, skipping Dify upload")

    # Queue the file for background indexing (non-blocking)
    from ..services.indexing_queue_progressive import progressive_indexing_queue as indexing_queue
    print(f"[UPLOAD] About to queue file for indexing: {file.filename}")
    try:
        indexing_queue.add_task(
            file_path=file_path,
            course_id=course_id,
            material_id=material.id,
            file_name=file.filename
        )
        print(f"[UPLOAD] Successfully queued for indexing: {file.filename}")
    except Exception as e:
        print(f"[UPLOAD] Failed to queue for indexing: {e}")
        import traceback
        traceback.print_exc()

    return material


@router.get("/course/{course_id}", response_model=List[MaterialResponse])
def list_materials(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all materials for a course."""
    return db.query(Material).filter(Material.course_id == course_id).all()


@router.get("/{material_id}/status")
def get_material_status(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get the indexing status of a specific material with progress tracking.
    Used for polling to update UI in real-time.
    
    Status codes:
    - 0 = processing
    - 1 = indexed (fully complete)
    - 2 = partially_indexed (queryable but still processing)
    - -1 = failed
    """
    material = db.query(Material).filter(Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")
    
    # Check access
    course = db.query(Course).filter(Course.id == material.course_id).first()
    if current_user.role == "teacher":
        if course.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")
    elif current_user.role == "student":
        from ..models.course import Enrollment
        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == material.course_id
        ).first()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Not enrolled in this course")
    
    # Map is_indexed values to status strings
    status_map = {
        0: "processing",
        1: "indexed",
        2: "partially_indexed",  # NEW: Queryable but still processing
        -1: "failed"
    }
    
    # Get progress (default to 0 if column doesn't exist yet)
    progress = getattr(material, 'progress', 0) if hasattr(material, 'progress') else 0
    
    return {
        "material_id": material.id,
        "status": status_map.get(material.is_indexed, "unknown"),
        "is_indexed": material.is_indexed,
        "progress": progress,  # 0-100 percentage
        "file_name": material.file_name,
        "queryable": material.is_indexed in [1, 2]  # Can query if indexed or partially indexed
    }


@router.get("/download/{material_id}")
def download_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Download a course material file."""
    from fastapi.responses import FileResponse
    from ..models.course import Enrollment
    
    material = db.query(Material).filter(Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")
    
    # Check access: teacher owns course OR student is enrolled
    course = db.query(Course).filter(Course.id == material.course_id).first()
    if current_user.role == "teacher":
        if course.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")
    elif current_user.role == "student":
        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == material.course_id
        ).first()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Not enrolled in this course")
    
    if not os.path.exists(material.file_path):
        raise HTTPException(status_code=404, detail="File not found on server")
    
    return FileResponse(
        path=material.file_path,
        filename=material.file_name,
        media_type="application/octet-stream"
    )


@router.delete("/{material_id}", status_code=204)
async def delete_material(
    material_id: int,
    db: Session = Depends(get_db),
    teacher: User = Depends(require_teacher),
):
    """Teacher deletes a material."""
    material = db.query(Material).filter(Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")

    course = db.query(Course).filter(
        Course.id == material.course_id,
        Course.teacher_id == teacher.id
    ).first()
    if not course:
        raise HTTPException(status_code=403, detail="Access denied")

    if os.path.exists(material.file_path):
        os.remove(material.file_path)
        
    # Sync delete from Dify KB
    if material.dify_document_id:
        course_obj = db.query(Course).filter(Course.id == material.course_id).first()
        if course_obj and course_obj.dify_dataset_id:
            await dify_service.delete_document(
                dataset_id=course_obj.dify_dataset_id,
                document_id=material.dify_document_id,
            )
    db.delete(material)
    db.commit()
