from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, Time
from sqlalchemy.orm import relationship
from database import Base  # Safe to import now since Base is defined in database.py

class Student(Base):
    __tablename__ = 'students'
    
    id = Column(Integer, primary_key=True)
    student_id = Column(String(50), unique=True, nullable=False) # e.g., "011211021"
    name = Column(String(100))
    password = Column(String(100), default="12345")
    cgpa = Column(Float, default=0.0)
    level = Column(Integer, default=1)
    department = Column(String(100)) # Full name: e.g., "Computer Science"
    payment_cleared = Column(Boolean, default=True)
    evaluation_done = Column(Boolean, default=True)
    
    # NEW: Stores completed course codes as a string (e.g., "CSE1110,MAT1101")
    completed_courses = Column(String(500), default="") 

    # Relationships
    assignments = relationship("Assignment", back_populates="student", cascade="all, delete-orphan")
    preferences = relationship("Preference", back_populates="student", uselist=False)


class Course(Base):
    __tablename__ = 'courses'
    id = Column(Integer, primary_key=True)
    course_code = Column(String(20), unique=True) # e.g., "CSE2111"
    course_name = Column(String(100))
    credits = Column(Integer, default=3)
    
    # NEW: To filter by department code (e.g., '01' for CSE, '21' for BBA)
    department_code = Column(String(10)) 
    
    # NEW: Prerequisite Logic
    # prerequisite_id points to the 'id' of another course in this same table
    prerequisite_id = Column(Integer, ForeignKey('courses.id'), nullable=True)
    
    # Relationships
    sections = relationship("Section", back_populates="course", lazy='subquery')
    # Access the prerequisite course object directly via: course.prerequisite_course
    prerequisite_course = relationship("Course", remote_side=[id])


class Section(Base):
    __tablename__ = 'sections'
    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey('courses.id'))
    course_code = Column(String(20)) # Redundant but helpful for quick CSV matching
    section_name = Column(String(10)) # e.g., "A", "B", "C"
    day_pattern = Column(String(20))  # e.g., "Sat-Tue"
    start_time = Column(String(20))   # Store as string for easy UI display: "08:30 AM"
    end_time = Column(String(20))
    room = Column(String(20))
    capacity = Column(Integer, default=40)

    # Relationships
    course = relationship("Course", back_populates="sections")
    assignments = relationship("Assignment", back_populates="section")


class Preference(Base):
    __tablename__ = 'preferences'
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('students.id'), unique=True)
    
    # Stores comma-separated IDs of selected sections: "101,204,305"
    preferred_sections = Column(String(500)) 

    # Relationships
    student = relationship("Student", back_populates="preferences")


class Assignment(Base):
    __tablename__ = 'assignments'
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('students.id'))
    section_id = Column(Integer, ForeignKey('sections.id'))
    
    # Metadata for the AI Solver
    is_ai_generated = Column(Boolean, default=True)
    fitness_score = Column(Float, nullable=True)

    # Relationships
    student = relationship("Student", back_populates="assignments")
    section = relationship("Section", back_populates="assignments")