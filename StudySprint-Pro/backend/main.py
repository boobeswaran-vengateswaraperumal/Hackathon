import os
from datetime import date, datetime, timedelta
from typing import Optional

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models import (
    Student,
    Task,
    Exam,
    SyllabusUnit,
    RevisionCard,
    StudyKit,
    Note,
    FocusSession,
    Habit,
    Attendance,
    Expense,
    Doubt,
    InternshipApplication,
    PerformanceRecord,
    CompetitiveExamProgress,
)

load_dotenv(override=True)

app = FastAPI(
    title="StudySprint Pro API",
    description="Student Academic and Campus Life OS",
    version="1.0.0",
)

# ---------------------------------------------------------
# CORS
# ---------------------------------------------------------

# The frontend lives next to backend/ and is served by this same app in
# production, so the site and the API share one URL and need no CORS setup.
FRONTEND_DIR = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend")
)

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "*")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if FRONTEND_ORIGIN == "*" else [FRONTEND_ORIGIN],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------
# DATABASE INITIALIZATION
# ---------------------------------------------------------

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    print("SUCCESS: StudySprint Pro database tables are ready!")


# ---------------------------------------------------------
# COMMON HELPERS
# ---------------------------------------------------------

def get_student_or_404(db: Session, student_id: int):
    student = db.query(Student).filter(Student.id == student_id).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    return student


def get_record_or_404(db: Session, model, record_id: int, student_id: int):
    record = (
        db.query(model)
        .filter(
            model.id == record_id,
            model.student_id == student_id
        )
        .first()
    )

    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    return record


def save_record(db: Session, record):
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def record_dict(record):
    """Convert a SQLAlchemy record into a JSON-friendly dictionary."""
    if record is None:
        return None

    result = {}

    for column in record.__table__.columns:
        value = getattr(record, column.name)

        if isinstance(value, (date, datetime)):
            value = value.isoformat()

        result[column.name] = value

    return result


# ---------------------------------------------------------
# PYDANTIC REQUEST MODELS
# ---------------------------------------------------------

class LoginRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: Optional[EmailStr] = None
    preferred_lang: str = "en"
    target_cgpa: float = Field(default=8.5, ge=0, le=10)


class TaskCreate(BaseModel):
    student_id: int
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    priority: str = "Medium"
    category: Optional[str] = "General"
    due_date: Optional[date] = None
    recurring: Optional[str] = None
    subtasks: list = Field(default_factory=list)


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    category: Optional[str] = None
    due_date: Optional[date] = None
    completed: Optional[bool] = None
    recurring: Optional[str] = None
    subtasks: Optional[list] = None


class ExamCreate(BaseModel):
    student_id: int
    subject: str
    exam_name: str
    exam_date: date
    syllabus_percentage: float = 0
    preparation_level: str = "Not Started"


class SyllabusCreate(BaseModel):
    student_id: int
    subject: str
    unit_code: Optional[str] = ""
    title: str
    coverage_percentage: float = 0
    pyq_frequency: Optional[int] = 1
    prerequisites: list = Field(default_factory=list)


class SyllabusUpdate(BaseModel):
    subject: Optional[str] = None
    unit_code: Optional[str] = None
    title: Optional[str] = None
    coverage_percentage: Optional[float] = None
    pyq_frequency: Optional[int] = None
    prerequisites: Optional[list] = None


class RevisionCardCreate(BaseModel):
    student_id: int
    subject: str
    question: str
    answer: str


class StudyKitCreate(BaseModel):
    student_id: int
    topic: str
    summary: Optional[str] = ""
    formulas: list = Field(default_factory=list)
    flashcards: list = Field(default_factory=list)
    quiz: list = Field(default_factory=list)


class FocusSessionCreate(BaseModel):
    student_id: int
    duration_minutes: int = Field(ge=1, le=600)
    completed: bool = True
    subject: Optional[str] = None
    distraction_count: int = 0
    focus_score: float = 0


class AttendanceCreate(BaseModel):
    student_id: int
    subject: str
    total_classes: int = Field(ge=0)
    attended_classes: int = Field(ge=0)


class HabitCreate(BaseModel):
    student_id: int
    water_glasses: int = 0
    sleep_hours: float = 0
    mood: Optional[str] = None
    revision_done: bool = False
    exercise_done: bool = False


