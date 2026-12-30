"""
Migration: Add course_teachers table and migrate existing data.
This allows multiple teachers to share the same course.
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from sqlalchemy import create_engine, text
from app.config import settings

def migrate():
    engine = create_engine(settings.DATABASE_URL)
    
    with engine.connect() as conn:
        # Create course_teachers table
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS course_teachers (
                id SERIAL PRIMARY KEY,
                course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
                teacher_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                added_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            )
        """))
        conn.commit()
        
        # Add unique constraint
        try:
            conn.execute(text("""
                ALTER TABLE course_teachers 
                ADD CONSTRAINT course_teachers_unique 
                UNIQUE(course_id, teacher_id)
            """))
            conn.commit()
        except Exception as e:
            # Constraint may already exist
            conn.rollback()
            print(f"Note: Unique constraint may already exist: {e}")
        
        # Migrate existing courses: add original creators to course_teachers
        conn.execute(text("""
            INSERT INTO course_teachers (course_id, teacher_id, added_at)
            SELECT id, teacher_id, created_at
            FROM courses
            WHERE NOT EXISTS (
                SELECT 1 FROM course_teachers ct 
                WHERE ct.course_id = courses.id 
                AND ct.teacher_id = courses.teacher_id
            )
        """))
        
        conn.commit()
        print("✅ Migration complete!")
        print("   - Created course_teachers table")
        print("   - Added unique constraint")
        print("   - Migrated existing course creators to course_teachers")

if __name__ == "__main__":
    migrate()
