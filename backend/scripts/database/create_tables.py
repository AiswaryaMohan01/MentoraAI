"""
Run this script once to manually create all database tables.
Usage: python create_tables.py (from inside the backend folder with venv active)
"""
import sys
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from app.database.connection import engine, Base
from app.models.user import User
from app.models.course import Course, Enrollment
from app.models.material import Material
from app.models.exam import Exam, Question, Result, Assignment

print("Creating all tables...")
Base.metadata.create_all(bind=engine)
print("✅ Tables created successfully!")
print("Tables:", list(Base.metadata.tables.keys()))
