from sqlalchemy import Column, Integer, ForeignKey, DateTime, Table
from sqlalchemy.sql import func
from ..database.connection import Base

# Many-to-many association table for teachers and courses
course_teachers = Table(
    'course_teachers',
    Base.metadata,
    Column('id', Integer, primary_key=True, index=True),
    Column('course_id', Integer, ForeignKey('courses.id', ondelete='CASCADE'), nullable=False),
    Column('teacher_id', Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
    Column('added_at', DateTime(timezone=True), server_default=func.now())
)
