"""
Migration: Add file_hash column to materials table for duplicate detection
Run this script once to add the new column
"""
import sys
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from sqlalchemy import text
from app.database.connection import engine

def migrate():
    """Add file_hash column to materials table"""
    try:
        with engine.connect() as conn:
            # Check if column already exists
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='materials' AND column_name='file_hash'
            """))
            
            if result.fetchone():
                print("✓ file_hash column already exists")
                return
            
            # Add the column
            conn.execute(text("""
                ALTER TABLE materials 
                ADD COLUMN file_hash VARCHAR(64)
            """))
            conn.commit()
            
            print("✓ Successfully added file_hash column to materials table")
            
    except Exception as e:
        print(f"✗ Migration failed: {e}")
        raise

if __name__ == "__main__":
    print("=" * 60)
    print("Database Migration: Add file_hash column")
    print("=" * 60)
    migrate()
    print("=" * 60)
    print("Migration completed!")
    print("=" * 60)
