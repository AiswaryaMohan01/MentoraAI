"""Re-index failed materials"""
import sys
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from sqlalchemy import text
from app.database.connection import engine, SessionLocal
from app.models.material import Material
from app.services.rag_service import rag_service
from app.config import settings

def reindex_failed_materials():
    db = SessionLocal()
    try:
        # Get all failed materials (is_indexed = -1 or 0)
        failed_materials = db.query(Material).filter(
            Material.is_indexed.in_([0, -1])
        ).all()
        
        print(f"\nFound {len(failed_materials)} documents to re-index\n")
        
        for material in failed_materials:
            print(f"Re-indexing: {material.file_name} (ID: {material.id})")
            
            try:
                # Check if file exists
                if not os.path.exists(material.file_path):
                    print(f"  ✗ File not found: {material.file_path}")
                    continue
                
                # Try to ingest with Q&A generation
                result = rag_service.ingest_document_with_qa(
                    material.file_path,
                    material.course_id,
                    material.id,
                    material.file_name
                )
                
                # Mark as indexed
                material.is_indexed = 1
                db.commit()
                
                print(f"  ✓ Success: {result['chunks']} chunks, {result['qa_pairs']} Q&A pairs")
                
            except Exception as e:
                print(f"  ✗ Error: {str(e)}")
                material.is_indexed = -1
                db.commit()
        
        print(f"\n{'='*60}")
        print("Re-indexing complete!")
        print(f"{'='*60}")
        
    finally:
        db.close()

if __name__ == "__main__":
    print("="*60)
    print("Re-indexing Failed Materials")
    print("="*60)
    reindex_failed_materials()
