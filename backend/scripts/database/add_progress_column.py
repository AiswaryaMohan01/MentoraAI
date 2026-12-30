"""
Database migration to add progress column to materials table
Run this once to add the progress column
"""

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from sqlalchemy import create_engine, text
from app.config import settings

def add_progress_column():
    """Add progress column to materials table if it doesn't exist"""
    engine = create_engine(settings.DATABASE_URL)
    
    with engine.connect() as conn:
        try:
            # Check if column exists
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='materials' AND column_name='progress'
            """))
            
            if result.fetchone() is None:
                # Add column
                conn.execute(text("""
                    ALTER TABLE materials 
                    ADD COLUMN progress INTEGER DEFAULT 0
                """))
                conn.commit()
                print("✓ Added progress column to materials table")
            else:
                print("✓ Progress column already exists")
                
        except Exception as e:
            print(f"Error adding progress column: {e}")
    
    engine.dispose()

if __name__ == "__main__":
    add_progress_column()
