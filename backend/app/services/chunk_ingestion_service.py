"""
Document Chunk Ingestion for Hybrid RAG
Integrates with optimized RAG service to store chunks in database
"""

import hashlib
from typing import List, Dict
from sqlalchemy.orm import Session

from ..models.document_chunk import DocumentChunk


class ChunkIngestionService:
    """
    Stores document chunks in database for hybrid retrieval.
    Works alongside the optimized RAG service.
    """
    
    @staticmethod
    def compute_chunk_hash(content: str) -> str:
        """Generate unique hash for chunk content"""
        return hashlib.sha256(content.encode()).hexdigest()
    
    @staticmethod
    def ingest_chunks(
        db: Session,
        chunks_data: List[Dict],
        course_id: int,
        material_id: int,
        source: str
    ) -> int:
        """
        Store chunks in database for hybrid retrieval.
        
        Args:
            chunks_data: List of {text: str, page: int, chunk_idx: int}
            course_id: Course ID
            material_id: Material ID
            source: Document filename
        
        Returns: Number of chunks stored
        """
        try:
            stored_chunks = []
            
            for chunk_info in chunks_data:
                chunk_hash = ChunkIngestionService.compute_chunk_hash(
                    chunk_info['text']
                )
                
                # Check if chunk already exists (deduplication)
                existing = db.query(DocumentChunk).filter(
                    DocumentChunk.chunk_hash == chunk_hash,
                    DocumentChunk.course_id == course_id,
                    DocumentChunk.material_id == material_id
                ).first()
                
                if existing:
                    continue  # Skip duplicate
                
                # Create new chunk
                chunk = DocumentChunk(
                    course_id=course_id,
                    material_id=material_id,
                    content=chunk_info['text'],
                    page_number=chunk_info.get('page'),
                    chunk_index=chunk_info['chunk_idx'],
                    source=source,
                    chunk_hash=chunk_hash,
                    faiss_index=None  # Will be set when FAISS index is built
                )
                
                stored_chunks.append(chunk)
            
            # Bulk insert
            if stored_chunks:
                db.bulk_save_objects(stored_chunks)
                db.commit()
                print(f"[CHUNKS] Stored {len(stored_chunks)} chunks for {source}")
            
            return len(stored_chunks)
            
        except Exception as e:
            print(f"[CHUNKS] Ingestion failed: {e}")
            db.rollback()
            return 0
    
    @staticmethod
    def get_chunks_for_course(
        db: Session,
        course_id: int,
        limit: int = None
    ) -> List[DocumentChunk]:
        """Retrieve all chunks for a course"""
        query = db.query(DocumentChunk).filter(
            DocumentChunk.course_id == course_id
        ).order_by(DocumentChunk.material_id, DocumentChunk.chunk_index)
        
        if limit:
            query = query.limit(limit)
        
        return query.all()
    
    @staticmethod
    def delete_chunks_for_material(
        db: Session,
        material_id: int
    ) -> int:
        """Delete all chunks for a material"""
        try:
            deleted = db.query(DocumentChunk).filter(
                DocumentChunk.material_id == material_id
            ).delete()
            db.commit()
            print(f"[CHUNKS] Deleted {deleted} chunks for material {material_id}")
            return deleted
        except Exception as e:
            print(f"[CHUNKS] Deletion failed: {e}")
            db.rollback()
            return 0


# Global instance
chunk_ingestion_service = ChunkIngestionService()
