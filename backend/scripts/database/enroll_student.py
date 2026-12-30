"""Enroll student1 in course 5 for testing"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from app.database.connection import SessionLocal
from app.models.course import Enrollment

db = SessionLocal()
try:
    # Enroll student1 (id=4) in course 5
    enrollment = Enrollment(student_id=4, course_id=5)
    db.add(enrollment)
    db.commit()
    print("✓ Student1 (student1@gmail.com) enrolled in Course 5")
    print("  Now student can access course materials and chat!")
except Exception as e:
    print(f"✗ Error: {e}")
    db.rollback()
finally:
    db.close()
