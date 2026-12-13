-- StudySprint Pro PostgreSQL Database Schema
-- Generated from models.py and main.py

-- 1. STUDENTS
CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE,
    password_hash VARCHAR(255),
    preferred_lang VARCHAR(20) DEFAULT 'en',
    target_cgpa DOUBLE PRECISION DEFAULT 8.5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_students_email ON students (email);

-- 2. TASKS
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT DEFAULT '',
    priority VARCHAR(30) DEFAULT 'Medium',
    category VARCHAR(100) DEFAULT 'Study',
    due_date DATE,
    completed BOOLEAN DEFAULT FALSE,
    recurring VARCHAR(30),
    subtasks JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_tasks_student_id ON tasks (student_id);

-- 3. EXAMS
CREATE TABLE IF NOT EXISTS exams (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject VARCHAR(150) NOT NULL,
    exam_name VARCHAR(200) NOT NULL,
    exam_date DATE NOT NULL,
    syllabus_percentage DOUBLE PRECISION DEFAULT 0,
    preparation_level VARCHAR(50) DEFAULT 'Not Started',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_exams_student_id ON exams (student_id);

-- 4. SYLLABUS UNITS
CREATE TABLE IF NOT EXISTS syllabus_units (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject VARCHAR(150) NOT NULL,
    unit_code VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    coverage_percentage DOUBLE PRECISION DEFAULT 0,
    pyq_frequency INTEGER DEFAULT 1,
    prerequisites JSONB DEFAULT '[]'::jsonb
);

CREATE INDEX IF NOT EXISTS ix_syllabus_units_student_id ON syllabus_units (student_id);

-- 5. REVISION CARDS (SM-2 Spaced Repetition)
CREATE TABLE IF NOT EXISTS revision_cards (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject VARCHAR(150) DEFAULT 'General',
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    repetition INTEGER DEFAULT 0,
    interval_days INTEGER DEFAULT 1,
    ease_factor DOUBLE PRECISION DEFAULT 2.5,
    next_review DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_revision_cards_student_id ON revision_cards (student_id);

-- 6. STUDY KITS
CREATE TABLE IF NOT EXISTS study_kits (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    topic VARCHAR(255) NOT NULL,
    summary TEXT DEFAULT '',
    formulas JSONB DEFAULT '[]'::jsonb,
    flashcards JSONB DEFAULT '[]'::jsonb,
    quiz JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_study_kits_student_id ON study_kits (student_id);

-- 7. NOTES
CREATE TABLE IF NOT EXISTS notes (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    subject VARCHAR(150) DEFAULT 'General',
    content TEXT DEFAULT '',
    pinned BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_notes_student_id ON notes (student_id);

-- 8. FOCUS SESSIONS
CREATE TABLE IF NOT EXISTS focus_sessions (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    duration_minutes INTEGER NOT NULL,
    completed BOOLEAN DEFAULT TRUE,
    subject VARCHAR(150) DEFAULT 'General',
    distraction_count INTEGER DEFAULT 0,
    focus_score DOUBLE PRECISION DEFAULT 0,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_focus_sessions_student_id ON focus_sessions (student_id);

-- 9. HABITS
CREATE TABLE IF NOT EXISTS habits (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    habit_date DATE DEFAULT CURRENT_DATE,
    water_glasses INTEGER DEFAULT 0,
    sleep_hours DOUBLE PRECISION DEFAULT 0,
    mood VARCHAR(50) DEFAULT 'Good',
    revision_done BOOLEAN DEFAULT FALSE,
    exercise_done BOOLEAN DEFAULT FALSE,
    CONSTRAINT uq_student_habit_date UNIQUE (student_id, habit_date)
);

CREATE INDEX IF NOT EXISTS ix_habits_student_id ON habits (student_id);

-- 10. ATTENDANCE
CREATE TABLE IF NOT EXISTS attendance (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject VARCHAR(150) NOT NULL,
    total_classes INTEGER DEFAULT 0,
    attended_classes INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS ix_attendance_student_id ON attendance (student_id);

-- 11. EXPENSES
CREATE TABLE IF NOT EXISTS expenses (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    category VARCHAR(100) DEFAULT 'Other',
    amount DOUBLE PRECISION NOT NULL,
    expense_date DATE DEFAULT CURRENT_DATE
);

CREATE INDEX IF NOT EXISTS ix_expenses_student_id ON expenses (student_id);

-- 12. DOUBTS
CREATE TABLE IF NOT EXISTS doubts (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject VARCHAR(150) NOT NULL,
    question TEXT NOT NULL,
    answer TEXT DEFAULT '',
    status VARCHAR(30) DEFAULT 'Open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_doubts_student_id ON doubts (student_id);

-- 13. INTERNSHIP APPLICATIONS
CREATE TABLE IF NOT EXISTS internship_applications (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    company VARCHAR(200) NOT NULL,
    role VARCHAR(200) NOT NULL,
    application_link TEXT DEFAULT '',
    status VARCHAR(50) DEFAULT 'Interested',
    applied_date DATE,
    notes TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS ix_internship_applications_student_id ON internship_applications (student_id);

-- 14. PERFORMANCE RECORDS
CREATE TABLE IF NOT EXISTS performance_records (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    subject VARCHAR(150) NOT NULL,
    assessment_name VARCHAR(200) NOT NULL,
    marks_obtained DOUBLE PRECISION NOT NULL,
    total_marks DOUBLE PRECISION NOT NULL,
    assessment_date DATE DEFAULT CURRENT_DATE
);

CREATE INDEX IF NOT EXISTS ix_performance_records_student_id ON performance_records (student_id);

-- 15. COMPETITIVE EXAM PROGRESS
CREATE TABLE IF NOT EXISTS competitive_exam_progress (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    exam_name VARCHAR(100) DEFAULT 'GATE',
    subject VARCHAR(150) NOT NULL,
    topic VARCHAR(200) NOT NULL,
    completed BOOLEAN DEFAULT FALSE,
    mock_score DOUBLE PRECISION,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_competitive_exam_progress_student_id ON competitive_exam_progress (student_id);