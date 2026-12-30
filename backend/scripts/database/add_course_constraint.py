"""
Add unique constraint to prevent duplicate course names globally
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from sqlalchemy import text
from app.database.connection import engine

def add_global_unique_constraint():
    with engine.connect() as conn:
        try:
            # Drop old constraint if it exists
            conn.execute(text("""
                ALTER TABLE courses 
                DROP CONSTRAINT IF EXISTS unique_teacher_course_name;
            """))
            conn.commit()
            print("✓ Removed old per-teacher constraint")
        except:
            pass
        
        try:
            # Add global unique constraint
            conn.execute(text("""
                ALTER TABLE courses 
                ADD CONSTRAINT unique_course_name 
                UNIQUE (course_name);
            """))
            conn.commit()
            print("✅ Global unique constraint added successfully!")
            print("   Course names are now unique across ALL teachers.")
        except Exception as e:
            if "already exists" in str(e):
                print("✅ Constraint already exists!")
            else:
                print(f"⚠️  Error: {e}")

if __name__ == "__main__":
    add_global_unique_constraint()
