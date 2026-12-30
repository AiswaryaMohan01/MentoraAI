"""
Update PYQ tables for semantic clustering
- Make question_hash nullable in extracted_questions table
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from app.database.connection import engine
from sqlalchemy import text

def upgrade():
    """Apply database changes"""
    with engine.connect() as conn:
        # Make question_hash nullable
        conn.execute(text("""
            ALTER TABLE extracted_questions 
            ALTER COLUMN question_hash DROP NOT NULL;
        """))
        conn.commit()
        print("✓ Updated extracted_questions table - question_hash is now nullable")

if __name__ == "__main__":
    print("Upgrading database schema for semantic PYQ clustering...")
    upgrade()
    print("✓ Migration complete!")
