"""
Check document indexing status and force re-index if needed
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from sqlalchemy.orm import Session
from app.database.connection import SessionLocal
from app.models.material import Material
from app.services.rag_service import rag_service

def check_and_reindex():
    db = SessionLocal()
    try:
        materials = db.query(Material).filter(Material.is_indexed == 0).all()
        
        if not materials:
            print("✅ All documents are indexed!")
            return
        
        print(f"\n⚠️  Found {len(materials)} documents that need indexing:\n")
        
        for mat in materials:
            print(f"ID: {mat.id} | Course: {mat.course_id} | File: {mat.file_name}")
            print(f"   Status: {'Indexed' if mat.is_indexed else 'NOT INDEXED'}")
            print(f"   Path: {mat.file_path}")
            
            # Try to index
            try:
                print(f"   🔄 Indexing...")
                rag_service.ingest_document(
                    file_path=mat.file_path,
                    course_id=mat.course_id,
                    filename=mat.file_name,
                )
                mat.is_indexed = 1
                db.commit()
                print(f"   ✅ Indexed successfully!\n")
            except Exception as e:
                print(f"   ❌ Failed: {str(e)}\n")
        
        print("\n" + "="*60)
        print("Indexing complete! Restart backend and try chat again.")
        print("="*60)
        
    finally:
        db.close()

if __name__ == "__main__":
    check_and_reindex()
