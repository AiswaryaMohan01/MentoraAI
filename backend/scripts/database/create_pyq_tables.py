"""Create PYQ tables in database"""
import sys
import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from app.database.connection import engine, Base
from app.models import PYQDocument, ExtractedQuestion, QuestionCluster

print("Creating PYQ tables...")
Base.metadata.create_all(bind=engine)
print("✅ PYQ tables created successfully!")
