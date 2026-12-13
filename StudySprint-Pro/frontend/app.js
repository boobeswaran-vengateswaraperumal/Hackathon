// In production the API and this page are served from the same origin.
// Locally (file:// or Live Server) we fall back to the uvicorn dev server.
const LOCAL_API_BASE = "http://127.0.0.1:8001";

const IS_LOCAL =
    window.location.protocol === "file:" ||
    ["localhost", "127.0.0.1"].includes(window.location.hostname);

const API_BASE = window.STUDYSPRINT_API_BASE || (IS_LOCAL ? LOCAL_API_BASE : window.location.origin);

let studentId = Number(localStorage.getItem("studysprint_student_id")) || null;
let studentName = localStorage.getItem("studysprint_student_name") || "";
let studentEmail = localStorage.getItem("studysprint_student_email") || "";

let appData = {
    tasks: [],
    exams: [],
    studyKits: [],
    revision: [],
    syllabus: [],
    notes: [],
    doubts: [],
    attendance: [],
    expenses: [],
    internships: [],
    performance: [],
    gate: [],
    habits: null,
    stats: {},
    readiness: []
};

let timerSeconds = 25 * 60;
let timerRemaining = timerSeconds;
let timerInterval = null;
let timerRunning = false;
let timerSubject = "";
let audioContext = null;
let soundSource = null;
let soundNode = null;

const $ = (id) => document.getElementById(id);

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function showToast(message, type = "success") {
    const toast = $("toast");

    if (!toast) {
        console.log(message);
        return;
    }

    toast.textContent = message;
    toast.className = `toast show ${type}`;

    setTimeout(() => {
        toast.classList.remove("show");
    }, 3000);
}

function setText(id, value) {
    const element = $(id);
    if (element) element.textContent = value ?? "";
}

function getResponseData(response) {
    if (response && typeof response === "object") {
        if (response.data !== undefined) return response.data;
        if (response.result !== undefined) return response.result;
    }

    return response;
}

function getArray(response) {
    const data = getResponseData(response);

    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.items)) return data.items;
    if (Array.isArray(data?.records)) return data.records;

    return [];
}

async function api(path, options = {}) {
    const config = {
        method: options.method || "GET",
        headers: {
            ...(options.body ? { "Content-Type": "application/json" } : {}),
            ...(options.headers || {})
        }
    };

    if (options.body !== undefined) {
        config.body = JSON.stringify(options.body);
    }

    const response = await fetch(`${API_BASE}${path}`, config);

    let result = {};

    try {
        result = await response.json();
    } catch {
        result = {};
    }

    if (!response.ok) {
        const message =
            result.detail ||
            result.message ||
            `Request failed (${response.status})`;

        throw new Error(message);
    }

    return getResponseData(result);
}

function studentQuery(path) {
    if (!studentId) return path;

    return `${path}${path.includes("?") ? "&" : "?"}student_id=${studentId}`;
}

function rememberStudent(data) {
    const student = data?.student || data?.user || data;

    studentId = Number(
        student?.student_id ??
        student?.id ??
        data?.student_id ??
        data?.id
    ) || null;

    studentName =
        student?.name ||
        student?.student_name ||
        studentName;

    studentEmail =
        student?.email ||
        studentEmail ||
        "";

    if (studentId) {
        localStorage.setItem("studysprint_student_id", studentId);
    }

    localStorage.setItem("studysprint_student_name", studentName);
    localStorage.setItem("studysprint_student_email", studentEmail);
}

function updateStudentUI() {
    const firstName = studentName.split(" ")[0] || "Student";
    const initials = studentName
        .split(" ")
        .filter(Boolean)
        .map(word => word[0])
        .join("")
        .slice(0, 2)
        .toUpperCase() || "S";

    setText("sidebarStudentName", studentName);
    setText("welcomeName", firstName);
    setText("profileAvatar", initials);
    setText("topAvatar", initials);

    const date = new Date();

    setText(
        "todayDate",
        date.toLocaleDateString("en-IN", {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric"
        })
    );
}

function showApp() {
    if ($("loginScreen")) $("loginScreen").classList.add("hidden");
    if ($("appShell")) $("appShell").classList.remove("hidden");

    updateStudentUI();
}

function showLogin() {
    if ($("loginScreen")) $("loginScreen").classList.remove("hidden");
    if ($("appShell")) $("appShell").classList.add("hidden");
}

async function loadList(path, key) {
    try {
        const response = await api(studentQuery(path));
        appData[key] = getArray(response);
    } catch (error) {
        console.warn(`Could not load ${key}:`, error.message);
        appData[key] = [];
    }
}