class ExpenseCreate(BaseModel):
    student_id: int
    title: str
    category: str = "General"
    amount: float = Field(gt=0)
    expense_date: date = Field(default_factory=date.today)


class DoubtCreate(BaseModel):
    student_id: int
    subject: str
    question: str


class NoteCreate(BaseModel):
    student_id: int
    title: str
    subject: Optional[str] = None
    content: str = ""
    pinned: bool = False


class NoteUpdate(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    content: Optional[str] = None
    pinned: Optional[bool] = None


class InternshipCreate(BaseModel):
    student_id: int
    company: str
    role: str
    application_link: Optional[str] = None
    status: str = "Interested"
    applied_date: Optional[date] = None
    notes: Optional[str] = None


class InternshipUpdate(BaseModel):
    company: Optional[str] = None
    role: Optional[str] = None
    application_link: Optional[str] = None
    status: Optional[str] = None
    applied_date: Optional[date] = None
    notes: Optional[str] = None


class PerformanceCreate(BaseModel):
    student_id: int
    subject: str
    assessment_name: str
    marks_obtained: float = Field(ge=0)
    total_marks: float = Field(gt=0)
    assessment_date: date = Field(default_factory=date.today)


class CompetitiveProgressCreate(BaseModel):
    student_id: int
    exam_name: str = "GATE"
    subject: str
    topic: str
    completed: bool = False
    mock_score: Optional[float] = None


class AIRequest(BaseModel):
    student_id: int
    question: Optional[str] = None
    subject: Optional[str] = None
    exam_date: Optional[date] = None
    available_hours: float = 3
    goals: list = Field(default_factory=list)


# ---------------------------------------------------------
# HOME AND HEALTH
# ---------------------------------------------------------

@app.get("/")
def home():
    index_file = os.path.join(FRONTEND_DIR, "index.html")

    if os.path.isfile(index_file):
        return FileResponse(index_file)

    return {
        "success": True,
        "message": "Welcome to StudySprint Pro API",
        "status": "running",
    }


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")

        return {
            "success": True,
            "database": "connected",
            "project": "StudySprint Pro",
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Database connection failed: {str(error)}",
        )


# ---------------------------------------------------------
# STUDENT LOGIN (Name-only supported)
# ---------------------------------------------------------

@app.post("/api/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    clean_name = data.name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Name is required")

    student = None

    if data.email:
        student = (
            db.query(Student)
            .filter(Student.email == str(data.email))
            .first()
        )

    if not student:
        student = (
            db.query(Student)
            .filter(Student.name == clean_name)
            .first()
        )

    if student:
        student.name = clean_name
        student.preferred_lang = data.preferred_lang
        student.target_cgpa = data.target_cgpa

        if data.email:
            student.email = str(data.email)

        db.commit()
        db.refresh(student)

    else:
        student = Student(
            name=clean_name,
            email=str(data.email) if data.email else None,
            preferred_lang=data.preferred_lang,
            target_cgpa=data.target_cgpa,
        )
        save_record(db, student)

    return {
        "success": True,
        "message": "Login successful",
        "student": record_dict(student),
        "student_id": student.id,
    }


# ---------------------------------------------------------
# TASK MANAGER
# ---------------------------------------------------------

@app.get("/api/tasks")
def get_tasks(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    tasks = (
        db.query(Task)
        .filter(Task.student_id == student_id)
        .order_by(Task.created_at.desc())
        .all()
    )

    return {"success": True, "data": [record_dict(t) for t in tasks]}


@app.post("/api/tasks")
def create_task(data: TaskCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    task = Task(
        student_id=data.student_id,
        title=data.title,
        description=data.description,
        priority=data.priority,
        category=data.category,
        due_date=data.due_date,
        recurring=data.recurring,
        subtasks=data.subtasks,
        completed=False,
    )

    save_record(db, task)

    return {"success": True, "data": record_dict(task)}


@app.patch("/api/tasks/{task_id}")
def update_task(
    task_id: int,
    data: TaskUpdate,
    student_id: int,
    db: Session = Depends(get_db),
):
    task = get_record_or_404(db, Task, task_id, student_id)

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(task, key, value)

    save_record(db, task)

    return {"success": True, "data": record_dict(task)}


@app.patch("/api/tasks/{task_id}/toggle")
def toggle_task(task_id: int, student_id: int, db: Session = Depends(get_db)):
    task = get_record_or_404(db, Task, task_id, student_id)

    task.completed = not task.completed

    if task.completed:
        task.completed_at = datetime.utcnow()
    else:
        task.completed_at = None

    save_record(db, task)

    return {"success": True, "data": record_dict(task)}


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, student_id: int, db: Session = Depends(get_db)):
    task = get_record_or_404(db, Task, task_id, student_id)

    db.delete(task)
    db.commit()

    return {"success": True, "message": "Task deleted"}


@app.post("/api/tasks/clear-completed")
def clear_completed_tasks(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    deleted = (
        db.query(Task)
        .filter(
            Task.student_id == student_id,
            Task.completed.is_(True),
        )
        .delete(synchronize_session=False)
    )

    db.commit()

    return {"success": True, "deleted_count": deleted}


# ---------------------------------------------------------
# EXAMS
# ---------------------------------------------------------

@app.get("/api/exams")
def get_exams(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    exams = (
        db.query(Exam)
        .filter(Exam.student_id == student_id)
        .order_by(Exam.exam_date.asc())
        .all()
    )

    return {"success": True, "data": [record_dict(e) for e in exams]}


@app.post("/api/exams")
def create_exam(data: ExamCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    exam = Exam(**data.model_dump())
    save_record(db, exam)

    return {"success": True, "data": record_dict(exam)}


@app.delete("/api/exams/{exam_id}")
def delete_exam(exam_id: int, student_id: int, db: Session = Depends(get_db)):
    exam = get_record_or_404(db, Exam, exam_id, student_id)

    db.delete(exam)
    db.commit()

    return {"success": True, "message": "Exam deleted"}


# ---------------------------------------------------------
# STUDY KITS
# ---------------------------------------------------------

@app.get("/api/study-kits")
def get_study_kits(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    kits = (
        db.query(StudyKit)
        .filter(StudyKit.student_id == student_id)
        .order_by(StudyKit.id.desc())
        .all()
    )

    return {"success": True, "data": [record_dict(k) for k in kits]}


@app.post("/api/study-kits")
def create_study_kit(data: StudyKitCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    kit = StudyKit(**data.model_dump())
    save_record(db, kit)

    return {"success": True, "data": record_dict(kit)}


# ---------------------------------------------------------
# FOCUS SESSIONS AND DASHBOARD STATISTICS
# ---------------------------------------------------------

@app.post("/api/focus-sessions")
def create_focus_session(
    data: FocusSessionCreate,
    db: Session = Depends(get_db),
):
    get_student_or_404(db, data.student_id)

    session = FocusSession(**data.model_dump())
    save_record(db, session)

    return {"success": True, "data": record_dict(session)}


@app.get("/api/stats")
def get_stats(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    tasks = db.query(Task).filter(Task.student_id == student_id).all()
    sessions = (
        db.query(FocusSession)
        .filter(FocusSession.student_id == student_id)
        .all()
    )

    total_tasks = len(tasks)
    completed_tasks = sum(1 for task in tasks if task.completed)
    focus_minutes = sum(
        session.duration_minutes
        for session in sessions
        if session.completed
    )

    completion_rate = (
        round(completed_tasks / total_tasks * 100, 1)
        if total_tasks else 0
    )

    return {
        "success": True,
        "data": {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "pending_tasks": total_tasks - completed_tasks,
            "completion_rate": completion_rate,
            "focus_minutes": focus_minutes,
            "focus_hours": round(focus_minutes / 60, 2),
            "focus_sessions": len(sessions),
        },
    }


# ---------------------------------------------------------
# SYLLABUS TRACKER
# ---------------------------------------------------------

@app.get("/api/syllabus")
def get_syllabus(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    units = (
        db.query(SyllabusUnit)
        .filter(SyllabusUnit.student_id == student_id)
        .order_by(SyllabusUnit.subject, SyllabusUnit.id)
        .all()
    )

    return {"success": True, "data": [record_dict(u) for u in units]}


@app.post("/api/syllabus")
def create_syllabus_unit(data: SyllabusCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    unit = SyllabusUnit(**data.model_dump())
    save_record(db, unit)

    return {"success": True, "data": record_dict(unit)}


@app.patch("/api/syllabus/{unit_id}")
def update_syllabus_unit(
    unit_id: int,
    student_id: int,
    data: SyllabusUpdate,
    db: Session = Depends(get_db),
):
    unit = get_record_or_404(db, SyllabusUnit, unit_id, student_id)

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(unit, key, value)

    save_record(db, unit)

    return {"success": True, "data": record_dict(unit)}


@app.delete("/api/syllabus/{unit_id}")
def delete_syllabus_unit(
    unit_id: int,
    student_id: int,
    db: Session = Depends(get_db),
):
    unit = get_record_or_404(db, SyllabusUnit, unit_id, student_id)

    db.delete(unit)
    db.commit()

    return {"success": True, "message": "Syllabus unit deleted"}


# ---------------------------------------------------------
# SPACED REPETITION / REVISION CARDS
# ---------------------------------------------------------

@app.get("/api/revision-cards")
def get_revision_cards(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    cards = (
        db.query(RevisionCard)
        .filter(RevisionCard.student_id == student_id)
        .order_by(RevisionCard.next_review.asc())
        .all()
    )

    return {"success": True, "data": [record_dict(c) for c in cards]}


@app.post("/api/revision-cards")
def create_revision_card(
    data: RevisionCardCreate,
    db: Session = Depends(get_db),
):
    get_student_or_404(db, data.student_id)

    card = RevisionCard(
        student_id=data.student_id,
        subject=data.subject,
        question=data.question,
        answer=data.answer,
        repetition=0,
        interval_days=1,
        ease_factor=2.5,
        next_review=date.today(),
    )

    save_record(db, card)

    return {"success": True, "data": record_dict(card)}


@app.post("/api/revision-cards/{card_id}/review")
def review_revision_card(
    card_id: int,
    student_id: int,
    quality: int,
    db: Session = Depends(get_db),
):
    if quality < 0 or quality > 5:
        raise HTTPException(
            status_code=400,
            detail="Quality must be between 0 and 5",
        )

    card = get_record_or_404(db, RevisionCard, card_id, student_id)

    # SM-2 spaced repetition algorithm
    if quality < 3:
        card.repetition = 0
        card.interval_days = 1
    else:
        if card.repetition == 0:
            card.interval_days = 1
        elif card.repetition == 1:
            card.interval_days = 6
        else:
            card.interval_days = round(
                card.interval_days * card.ease_factor
            )

        card.repetition += 1

    card.ease_factor = max(
        1.3,
        card.ease_factor
        + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)),
    )

    card.next_review = date.today() + timedelta(
        days=card.interval_days
    )

    save_record(db, card)

    return {"success": True, "data": record_dict(card)}


# ---------------------------------------------------------
# ATTENDANCE TRACKER
# ---------------------------------------------------------

@app.get("/api/attendance")
def get_attendance(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    records = (
        db.query(Attendance)
        .filter(Attendance.student_id == student_id)
        .all()
    )

    data = []

    for item in records:
        percentage = (
            item.attended_classes / item.total_classes * 100
            if item.total_classes > 0 else 0
        )

        data.append({
            **record_dict(item),
            "attendance_percentage": round(percentage, 2),
        })

    return {"success": True, "data": data}


@app.post("/api/attendance")
def create_attendance(
    data: AttendanceCreate,
    db: Session = Depends(get_db),
):
    get_student_or_404(db, data.student_id)

    if data.attended_classes > data.total_classes:
        raise HTTPException(
            status_code=400,
            detail="Attended classes cannot exceed total classes",
        )

    attendance = Attendance(**data.model_dump())
    save_record(db, attendance)

    return {"success": True, "data": record_dict(attendance)}


@app.patch("/api/attendance/{attendance_id}")
def update_attendance(
    attendance_id: int,
    student_id: int,
    total_classes: int,
    attended_classes: int,
    db: Session = Depends(get_db),
):
    attendance = get_record_or_404(
        db, Attendance, attendance_id, student_id
    )

    if total_classes < 0 or attended_classes < 0:
        raise HTTPException(status_code=400, detail="Invalid class count")

    if attended_classes > total_classes:
        raise HTTPException(
            status_code=400,
            detail="Attended classes cannot exceed total classes",
        )

    attendance.total_classes = total_classes
    attendance.attended_classes = attended_classes

    save_record(db, attendance)

    return {"success": True, "data": record_dict(attendance)}


@app.delete("/api/attendance/{attendance_id}")
def delete_attendance(
    attendance_id: int,
    student_id: int,
    db: Session = Depends(get_db),
):
    attendance = get_record_or_404(
        db, Attendance, attendance_id, student_id
    )

    db.delete(attendance)
    db.commit()

    return {"success": True, "message": "Attendance record deleted"}


@app.get("/api/attendance/prediction")
def attendance_prediction(
    student_id: int,
    target_percentage: float = 75,
    db: Session = Depends(get_db),
):
    get_student_or_404(db, student_id)

    records = (
        db.query(Attendance)
        .filter(Attendance.student_id == student_id)
        .all()
    )

    results = []

    for item in records:
        total = item.total_classes
        attended = item.attended_classes
        percentage = attended / total * 100 if total else 0

        if percentage >= target_percentage:
            can_miss = int(
                (attended / (target_percentage / 100)) - total
            )
            need_to_attend = 0
        else:
            need_to_attend = int(
                ((target_percentage / 100) * total - attended)
                / (1 - target_percentage / 100)
            ) + 1
            can_miss = 0

        results.append({
            "subject": item.subject,
            "attendance_percentage": round(percentage, 2),
            "classes_to_attend": max(0, need_to_attend),
            "classes_that_can_be_missed": max(0, can_miss),
            "target_percentage": target_percentage,
        })

    return {"success": True, "data": results}


# ---------------------------------------------------------
# DAILY HABITS
# ---------------------------------------------------------

@app.get("/api/habits/today")
def get_today_habit(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    habit = (
        db.query(Habit)
        .filter(
            Habit.student_id == student_id,
            Habit.habit_date == date.today(),
        )
        .first()
    )

    return {
        "success": True,
        "data": record_dict(habit) if habit else None,
    }


@app.post("/api/habits/today")
def save_today_habit(data: HabitCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    habit = (
        db.query(Habit)
        .filter(
            Habit.student_id == data.student_id,
            Habit.habit_date == date.today(),
        )
        .first()
    )

    if habit:
        for key, value in data.model_dump(
            exclude={"student_id"}
        ).items():
            setattr(habit, key, value)
    else:
        habit = Habit(
            **data.model_dump(),
            habit_date=date.today(),
        )

    save_record(db, habit)

    return {"success": True, "data": record_dict(habit)}


# ---------------------------------------------------------
# EXPENSE TRACKER
# ---------------------------------------------------------

@app.get("/api/expenses")
def get_expenses(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    expenses = (
        db.query(Expense)
        .filter(Expense.student_id == student_id)
        .order_by(Expense.expense_date.desc())
        .all()
    )

    total = sum(item.amount for item in expenses)

    return {
        "success": True,
        "data": [record_dict(e) for e in expenses],
        "total_expense": round(total, 2),
    }


@app.post("/api/expenses")
def create_expense(data: ExpenseCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    expense = Expense(**data.model_dump())
    save_record(db, expense)

    return {"success": True, "data": record_dict(expense)}


@app.delete("/api/expenses/{expense_id}")
def delete_expense(
    expense_id: int,
    student_id: int,
    db: Session = Depends(get_db),
):
    expense = get_record_or_404(db, Expense, expense_id, student_id)

    db.delete(expense)
    db.commit()

    return {"success": True, "message": "Expense deleted"}


# ---------------------------------------------------------
# DOUBT SHARING
# ---------------------------------------------------------

@app.get("/api/doubts")
def get_doubts(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    doubts = (
        db.query(Doubt)
        .filter(Doubt.student_id == student_id)
        .order_by(Doubt.created_at.desc())
        .all()
    )

    return {"success": True, "data": [record_dict(d) for d in doubts]}


@app.post("/api/doubts")
def create_doubt(data: DoubtCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    doubt = Doubt(
        student_id=data.student_id,
        subject=data.subject,
        question=data.question,
        status="Open",
    )

    save_record(db, doubt)

    return {"success": True, "data": record_dict(doubt)}


@app.patch("/api/doubts/{doubt_id}/reply")
def reply_to_doubt(
    doubt_id: int,
    student_id: int,
    answer: str,
    db: Session = Depends(get_db),
):
    doubt = get_record_or_404(db, Doubt, doubt_id, student_id)

    doubt.answer = answer
    doubt.status = "Answered"

    save_record(db, doubt)

    return {"success": True, "data": record_dict(doubt)}


# ---------------------------------------------------------
# NOTES
# ---------------------------------------------------------

@app.get("/api/notes")
def get_notes(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    notes = (
        db.query(Note)
        .filter(Note.student_id == student_id)
        .order_by(Note.pinned.desc(), Note.updated_at.desc())
        .all()
    )

    return {"success": True, "data": [record_dict(n) for n in notes]}


@app.post("/api/notes")
def create_note(data: NoteCreate, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    note = Note(**data.model_dump())
    save_record(db, note)

    return {"success": True, "data": record_dict(note)}


@app.patch("/api/notes/{note_id}")
def update_note(
    note_id: int,
    student_id: int,
    data: NoteUpdate,
    db: Session = Depends(get_db),
):
    note = get_record_or_404(db, Note, note_id, student_id)

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(note, key, value)

    note.updated_at = datetime.utcnow()
    save_record(db, note)

    return {"success": True, "data": record_dict(note)}


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int, student_id: int, db: Session = Depends(get_db)):
    note = get_record_or_404(db, Note, note_id, student_id)

    db.delete(note)
    db.commit()

    return {"success": True, "message": "Note deleted"}


# ---------------------------------------------------------
# INTERNSHIP AND PLACEMENT TRACKER
# ---------------------------------------------------------

@app.get("/api/internships")
def get_internships(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    applications = (
        db.query(InternshipApplication)
        .filter(InternshipApplication.student_id == student_id)
        .order_by(InternshipApplication.id.desc())
        .all()
    )

    return {
        "success": True,
        "data": [record_dict(a) for a in applications],
    }


@app.post("/api/internships")
def create_internship(
    data: InternshipCreate,
    db: Session = Depends(get_db),
):
    get_student_or_404(db, data.student_id)

    application = InternshipApplication(**data.model_dump())
    save_record(db, application)

    return {"success": True, "data": record_dict(application)}


@app.patch("/api/internships/{application_id}")
def update_internship(
    application_id: int,
    student_id: int,
    data: InternshipUpdate,
    db: Session = Depends(get_db),
):
    application = get_record_or_404(
        db, InternshipApplication, application_id, student_id
    )

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(application, key, value)

    save_record(db, application)

    return {"success": True, "data": record_dict(application)}


@app.delete("/api/internships/{application_id}")
def delete_internship(
    application_id: int,
    student_id: int,
    db: Session = Depends(get_db),
):
    application = get_record_or_404(
        db, InternshipApplication, application_id, student_id
    )

    db.delete(application)
    db.commit()

    return {"success": True, "message": "Internship application deleted"}


# ---------------------------------------------------------
# PERFORMANCE ANALYTICS
# ---------------------------------------------------------

@app.get("/api/performance")
def get_performance(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    records = (
        db.query(PerformanceRecord)
        .filter(PerformanceRecord.student_id == student_id)
        .order_by(PerformanceRecord.assessment_date.asc())
        .all()
    )

    data = []

    for item in records:
        percentage = (
            item.marks_obtained / item.total_marks * 100
            if item.total_marks else 0
        )

        data.append({
            **record_dict(item),
            "percentage": round(percentage, 2),
        })

    return {"success": True, "data": data}


@app.post("/api/performance")
def create_performance(
    data: PerformanceCreate,
    db: Session = Depends(get_db),
):
    get_student_or_404(db, data.student_id)

    if data.marks_obtained > data.total_marks:
        raise HTTPException(
            status_code=400,
            detail="Marks obtained cannot exceed total marks",
        )

    performance = PerformanceRecord(**data.model_dump())
    save_record(db, performance)

    return {"success": True, "data": record_dict(performance)}


# ---------------------------------------------------------
# COMPETITIVE EXAM / GATE TRACKER
# ---------------------------------------------------------

@app.get("/api/competitive-progress")
def get_competitive_progress(
    student_id: int,
    db: Session = Depends(get_db),
):
    get_student_or_404(db, student_id)

    records = (
        db.query(CompetitiveExamProgress)
        .filter(CompetitiveExamProgress.student_id == student_id)
        .order_by(CompetitiveExamProgress.subject)
        .all()
    )

    return {"success": True, "data": [record_dict(r) for r in records]}


@app.post("/api/competitive-progress")
def create_competitive_progress(
    data: CompetitiveProgressCreate,
    db: Session = Depends(get_db),
):
    get_student_or_404(db, data.student_id)

    progress = CompetitiveExamProgress(**data.model_dump())
    save_record(db, progress)

    return {"success": True, "data": record_dict(progress)}


@app.patch("/api/competitive-progress/{progress_id}")
def update_competitive_progress(
    progress_id: int,
    student_id: int,
    completed: Optional[bool] = None,
    mock_score: Optional[float] = None,
    db: Session = Depends(get_db),
):
    progress = get_record_or_404(
        db, CompetitiveExamProgress, progress_id, student_id
    )

    if completed is not None:
        progress.completed = completed

    if mock_score is not None:
        progress.mock_score = mock_score

    progress.updated_at = datetime.utcnow()

    save_record(db, progress)

    return {"success": True, "data": record_dict(progress)}


# ---------------------------------------------------------
# EXAM READINESS ESTIMATE
# ---------------------------------------------------------

@app.get("/api/readiness")
def exam_readiness(student_id: int, db: Session = Depends(get_db)):
    get_student_or_404(db, student_id)

    exams = (
        db.query(Exam)
        .filter(Exam.student_id == student_id)
        .order_by(Exam.exam_date.asc())
        .all()
    )

    syllabus = (
        db.query(SyllabusUnit)
        .filter(SyllabusUnit.student_id == student_id)
        .all()
    )

    results = []

    average_syllabus = (
        sum(unit.coverage_percentage for unit in syllabus) / len(syllabus)
        if syllabus else 0
    )

    for exam in exams:
        days_left = (exam.exam_date - date.today()).days

        if syllabus:
            subject_units = [
                unit for unit in syllabus
                if unit.subject.lower() == exam.subject.lower()
            ]

            coverage = (
                sum(unit.coverage_percentage for unit in subject_units)
                / len(subject_units)
                if subject_units else exam.syllabus_percentage
            )
        else:
            coverage = exam.syllabus_percentage

        readiness = min(100, max(0, coverage))

        results.append({
            "exam_id": exam.id,
            "subject": exam.subject,
            "exam_name": exam.exam_name,
            "exam_date": exam.exam_date.isoformat(),
            "days_left": days_left,
            "syllabus_coverage": round(coverage, 1),
            "readiness_score": round(readiness, 1),
            "status": (
                "Exam passed" if days_left < 0
                else "Urgent" if days_left <= 7
                else "On track" if readiness >= 70
                else "Needs preparation"
            ),
        })

    return {
        "success": True,
        "data": results,
        "overall_syllabus_coverage": round(average_syllabus, 1),
        "note": "Readiness is an estimate based on recorded syllabus coverage.",
    }


# ---------------------------------------------------------
# 16-MARK ANSWER EVALUATOR
# ---------------------------------------------------------

class EvaluateRequest(BaseModel):
    answer: str = Field(min_length=10)
    subject: Optional[str] = None
    question: Optional[str] = None


@app.post("/api/evaluate")
def evaluate_answer(data: EvaluateRequest):
    words = data.answer.split()
    word_count = len(words)

    keyword_count = len({
        word.strip(".,:;()[]{}").lower()
        for word in words
        if len(word) > 5
    })

    length_score = min(4, word_count / 75)
    structure_score = 0

    lower_answer = data.answer.lower()

    if "introduction" in lower_answer:
        structure_score += 1

    if "conclusion" in lower_answer:
        structure_score += 1

    if any(term in lower_answer for term in [
        "example", "diagram", "figure", "algorithm", "advantages"
    ]):
        structure_score += 1

    content_score = min(8, keyword_count / 8)
    total_score = min(
        16,
        round(length_score + structure_score + content_score, 1),
    )

    return {
        "success": True,
        "data": {
            "estimated_marks": total_score,
            "maximum_marks": 16,
            "word_count": word_count,
            "feedback": (
                "Add more relevant technical points and examples."
                if total_score < 10
                else "Good structure. Review technical accuracy and completeness."
            ),
            "note": "This is an automatic heuristic estimate, not an official mark.",
        },
    }


# ---------------------------------------------------------
# AI SERVICE
# ---------------------------------------------------------

async def ask_ai(prompt: str):
    api_key = os.getenv("AI_API_KEY", "").strip()
    base_url = os.getenv(
        "AI_BASE_URL",
        "https://api.openai.com/v1",
    ).strip().rstrip("/")
    model = os.getenv("AI_MODEL", "").strip()

    if not api_key or not model:
        return None

    url = f"{base_url}/chat/completions"

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are StudySprint Pro, a helpful academic study assistant. "
                    "Explain concepts clearly, accurately, and step by step."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.5,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                url,
                json=payload,
                headers=headers,
            )

            response.raise_for_status()
            result = response.json()

            return result["choices"][0]["message"]["content"]

    except Exception:
        return None


@app.post("/api/ai/doubt-solver")
async def ai_doubt_solver(data: AIRequest, db: Session = Depends(get_db)):
    get_student_or_404(db, data.student_id)

    if not data.question or not data.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Please enter your question",
        )

    prompt = (
        f"Subject: {data.subject or 'General'}\n"
        f"Student question: {data.question}\n\n"
        "Explain the answer step by step. Include a simple example "
        "and a short summary at the end."
    )

    answer = await ask_ai(prompt)

    if answer is None:
        answer = (
            "Demo mode: Your AI provider is not configured or is temporarily "
            "unavailable. Start by identifying the key concept in the question, "
            "write down the known information, solve one step at a time, and "
            "verify the final result. Configure AI_API_KEY and AI_MODEL in "
            "your backend .env file to enable the connected AI service."
        )

    return {
        "success": True,
        "answer": answer,
        "mode": "AI" if os.getenv("AI_API_KEY") else "Demo",
    }


@app.post("/api/ai/study-plan")
async def ai_study_plan(data: AIRequest, db: Session = Depends(get_db)):
    student = get_student_or_404(db, data.student_id)

    tasks = (
        db.query(Task)
        .filter(
            Task.student_id == data.student_id,
            Task.completed.is_(False),
        )
        .order_by(Task.due_date.asc())
        .limit(20)
        .all()
    )

    exams = (
        db.query(Exam)
        .filter(
            Exam.student_id == data.student_id,
            Exam.exam_date >= date.today(),
        )
        .order_by(Exam.exam_date.asc())
        .limit(10)
        .all()
    )

    task_text = "\n".join(
        f"- {task.title} | Priority: {task.priority} | Due: {task.due_date}"
        for task in tasks
    ) or "No pending tasks recorded."

    exam_text = "\n".join(
        f"- {exam.subject}: {exam.exam_name} on {exam.exam_date}"
        for exam in exams
    ) or "No upcoming exams recorded."

    prompt = f"""
Create a practical study plan for this student.

Student: {student.name}
Available study hours per day: {data.available_hours}
Student goals: {", ".join(data.goals) if data.goals else "Improve academic performance"}

Pending tasks:
{task_text}

Upcoming exams:
{exam_text}

Create a realistic daily plan with breaks, priority order,
revision time, and a short explanation of why the tasks are ordered this way.
"""

    plan = await ask_ai(prompt)

    if plan is None:
        plan = (
            "Demo Study Plan\n\n"
            "1. Start with the nearest upcoming exam or highest-priority task.\n"
            "2. Study in focused blocks of 45–50 minutes.\n"
            "3. Take a 5–10 minute break between blocks.\n"
            "4. Spend the final 20 minutes revising what you studied.\n"
            "5. Review unfinished tasks and plan tomorrow before stopping.\n\n"
            "Add your exams and pending tasks to receive a more tailored plan. "
            "Configure your AI provider in .env to enable generated plans."
        )

    return {
        "success": True,
        "plan": plan,
        "mode": "AI" if os.getenv("AI_API_KEY") else "Demo",
    }

# ---------------------------------------------------------
# STATIC FRONTEND
# Mounted last on purpose: every /api route above wins,
# everything else is served from the frontend folder.
# ---------------------------------------------------------

if os.path.isdir(FRONTEND_DIR):
    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIR, html=True),
        name="frontend",
    )
