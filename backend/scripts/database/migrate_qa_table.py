"""
Database Migration: Add generated_qa table for pre-generated Q&A system
Run this script to create the new table
"""

import sys
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from app.database.connection import engine, Base
from app.models.qa import GeneratedQA
from app.models.course import Course
from app.models.material import Material

def migrate():
    print("Creating generated_qa table...")
    
    try:
        # Create only the GeneratedQA table
        GeneratedQA.__table__.create(bind=engine, checkfirst=True)
        print("✓ generated_qa table created successfully!")
        
        # Verify table exists
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        if 'generated_qa' in tables:
            print(f"✓ Verified: generated_qa table exists")
            columns = [col['name'] for col in inspector.get_columns('generated_qa')]
            print(f"  Columns: {', '.join(columns)}")
        else:
            print("✗ Error: Table was not created")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Migration failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Database Migration: Generated Q&A System")
    print("=" * 60)
    
    success = migrate()
    
    if success:
        print("\n" + "=" * 60)
        print("Migration completed successfully!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Restart your backend server")
        print("2. Upload documents - Q&A pairs will be auto-generated")
        print("3. Test chat - it will use hybrid query (pre-gen + dynamic)")
    else:
        print("\n" + "=" * 60)
        print("Migration failed! Please check the error above.")
        print("=" * 60)
        sys.exit(1)