async function loadAll() {
    if (!studentId) return;

    await Promise.all([
        loadList("/api/tasks", "tasks"),
        loadList("/api/exams", "exams"),
        loadList("/api/study-kits", "studyKits"),
        loadList("/api/revision-cards", "revision"),
        loadList("/api/syllabus", "syllabus"),
        loadList("/api/notes", "notes"),
        loadList("/api/doubts", "doubts"),
        loadList("/api/attendance", "attendance"),
        loadList("/api/expenses", "expenses"),
        loadList("/api/internships", "internships"),
        loadList("/api/performance", "performance"),
        loadList("/api/competitive-progress", "gate")
    ]);

    try {
        appData.habits = await api(studentQuery("/api/habits/today"));
    } catch {
        appData.habits = null;
    }

    try {
        appData.stats = await api(studentQuery("/api/stats"));
    } catch {
        appData.stats = {};
    }

    try {
        appData.readiness = getArray(
            await api(studentQuery("/api/readiness"))
        );
    } catch {
        appData.readiness = [];
    }

    renderAll();
}

function renderAll() {
    renderDashboard();
    renderTasks();
    renderExams();
    renderStudyKits();
    renderRevision();
    renderSyllabus();
    renderNotes();
    renderDoubts();
    renderAttendance();
    renderHabits();
    renderExpenses();
    renderPerformance();
    renderGate();
    renderInternships();
}

function renderItemList(containerId, items, template, emptyMessage) {
    const container = $(containerId);
    if (!container) return;

    if (!items.length) {
        container.innerHTML = `
            <div class="empty-state">${escapeHtml(emptyMessage)}</div>
        `;
        return;
    }

    container.innerHTML = items.map(template).join("");
}

function renderDashboard() {
    const tasks = appData.tasks;
    const completed = tasks.filter(task => task.completed).length;

    const completionRate = tasks.length
        ? Math.round((completed / tasks.length) * 100)
        : 0;

    setText("totalTasks", tasks.length);
    setText("completedTasks", completed);
    setText("completionRate", `${completionRate}%`);

    const focusMinutes =
        Number(appData.stats?.focus_minutes) ||
        Number(appData.stats?.total_focus_minutes) ||
        0;

    setText(
        "focusHours",
        `${(focusMinutes / 60).toFixed(1)}h`
    );

    const todayTasks = tasks.filter(task => {
        if (task.completed) return false;
        if (!task.due_date) return true;

        return String(task.due_date).slice(0, 10) <=
            new Date().toISOString().slice(0, 10);
    });

    renderItemList(
        "dashboardTasks",
        todayTasks.slice(0, 5),
        task => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(task.title)}</strong>
                    <small>${escapeHtml(task.category || "General")}</small>
                </div>
                <span class="status-badge">Pending</span>
            </div>
        `,
        "No pending tasks. Great work!"
    );

    renderItemList(
        "dashboardExams",
        appData.exams.slice(0, 5),
        exam => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(exam.subject)}</strong>
                    <small>${escapeHtml(exam.exam_name || "Exam")}</small>
                </div>
                <span>${escapeHtml(exam.exam_date || "")}</span>
            </div>
        `,
        "No upcoming exams added."
    );

    renderItemList(
        "readinessList",
        appData.readiness,
        item => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(item.subject || "Subject")} — ${escapeHtml(item.exam_name || "")}</strong>
                    <small>Status: ${escapeHtml(item.status || "Pending")} · Days left: ${escapeHtml(item.days_left ?? "-")}</small>
                    <div class="progress-track">
                        <div class="progress-fill" style="width: ${Number(item.readiness_score || 0)}%"></div>
                    </div>
                </div>
                <strong>${escapeHtml(item.readiness_score ?? 0)}%</strong>
            </div>
        `,
        "Add exams and syllabus details to view readiness."
    );
}

function renderTasks() {
    const filter = $("taskFilter")?.value || "all";

    let tasks = [...appData.tasks];

    if (filter === "pending") {
        tasks = tasks.filter(task => !task.completed);
    } else if (filter === "completed") {
        tasks = tasks.filter(task => task.completed);
    }

    renderItemList(
        "taskList",
        tasks,
        task => `
            <div class="data-item ${task.completed ? "completed-task" : ""}">
                <div class="data-item-main">
                    <strong>${escapeHtml(task.title)}</strong>
                    <small>
                        ${escapeHtml(task.category || "General")}
                        · ${escapeHtml(task.priority || "Medium")}
                        · ${escapeHtml(task.due_date || "No due date")}
                    </small>
                    ${task.description
                        ? `<small>${escapeHtml(task.description)}</small>`
                        : ""}
                </div>
                <div class="data-item-actions">
                    <span class="status-badge">
                        ${task.completed ? "Completed" : "Pending"}
                    </span>
                    <button class="small-btn" onclick="toggleTask(${task.id})">
                        ${task.completed ? "Undo" : "Complete"}
                    </button>
                    <button class="small-btn delete" onclick="deleteTask(${task.id})">
                        Delete
                    </button>
                </div>
            </div>
        `,
        "No tasks found."
    );
}

async function addTask(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        title: $("taskTitle").value.trim(),
        category: $("taskCategory").value.trim() || "General",
        priority: $("taskPriority").value,
        due_date: $("taskDueDate").value || null,
        description: $("taskDescription").value.trim(),
        recurring: $("taskRecurring").checked ? "Daily" : null
    };

    if (!body.title) return showToast("Enter a task title.", "error");

    try {
        await api("/api/tasks", {
            method: "POST",
            body
        });

        $("taskForm").reset();
        showToast("Task added successfully.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function toggleTask(id) {
    try {
        await api(studentQuery(`/api/tasks/${id}/toggle`), {
            method: "PATCH"
        });

        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function deleteTask(id) {
    if (!confirm("Delete this task?")) return;

    try {
        await api(studentQuery(`/api/tasks/${id}`), {
            method: "DELETE"
        });

        showToast("Task deleted.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function clearCompletedTasks() {
    if (!confirm("Clear all completed tasks?")) return;

    try {
        await api(studentQuery("/api/tasks/clear-completed"), {
            method: "POST"
        });

        showToast("Completed tasks cleared.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderExams() {
    renderItemList(
        "examList",
        appData.exams,
        exam => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(exam.subject)}</strong>
                    <small>${escapeHtml(exam.exam_name || "Exam")} · ${escapeHtml(exam.preparation_level || "Not Started")}</small>
                    <small>Coverage: ${escapeHtml(exam.syllabus_percentage ?? 0)}%</small>
                </div>
                <div class="data-item-actions">
                    <span>${escapeHtml(exam.exam_date || "Date not set")}</span>
                    <button class="small-btn delete" onclick="deleteExam(${exam.id})">
                        Delete
                    </button>
                </div>
            </div>
        `,
        "No exams added yet."
    );
}

