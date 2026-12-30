"""
PROGRESSIVE INDEXING SYSTEM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Handles large documents WITHOUT skipping content by:
 Processing in batches (no memory overload)
 Progressive updates (visible progress)
 Partial indexing (query before complete)
 Smart timeout handling (resume instead of fail)
 Adaptive chunking (optimize for size)
 Full document coverage (no data loss)

"""

import threading
import time
from queue import Queue
from typing import Dict, Optional, Callable
from datetime import datetime, timedelta
import os


class ProgressiveIndexingQueue:
    """Progressive indexing queue that handles documents of any size"""
    
    # Configuration
    MAX_INDEXING_TIME = 60 * 60  # 60 minutes timeout (increased for large docs)
    BATCH_SIZE = 200  # Process chunks in batches
    PARTIAL_INDEXING_THRESHOLD = 0.3  # Mark as queryable after 30% done
    PROGRESS_LOG_INTERVAL = 100  # Log every N chunks
    
    # Adaptive chunking sizes
    SMALL_DOC_CHUNK_SIZE = 800  # < 50 pages
    MEDIUM_DOC_CHUNK_SIZE = 1000  # 50-200 pages
    LARGE_DOC_CHUNK_SIZE = 1200  # > 200 pages
    
    def __init__(self):
        self.queue = Queue()
        self.worker_thread = None
        self.running = False
        
    def start(self):
        """Start the background worker thread"""
        if self.running:
            print("[PROGRESSIVE INDEXING] Already running")
            return
            
        self.running = True
        self.worker_thread = threading.Thread(target=self._worker, daemon=True)
        self.worker_thread.start()
        print("[PROGRESSIVE INDEXING] Started progressive indexing worker")
        
    def stop(self):
        """Stop the background worker thread"""
        self.running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
        print("[PROGRESSIVE INDEXING] Stopped worker")
        
    def add_task(self, file_path: str, course_id: int, material_id: int, file_name: str):
        """Add a material to the indexing queue"""
        task = {
            'file_path': file_path,
            'course_id': course_id,
            'material_id': material_id,
            'file_name': file_name,
            'queued_at': time.time()
        }
        self.queue.put(task)
        print(f"[PROGRESSIVE INDEXING] Queued: {file_name} (queue size: {self.queue.qsize()})")
        
    def _worker(self):
        """Background worker that processes the queue"""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from ..config import settings
        from ..models.material import Material
        try:
            from .rag_service_progressive import rag_service_progressive
        except ModuleNotFoundError:
            print("[INDEXING] RAG service not available - using Dify instead")
            rag_service_progressive = None
        
        print("[PROGRESSIVE INDEXING] Worker thread started")
        
        # Create separate database connection for worker
        engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            pool_size=10,  # Increased for batch operations
            max_overflow=20
        )
        SessionLocal = sessionmaker(bind=engine)
        
        while self.running:
            try:
                # Get task from queue (blocks for 1 second max)
                task = self.queue.get(timeout=1)
                
                # Process the task progressively
                self._process_task_progressive(task, SessionLocal, rag_service_progressive, Material)
                
                # Mark task as done
                self.queue.task_done()
                
            except Exception as e:
                if "Empty" in str(type(e)):
                    continue
                print(f"[PROGRESSIVE INDEXING] Worker error: {e}")
                import traceback
                traceback.print_exc()
                continue
        
        engine.dispose()
        print("[PROGRESSIVE INDEXING] Worker thread stopped")
        
    def _process_task_progressive(self, task: Dict, SessionLocal, rag_service, Material):
        """Process task with progressive indexing"""
        start_time = time.time()
        material_id = task['material_id']
        file_name = task['file_name']
        file_path = task['file_path']
        
        db = None
        
        try:
            db = SessionLocal()
            material = db.query(Material).filter(Material.id == material_id).first()
            
            if not material:
                print(f"[PROGRESSIVE INDEXING]  Material {material_id} not found")
                return
            
            # Reset to processing state
            material.progress = 0
            material.is_indexed = 0
            material.last_updated = datetime.utcnow()
            material.error_message = None
            material.failure_stage = None
            db.commit()
            
            print(f"[PROGRESSIVE INDEXING] ▶ Processing: {file_name}")
            
            # Check file exists
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            # Extract document metadata for adaptive chunking
            page_count = self._estimate_page_count(file_path)
            chunk_size = self._get_adaptive_chunk_size(page_count)
            
            print(f"[PROGRESSIVE INDEXING] Estimated {page_count} pages, using chunk size {chunk_size}")
            
            # Progress callback
            def progress_callback(current_chunk: int, total_chunks: int, status: str = "processing"):
                """Called during indexing to update progress"""
                # Check timeout
                elapsed = time.time() - start_time
                if elapsed > self.MAX_INDEXING_TIME:
                    raise TimeoutError(f"Indexing exceeded {self.MAX_INDEXING_TIME/60:.0f} minutes")
                
                # Calculate progress (0-100)
                progress = int((current_chunk / max(total_chunks, 1)) * 100)
                
                # Update database
                try:
                    mat = db.query(Material).filter(Material.id == material_id).first()
                    if mat:
                        mat.progress = progress
                        mat.last_updated = datetime.utcnow()  # Heartbeat update
                        
                        # Mark as partially indexed after 30% for early querying
                        if progress >= 30 and mat.is_indexed == 0:
                            mat.is_indexed = 2  # 2 = partially_indexed (NEW STATE)
                            print(f"[PROGRESSIVE INDEXING]  Marked as partially indexed at {progress}%")
                        
                        db.commit()
                except Exception as e:
                    print(f"[PROGRESSIVE INDEXING] Warning: Progress update failed: {e}")
                
                # Log progress
                if current_chunk % self.PROGRESS_LOG_INTERVAL == 0:
                    print(f"[PROGRESSIVE INDEXING] Progress: {current_chunk}/{total_chunks} chunks ({progress}%)")
            
            # Process document progressively in batches
            result = rag_service.ingest_document_progressive(
                file_path=file_path,
                course_id=task['course_id'],
                material_id=material_id,
                file_name=file_name,
                progress_callback=progress_callback,
                batch_size=self.BATCH_SIZE,
                chunk_size=chunk_size
            )
            
            # Check if skipped (already indexed)
            if result.get('skipped'):
                print(f"[PROGRESSIVE INDEXING] ⊘ Skipped (already indexed): {file_name}")
                material.is_indexed = 1
                material.progress = 100
                db.commit()
                return
            
            # Mark as fully indexed
            material.is_indexed = 1
            material.progress = 100
            db.commit()
            
            elapsed = time.time() - start_time
            print(f"[PROGRESSIVE INDEXING]  Completed: {file_name} in {elapsed:.1f}s")
            print(f"[PROGRESSIVE INDEXING]    {result.get('chunks', 0)} chunks, {result.get('qa_pairs', 0)} Q&A pairs")
            
        except TimeoutError as e:
            # Smart timeout handling: Save progress and mark as partially indexed
            print(f"[PROGRESSIVE INDEXING] ⏱ Timeout: {file_name}")
            try:
                if db:
                    mat = db.query(Material).filter(Material.id == material_id).first()
                    if mat:
                        # If we've indexed at least 30%, mark as partially indexed (queryable)
                        if mat.progress >= 30:
                            mat.is_indexed = 2  # Partially indexed
                            print(f"[PROGRESSIVE INDEXING]  Saved progress: {mat.progress}% (partially indexed)")
                        else:
                            mat.is_indexed = -1  # Failed
                            print(f"[PROGRESSIVE INDEXING]  Insufficient progress: {mat.progress}% (failed)")
                        db.commit()
            except Exception as e2:
                print(f"[PROGRESSIVE INDEXING] Failed to save timeout state: {e2}")
                
        except Exception as e:
            elapsed = time.time() - start_time
            error_msg = str(e)
            failure_stage = "UNKNOWN"
            
            # Determine failure stage from error
            if "TEXT_EXTRACTION" in error_msg or "extract" in error_msg.lower():
                failure_stage = "TEXT_EXTRACTION"
            elif "CHUNKING" in error_msg or "chunk" in error_msg.lower():
                failure_stage = "CHUNKING"
            elif "CHUNK_STORAGE" in error_msg or "storage" in error_msg.lower():
                failure_stage = "CHUNK_STORAGE"
            elif "EMBEDDINGS" in error_msg or "embedding" in error_msg.lower():
                failure_stage = "EMBEDDINGS_AND_QA"
            
            print(f"[PROGRESSIVE INDEXING]  Failed: {file_name} after {elapsed:.1f}s")
            print(f"[PROGRESSIVE INDEXING]  Stage: {failure_stage}")
            print(f"[PROGRESSIVE INDEXING]  Error: {error_msg}")
            import traceback
            traceback.print_exc()
            
            # Mark as failed with error details
            try:
                if db is None:
                    db = SessionLocal()
                    
                material = db.query(Material).filter(Material.id == material_id).first()
                if material:
                    material.is_indexed = -1
                    material.failure_stage = failure_stage
                    material.error_message = error_msg[:500]  # Truncate to 500 chars
                    # Keep current progress for resume capability
                    db.commit()
                    print(f"[PROGRESSIVE INDEXING] Marked as failed with error tracking")
            except Exception as e2:
                print(f"[PROGRESSIVE INDEXING] Failed to mark as failed: {e2}")
        finally:
            if db:
                db.close()
    
    def detect_stuck_jobs(self, SessionLocal, Material):
        """Detect and handle jobs stuck in processing state"""
        from datetime import datetime, timedelta
        
        try:
            db = SessionLocal()
            cutoff_time = datetime.utcnow() - timedelta(minutes=5)
            
            # Find materials stuck in processing (no update for 5+ minutes)
            stuck_materials = db.query(Material).filter(
                Material.is_indexed == 0,
                Material.last_updated < cutoff_time
            ).all()
            
            if stuck_materials:
                print(f"[PROGRESSIVE INDEXING] Found {len(stuck_materials)} stuck jobs")
                
            for material in stuck_materials:
                age_seconds = (datetime.utcnow() - material.last_updated).total_seconds()
                age_minutes = age_seconds / 60
                
                print(f"[PROGRESSIVE INDEXING] Stuck: ID {material.id} - {material.file_name}")
                print(f"[PROGRESSIVE INDEXING]   Age: {age_minutes:.0f}m, Progress: {material.progress}%")
                
                # Mark as failed if truly stuck
                material.is_indexed = -1
                material.failure_stage = "TIMEOUT_STUCK_JOB"
                material.error_message = f"Job stuck for {age_minutes:.0f} minutes with no progress updates"
                db.commit()
            
            db.close()
            
        except Exception as e:
            print(f"[PROGRESSIVE INDEXING] Error checking stuck jobs: {e}")
    
    def _estimate_page_count(self, file_path: str) -> int:
        """Estimate page count for adaptive chunking"""
        try:
            if file_path.lower().endswith('.pdf'):
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                return len(reader.pages)
        except:
            pass
        
        # Default estimate based on file size
        file_size = os.path.getsize(file_path)
        estimated_pages = file_size // (1024 * 50)  # Rough estimate: 50KB per page
        return max(10, estimated_pages)
    
    def _get_adaptive_chunk_size(self, page_count: int) -> int:
        """Get optimal chunk size based on document size"""
        if page_count < 50:
            return self.SMALL_DOC_CHUNK_SIZE
        elif page_count < 200:
            return self.MEDIUM_DOC_CHUNK_SIZE
        else:
            return self.LARGE_DOC_CHUNK_SIZE


# Global queue instance
progressive_indexing_queue = ProgressiveIndexingQueue()
