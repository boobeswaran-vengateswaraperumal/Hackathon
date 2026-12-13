
from datetime import datetime, date

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database import Base


# =========================
# STUDENTS
# =========================

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=True)
    password_hash = Column(String(255), nullable=True)
    preferred_lang = Column(String(20), default="en")
    target_cgpa = Column(Float, default=8.5)
    created_at = Column(DateTime, default=datetime.utcnow)

    tasks = relationship("Task", back_populates="student", cascade="all, delete-orphan")
    exams = relationship("Exam", back_populates="student", cascade="all, delete-orphan")
    kits = relationship("StudyKit", back_populates="student", cascade="all, delete-orphan")
    focus_sessions = relationship("FocusSession", back_populates="student", cascade="all, delete-orphan")
    habits = relationship("Habit", back_populates="student", cascade="all, delete-orphan")
    attendance = relationship("Attendance", back_populates="student", cascade="all, delete-orphan")
    expenses = relationship("Expense", back_populates="student", cascade="all, delete-orphan")
    cards = relationship("RevisionCard", back_populates="student", cascade="all, delete-orphan")
    doubts = relationship("Doubt", back_populates="student", cascade="all, delete-orphan")
    notes = relationship("Note", back_populates="student", cascade="all, delete-orphan")
    applications = relationship("InternshipApplication", back_populates="student", cascade="all, delete-orphan")
    marks = relationship("PerformanceRecord", back_populates="student", cascade="all, delete-orphan")
    syllabus_units = relationship("SyllabusUnit", back_populates="student", cascade="all, delete-orphan")


# =========================
# TASK MANAGER
# =========================

class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    priority = Column(String(30), default="Medium")
    category = Column(String(100), default="Study")

    due_date = Column(Date, nullable=True)
    completed = Column(Boolean, default=False)
    recurring = Column(String(30), nullable=True)
    subtasks = Column(JSON, default=list)

    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    student = relationship("Student", back_populates="tasks")


# =========================
# EXAMS AND REVISION
# =========================

class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    subject = Column(String(150), nullable=False)
    exam_name = Column(String(200), nullable=False)
    exam_date = Column(Date, nullable=False)

    syllabus_percentage = Column(Float, default=0)
    preparation_level = Column(String(50), default="Not Started")

    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("Student", back_populates="exams")


class SyllabusUnit(Base):
    __tablename__ = "syllabus_units"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    subject = Column(String(150), nullable=False)
    unit_code = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)

    coverage_percentage = Column(Float, default=0)
    pyq_frequency = Column(Integer, default=1)
    prerequisites = Column(JSON, default=list)

    student = relationship("Student", back_populates="syllabus_units")


class RevisionCard(Base):
    __tablename__ = "revision_cards"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    subject = Column(String(150), default="General")
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)

    repetition = Column(Integer, default=0)
    interval_days = Column(Integer, default=1)
    ease_factor = Column(Float, default=2.5)
    next_review = Column(Date, default=date.today)

    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("Student", back_populates="cards")


# =========================
# STUDY KITS AND NOTES
# =========================

class StudyKit(Base):
    __tablename__ = "study_kits"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    topic = Column(String(255), nullable=False)
    summary = Column(Text, default="")
    formulas = Column(JSON, default=list)
    flashcards = Column(JSON, default=list)
    quiz = Column(JSON, default=list)

    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("Student", back_populates="kits")


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    title = Column(String(255), nullable=False)
    subject = Column(String(150), default="General")
    content = Column(Text, default="")

    pinned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    student = relationship("Student", back_populates="notes")


# =========================
# FOCUS AND POMODORO
# =========================

class FocusSession(Base):
    __tablename__ = "focus_sessions"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    duration_minutes = Column(Integer, nullable=False)
    completed = Column(Boolean, default=True)
    subject = Column(String(150), default="General")

    distraction_count = Column(Integer, default=0)
    focus_score = Column(Float, default=0)

    started_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("Student", back_populates="focus_sessions")


# =========================
# DAILY HABITS
# =========================

class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    habit_date = Column(Date, default=date.today)
    water_glasses = Column(Integer, default=0)
    sleep_hours = Column(Float, default=0)
    mood = Column(String(50), default="Good")
    revision_done = Column(Boolean, default=False)
    exercise_done = Column(Boolean, default=False)

    student = relationship("Student", back_populates="habits")

    __table_args__ = (
        UniqueConstraint("student_id", "habit_date", name="uq_student_habit_date"),
    )


# =========================
# ATTENDANCE
# =========================

class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    subject = Column(String(150), nullable=False)
    total_classes = Column(Integer, default=0)
    attended_classes = Column(Integer, default=0)

    student = relationship("Student", back_populates="attendance")


# =========================
# EXPENSE TRACKER
# =========================

class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    title = Column(String(200), nullable=False)
    category = Column(String(100), default="Other")
    amount = Column(Float, nullable=False)
    expense_date = Column(Date, default=date.today)

    student = relationship("Student", back_populates="expenses")


# =========================
# PEER DOUBT SHARING
# =========================

class Doubt(Base):
    __tablename__ = "doubts"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    subject = Column(String(150), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, default="")

    status = Column(String(30), default="Open")
    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("Student", back_populates="doubts")


# =========================
# INTERNSHIP TRACKER
# =========================

class InternshipApplication(Base):
    __tablename__ = "internship_applications"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    company = Column(String(200), nullable=False)
    role = Column(String(200), nullable=False)
    application_link = Column(Text, default="")
    status = Column(String(50), default="Interested")
    applied_date = Column(Date, nullable=True)
    notes = Column(Text, default="")

    student = relationship("Student", back_populates="applications")


# =========================
# PERFORMANCE ANALYTICS
# =========================

class PerformanceRecord(Base):
    __tablename__ = "performance_records"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    subject = Column(String(150), nullable=False)
    assessment_name = Column(String(200), nullable=False)
    marks_obtained = Column(Float, nullable=False)
    total_marks = Column(Float, nullable=False)

    assessment_date = Column(Date, default=date.today)

    student = relationship("Student", back_populates="marks")


# =========================
# COMPETITIVE EXAM TRACKER
# =========================

class CompetitiveExamProgress(Base):
    __tablename__ = "competitive_exam_progress"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    exam_name = Column(String(100), default="GATE")
    subject = Column(String(150), nullable=False)
    topic = Column(String(200), nullable=False)

    completed = Column(Boolean, default=False)
    mock_score = Column(Float, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