async function addExam(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        subject: $("examSubject").value.trim(),
        exam_name: $("examName").value.trim(),
        exam_date: $("examDate").value,
        syllabus_percentage: Number($("examCoverage").value || 0),
        preparation_level: $("examPreparation").value
    };

    try {
        await api("/api/exams", { method: "POST", body });
        $("examForm").reset();
        showToast("Exam added.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function deleteExam(id) {
    if (!confirm("Delete this exam?")) return;

    try {
        await api(studentQuery(`/api/exams/${id}`), {
            method: "DELETE"
        });
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function generateStudyPlan(event) {
    event.preventDefault();

    const output = $("studyPlanResult");
    if (!output) return;

    output.textContent = "Generating your study plan...";

    const goalsRaw = $("studyGoals").value.trim();
    const goals = goalsRaw ? goalsRaw.split(",").map(g => g.trim()).filter(Boolean) : [];

    try {
        const result = await api("/api/ai/study-plan", {
            method: "POST",
            body: {
                student_id: studentId,
                available_hours: Number($("availableHours").value || 3),
                goals
            }
        });

        const plan =
            result?.plan ||
            result?.study_plan ||
            result?.response ||
            result?.message ||
            result;

        output.textContent =
            typeof plan === "string" ? plan : JSON.stringify(plan, null, 2);
    } catch (error) {
        output.textContent = error.message;
    }
}

function updateTimerDisplay() {
    const minutes = Math.floor(timerRemaining / 60);
    const seconds = timerRemaining % 60;

    setText(
        "timerDisplay",
        `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`
    );
}

function selectTimer(minutes) {
    if (timerRunning) {
        showToast("Pause the current timer first.", "error");
        return;
    }

    timerSeconds = minutes * 60;
    timerRemaining = timerSeconds;
    updateTimerDisplay();
}

function startTimer() {
    if (timerRunning) return;

    timerSubject = $("focusSubject")?.value.trim() || "General Study";
    timerRunning = true;

    timerInterval = setInterval(() => {
        timerRemaining--;
        updateTimerDisplay();

        if (timerRemaining <= 0) {
            clearInterval(timerInterval);
            timerInterval = null;
            timerRunning = false;

            showToast("Focus session completed!");
            saveFocusSession();
        }
    }, 1000);
}

function pauseTimer() {
    if (timerInterval) clearInterval(timerInterval);

    timerInterval = null;
    timerRunning = false;
}

function resetTimer() {
    pauseTimer();
    timerRemaining = timerSeconds;
    updateTimerDisplay();
}

async function saveFocusSession() {
    const duration = Math.round(timerSeconds / 60);
    const distractions = Number($("distractionCount")?.value || 0);

    try {
        await api("/api/focus-sessions", {
            method: "POST",
            body: {
                student_id: studentId,
                duration_minutes: duration,
                completed: true,
                subject: timerSubject,
                distraction_count: distractions,
                focus_score: Math.max(0, 100 - distractions * 5)
            }
        });

        if ($("distractionCount")) $("distractionCount").value = 0;

        await loadAll();
    } catch (error) {
        showToast(`Could not save focus session: ${error.message}`, "error");
    }
}

async function playSound(type) {
    stopSound();

    try {
        if (type === "stop") return;

        audioContext = new (window.AudioContext || window.webkitAudioContext)();

        const bufferSize = audioContext.sampleRate * 2;
        const buffer = audioContext.createBuffer(
            1,
            bufferSize,
            audioContext.sampleRate
        );

        const channel = buffer.getChannelData(0);

        for (let i = 0; i < bufferSize; i++) {
            const white = Math.random() * 2 - 1;

            if (type === "white") {
                channel[i] = white * 0.12;
            } else {
                channel[i] = (Math.random() * 2 - 1) * 0.06;
            }
        }

        soundSource = audioContext.createBufferSource();
        soundNode = audioContext.createGain();

        soundSource.buffer = buffer;
        soundSource.loop = true;
        soundNode.gain.value = 0.35;

        soundSource.connect(soundNode);
        soundNode.connect(audioContext.destination);
        soundSource.start();

        showToast(`${type} noise started.`);
    } catch {
        showToast("Audio is not available in this browser.", "error");
    }
}

function stopSound() {
    try {
        if (soundSource) soundSource.stop();
        if (audioContext) audioContext.close();
    } catch {
        // Audio may already be stopped.
    }

    soundSource = null;
    soundNode = null;
    audioContext = null;
}

function renderStudyKits() {
    renderItemList(
        "studyKitList",
        appData.studyKits,
        kit => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(kit.topic)}</strong>
                    <small>${escapeHtml(kit.summary || "No summary added.")}</small>
                </div>
                <span class="status-badge">Study Kit</span>
            </div>
        `,
        "No study kits created."
    );
}

async function addStudyKit(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        topic: $("kitTopic").value.trim(),
        summary: $("kitSummary").value.trim(),
        formulas: $("kitFormulas").value
            .split("\n")
            .map(item => item.trim())
            .filter(Boolean),
        flashcards: $("kitFlashcards").value
            .split("\n")
            .map(line => {
                const [question, answer] = line.split("|");
                return {
                    question: (question || "").trim(),
                    answer: (answer || "").trim()
                };
            })
            .filter(item => item.question && item.answer),
        quiz: $("kitQuiz").value
            .split("\n")
            .map(item => item.trim())
            .filter(Boolean)
    };

    try {
        await api("/api/study-kits", {
            method: "POST",
            body
        });

        $("studyKitForm").reset();
        showToast("Study kit saved.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderRevision() {
    renderItemList(
        "revisionList",
        appData.revision,
        card => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(card.subject)}</strong>
                    <small>${escapeHtml(card.question)}</small>
                    <details>
                        <summary>Show answer</summary>
                        <small>${escapeHtml(card.answer)}</small>
                    </details>
                </div>
                <button class="small-btn" onclick="reviewCard(${card.id})">
                    Review
                </button>
            </div>
        `,
        "No revision cards created."
    );
}

async function addRevisionCard(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        subject: $("revisionSubject").value.trim(),
        question: $("revisionQuestion").value.trim(),
        answer: $("revisionAnswer").value.trim()
    };

    try {
        await api("/api/revision-cards", {
            method: "POST",
            body
        });

        $("revisionForm").reset();
        showToast("Revision card added.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function reviewCard(id) {
    try {
        await api(`${studentQuery(`/api/revision-cards/${id}/review`)}&quality=4`, {
            method: "POST"
        });

        showToast("Revision progress updated.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderSyllabus() {
    renderItemList(
        "syllabusList",
        appData.syllabus,
        unit => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(unit.subject)} — ${escapeHtml(unit.unit_code || "Unit")}</strong>
                    <small>${escapeHtml(unit.title)}</small>
                    <small>PYQ frequency: ${escapeHtml(unit.pyq_frequency ?? 0)}</small>
                </div>
                <div class="data-item-actions">
                    <strong>${escapeHtml(unit.coverage_percentage ?? 0)}%</strong>
                    <button class="small-btn delete" onclick="deleteSyllabus(${unit.id})">
                        Delete
                    </button>
                </div>
            </div>
        `,
        "No syllabus units added."
    );
}

async function addSyllabus(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        subject: $("syllabusSubject").value.trim(),
        unit_code: $("syllabusCode").value.trim() || "U1",
        title: $("syllabusTitle").value.trim(),
        coverage_percentage: Number($("syllabusCoverage").value || 0),
        pyq_frequency: Number($("syllabusPYQ").value || 1)
    };

    try {
        await api("/api/syllabus", {
            method: "POST",
            body
        });

        $("syllabusForm").reset();
        showToast("Syllabus unit added.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function deleteSyllabus(id) {
    if (!confirm("Delete this syllabus unit?")) return;

    try {
        await api(studentQuery(`/api/syllabus/${id}`), {
            method: "DELETE"
        });

        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderNotes() {
    renderItemList(
        "notesList",
        appData.notes,
        note => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${note.pinned ? "📌 " : ""}${escapeHtml(note.title)}</strong>
                    <small>${escapeHtml(note.subject || "General")}</small>
                    <small>${escapeHtml(note.content)}</small>
                </div>
                <button class="small-btn delete" onclick="deleteNote(${note.id})">
                    Delete
                </button>
            </div>
        `,
        "No notes saved."
    );
}

async function addNote(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        title: $("noteTitle").value.trim(),
        subject: $("noteSubject").value.trim() || "General",
        content: $("noteContent").value.trim(),
        pinned: $("notePinned").checked
    };

    try {
        await api("/api/notes", {
            method: "POST",
            body
        });

        $("noteForm").reset();
        showToast("Note saved.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function deleteNote(id) {
    if (!confirm("Delete this note?")) return;

    try {
        await api(studentQuery(`/api/notes/${id}`), {
            method: "DELETE"
        });

        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderDoubts() {
    renderItemList(
        "doubtList",
        appData.doubts,
        doubt => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(doubt.subject)}</strong>
                    <small>${escapeHtml(doubt.question)}</small>
                    ${doubt.answer
                        ? `<details><summary>View answer</summary><small>${escapeHtml(doubt.answer)}</small></details>`
                        : ""}
                </div>
                <span class="status-badge">
                    ${escapeHtml(doubt.status || "Open")}
                </span>
            </div>
        `,
        "No doubts submitted."
    );
}

async function addDoubt(event) {
    event.preventDefault();

    const subject = $("doubtSubject").value.trim() || "General";
    const question = $("doubtQuestion").value.trim();
    const answerBox = $("doubtAnswer");

    if (!question) return showToast("Enter your question.", "error");

    if (answerBox) answerBox.textContent = "Solving your doubt...";

    try {
        const aiResult = await api("/api/ai/doubt-solver", {
            method: "POST",
            body: {
                student_id: studentId,
                subject,
                question
            }
        });

        const solvedText = aiResult?.answer || "Answer generated.";
        if (answerBox) answerBox.textContent = solvedText;

        const savedDoubt = await api("/api/doubts", {
            method: "POST",
            body: {
                student_id: studentId,
                subject,
                question
            }
        });

        if (savedDoubt?.id) {
            await api(
                `${studentQuery(`/api/doubts/${savedDoubt.id}/reply`)}&answer=${encodeURIComponent(solvedText)}`,
                { method: "PATCH" }
            );
        }

        $("doubtForm").reset();
        showToast("Doubt solved and saved.");
        await loadAll();
    } catch (error) {
        if (answerBox) answerBox.textContent = error.message;
        showToast(error.message, "error");
    }
}

function renderAttendance() {
    renderItemList(
        "attendanceList",
        appData.attendance,
        item => {
            const total = Number(item.total_classes || 0);
            const attended = Number(item.attended_classes || 0);
            const percentage = total ? (attended / total) * 100 : 0;

            return `
                <div class="data-item">
                    <div class="data-item-main">
                        <strong>${escapeHtml(item.subject)}</strong>
                        <small>${attended} attended / ${total} classes</small>
                    </div>
                    <strong>${percentage.toFixed(1)}%</strong>
                </div>
            `;
        },
        "No attendance records."
    );

    updateAttendancePrediction();
}

function updateAttendancePrediction() {
    const output = $("attendancePrediction");
    if (!output) return;

    if (!appData.attendance.length) {
        output.textContent = "Add attendance records to calculate your prediction.";
        return;
    }

    const lines = appData.attendance.map(item => {
        const total = Number(item.total_classes || 0);
        const attended = Number(item.attended_classes || 0);
        const percentage = total ? attended / total : 0;

        if (percentage >= 0.75) {
            const canSkip = Math.floor((attended - 0.75 * total) / 0.75);
            return `${item.subject}: ${canSkip} class(es) can be missed while maintaining 75% (approx.).`;
        }

        const needed = Math.ceil((0.75 * total - attended) / 0.25);
        return `${item.subject}: Attend the next ${needed} consecutive class(es) to reach 75%.`;
    });

    output.textContent = lines.join("\n");
}

async function addAttendance(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        subject: $("attendanceSubject").value.trim(),
        total_classes: Number($("attendanceTotal").value),
        attended_classes: Number($("attendanceAttended").value)
    };

    if (body.attended_classes > body.total_classes) {
        return showToast("Attended classes cannot exceed total classes.", "error");
    }

    try {
        await api("/api/attendance", {
            method: "POST",
            body
        });

        $("attendanceForm").reset();
        showToast("Attendance saved.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderHabits() {
    const habit = appData.habits;
    if (!habit) return;

    if ($("habitWater")) $("habitWater").value = habit.water_glasses ?? "";
    if ($("habitSleep")) $("habitSleep").value = habit.sleep_hours ?? "";
    if ($("habitMood")) $("habitMood").value = habit.mood ?? "Good";
    if ($("habitRevision")) $("habitRevision").checked = Boolean(habit.revision_done);
    if ($("habitExercise")) $("habitExercise").checked = Boolean(habit.exercise_done);
}

async function saveHabit(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        water_glasses: Number($("habitWater").value || 0),
        sleep_hours: Number($("habitSleep").value || 0),
        mood: $("habitMood").value || "Good",
        revision_done: $("habitRevision").checked,
        exercise_done: $("habitExercise").checked
    };

    try {
        await api("/api/habits/today", {
            method: "POST",
            body
        });

        showToast("Today's habits saved.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderExpenses() {
    const total = appData.expenses.reduce(
        (sum, expense) => sum + Number(expense.amount || 0),
        0
    );

    setText("totalExpense", `₹${total.toFixed(2)}`);

    renderItemList(
        "expenseList",
        appData.expenses,
        expense => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(expense.title)}</strong>
                    <small>${escapeHtml(expense.category || "Other")} · ${escapeHtml(expense.expense_date || "")}</small>
                </div>
                <div class="data-item-actions">
                    <strong>₹${Number(expense.amount || 0).toFixed(2)}</strong>
                    <button class="small-btn delete" onclick="deleteExpense(${expense.id})">
                        Delete
                    </button>
                </div>
            </div>
        `,
        "No expenses recorded."
    );
}

async function addExpense(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        title: $("expenseTitle").value.trim(),
        category: $("expenseCategory").value.trim() || "General",
        amount: Number($("expenseAmount").value),
        expense_date: $("expenseDate").value
    };

    try {
        await api("/api/expenses", {
            method: "POST",
            body
        });

        $("expenseForm").reset();
        showToast("Expense recorded.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

async function deleteExpense(id) {
    if (!confirm("Delete this expense?")) return;

    try {
        await api(studentQuery(`/api/expenses/${id}`), {
            method: "DELETE"
        });

        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderPerformance() {
    renderItemList(
        "performanceList",
        appData.performance,
        item => {
            const percentage = Number(item.total_marks)
                ? (Number(item.marks_obtained) / Number(item.total_marks)) * 100
                : 0;

            return `
                <div class="data-item">
                    <div class="data-item-main">
                        <strong>${escapeHtml(item.subject)}</strong>
                        <small>${escapeHtml(item.assessment_name)}</small>
                    </div>
                    <strong>${Number(item.marks_obtained)}/${Number(item.total_marks)} (${percentage.toFixed(1)}%)</strong>
                </div>
            `;
        },
        "No performance records."
    );
}

async function addPerformance(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        subject: $("performanceSubject").value.trim(),
        assessment_name: $("performanceAssessment").value.trim(),
        marks_obtained: Number($("performanceMarks").value),
        total_marks: Number($("performanceTotal").value),
        assessment_date: $("performanceDate").value || new Date().toISOString().slice(0, 10)
    };

    if (body.marks_obtained > body.total_marks) {
        return showToast("Marks obtained cannot exceed total marks.", "error");
    }

    try {
        await api("/api/performance", {
            method: "POST",
            body
        });

        $("performanceForm").reset();
        showToast("Performance saved.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderGate() {
    renderItemList(
        "gateList",
        appData.gate,
        item => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(item.exam_name || "GATE")}</strong>
                    <small>${escapeHtml(item.subject)} · ${escapeHtml(item.topic)}</small>
                </div>
                <div class="data-item-actions">
                    <span class="status-badge">${item.completed ? "Completed" : "In Progress"}</span>
                    <small>Mock: ${escapeHtml(item.mock_score ?? "-")}</small>
                </div>
            </div>
        `,
        "No competitive exam progress added."
    );
}

async function addGateProgress(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        exam_name: $("gateExamName").value.trim() || "GATE",
        subject: $("gateSubject").value.trim(),
        topic: $("gateTopic").value.trim(),
        mock_score: $("gateMockScore").value
            ? Number($("gateMockScore").value)
            : null,
        completed: $("gateCompleted").checked
    };

    try {
        await api("/api/competitive-progress", {
            method: "POST",
            body
        });

        $("gateForm").reset();
        showToast("Competitive exam progress saved.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function renderInternships() {
    renderItemList(
        "internshipList",
        appData.internships,
        item => `
            <div class="data-item">
                <div class="data-item-main">
                    <strong>${escapeHtml(item.company)}</strong>
                    <small>${escapeHtml(item.role)} · ${escapeHtml(item.applied_date || "")}</small>
                    ${item.application_link
                        ? `<a href="${escapeHtml(item.application_link)}" target="_blank" rel="noopener noreferrer">Application link</a>`
                        : ""}
                </div>
                <span class="status-badge">${escapeHtml(item.status || "Interested")}</span>
            </div>
        `,
        "No internship applications tracked."
    );
}

async function addInternship(event) {
    event.preventDefault();

    const body = {
        student_id: studentId,
        company: $("internshipCompany").value.trim(),
        role: $("internshipRole").value.trim(),
        application_link: $("internshipLink").value.trim() || null,
        status: $("internshipStatus").value,
        applied_date: $("internshipDate").value || null,
        notes: $("internshipNotes").value.trim() || null
    };

    try {
        await api("/api/internships", {
            method: "POST",
            body
        });

        $("internshipForm").reset();
        showToast("Internship added.");
        await loadAll();
    } catch (error) {
        showToast(error.message, "error");
    }
}

function addGradeRow() {
    const container = $("gradeSubjects");
    if (!container) return;

    const row = document.createElement("div");
    row.className = "grade-row";

    row.innerHTML = `
        <input type="text" placeholder="Subject" class="grade-subject">
        <input type="number" placeholder="Credits" class="grade-credit" min="1" value="3">
        <input type="number" placeholder="Grade point" class="grade-point" min="0" max="10" step="0.01">
    `;

    container.appendChild(row);
}

function calculateGPA() {
    const rows = document.querySelectorAll(".grade-row");

    let totalPoints = 0;
    let totalCredits = 0;

    rows.forEach(row => {
        const credits = Number(row.querySelector(".grade-credit")?.value || 0);
        const point = Number(row.querySelector(".grade-point")?.value || 0);

        if (credits > 0) {
            totalCredits += credits;
            totalPoints += credits * point;
        }
    });

    if (!totalCredits) {
        return showToast("Enter subject credits first.", "error");
    }

    const gpa = totalPoints / totalCredits;
    setText("gpaResult", `Your GPA: ${gpa.toFixed(2)}`);
}

function calculateCGPA(event) {
    event.preventDefault();

    const previousCGPA = Number($("previousCGPA").value);
    const previousCredits = Number($("previousCredits").value);
    const currentGPA = Number($("currentGPA").value);
    const currentCredits = Number($("currentCredits").value);

    const totalCredits = previousCredits + currentCredits;

    if (
        previousCGPA < 0 ||
        currentGPA < 0 ||
        previousCredits < 0 ||
        currentCredits <= 0 ||
        totalCredits <= 0
    ) {
        return showToast("Enter valid CGPA and credit values.", "error");
    }

    const cgpa = (
        previousCGPA * previousCredits +
        currentGPA * currentCredits
    ) / totalCredits;

    setText("cgpaResult", `Updated CGPA: ${cgpa.toFixed(2)}`);
}

function switchSection(sectionName) {
    document.querySelectorAll(".page-section").forEach(section => {
        section.classList.remove("active-section");
    });

    document.querySelectorAll("[data-section]").forEach(button => {
        button.classList.remove("active");
    });

    const section = $(sectionName);
    if (section) section.classList.add("active-section");

    const navButton = document.querySelector(`[data-section="${sectionName}"]`);
    if (navButton) {
        navButton.classList.add("active");
        setText("pageTitle", navButton.textContent.trim());
    }

    if ($("sidebar")) $("sidebar").classList.remove("mobile-open");
}

function setupNavigation() {
    document.querySelectorAll("[data-section]").forEach(button => {
        button.addEventListener("click", () => {
            switchSection(button.dataset.section);
        });
    });

    document.querySelectorAll("[data-go]").forEach(button => {
        button.addEventListener("click", () => {
            switchSection(button.dataset.go);
        });
    });

    if ($("menuToggle")) {
        $("menuToggle").addEventListener("click", () => {
            $("sidebar")?.classList.toggle("mobile-open");
        });
    }
}

function setupTheme() {
    const savedTheme = localStorage.getItem("studysprint_theme") || "dark";

    document.body.classList.toggle("light-theme", savedTheme === "light");

    $("themeToggle")?.addEventListener("click", () => {
        document.body.classList.toggle("light-theme");

        const theme = document.body.classList.contains("light-theme")
            ? "light"
            : "dark";

        localStorage.setItem("studysprint_theme", theme);
    });
}

function setupForms() {
    const forms = {
        loginForm: login,
        taskForm: addTask,
        examForm: addExam,
        studyPlanForm: generateStudyPlan,
        studyKitForm: addStudyKit,
        revisionForm: addRevisionCard,
        syllabusForm: addSyllabus,
        noteForm: addNote,
        doubtForm: addDoubt,
        attendanceForm: addAttendance,
        habitForm: saveHabit,
        expenseForm: addExpense,
        performanceForm: addPerformance,
        gateForm: addGateProgress,
        internshipForm: addInternship
    };

    Object.entries(forms).forEach(([id, handler]) => {
        $(id)?.addEventListener("submit", handler);
    });

    $("taskFilter")?.addEventListener("change", renderTasks);
    $("clearCompletedTasks")?.addEventListener("click", clearCompletedTasks);
    $("refreshAttendancePrediction")?.addEventListener("click", updateAttendancePrediction);
    $("addGradeSubject")?.addEventListener("click", addGradeRow);
    $("calculateGPA")?.addEventListener("click", calculateGPA);
    $("cgpaForm")?.addEventListener("submit", calculateCGPA);
}

async function login(event) {
    event.preventDefault();

    const name = $("studentName").value.trim();

    if (!name) {
        return showToast("Enter your name.", "error");
    }

    try {
        const result = await api("/api/login", {
            method: "POST",
            body: { name }
        });

        rememberStudent({
            ...result,
            name: result?.name || result?.student_name || name
        });

        if (!studentId) {
            throw new Error("Login response did not include a student ID.");
        }

        showApp();
        showToast(`Welcome, ${studentName}!`);
        await loadAll();
    } catch (error) {
        showToast(`Login failed: ${error.message}`, "error");
    }
}

function logout() {
    pauseTimer();
    stopSound();

    localStorage.removeItem("studysprint_student_id");
    localStorage.removeItem("studysprint_student_name");
    localStorage.removeItem("studysprint_student_email");

    studentId = null;
    studentName = "";
    studentEmail = "";

    showLogin();
}

function setupLogout() {
    $("logoutBtn")?.addEventListener("click", logout);
}

async function initialise() {
    setupNavigation();
    setupTheme();
    setupForms();
    setupLogout();

    document.querySelectorAll("[data-timer]").forEach(button => {
        button.addEventListener("click", () => {
            selectTimer(Number(button.dataset.timer));
        });
    });

    $("startTimer")?.addEventListener("click", startTimer);
    $("pauseTimer")?.addEventListener("click", pauseTimer);
    $("resetTimer")?.addEventListener("click", resetTimer);

    document.querySelectorAll("[data-sound]").forEach(button => {
        button.addEventListener("click", () => {
            playSound(button.dataset.sound);
        });
    });

    updateTimerDisplay();

    if (studentId) {
        showApp();
        await loadAll();
    } else {
        showLogin();
    }
}

document.addEventListener("DOMContentLoaded", initialise);