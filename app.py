"""Smart Roadmap for Student Placements - Flask application (complete version).

Uses SQLite directly. Existing users and profiles in app.db are preserved.
"""
import os
import sqlite3
import uuid
from functools import wraps
from pathlib import Path

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, g, jsonify, flash, send_file
)

from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
DATABASE = str(BASE_DIR / "app.db")
# Resume storage
RESUME_FOLDER = BASE_DIR / "uploads" / "resumes"
RESUME_FOLDER.mkdir(parents=True, exist_ok=True)

MAX_RESUME_SIZE = 5 * 1024 * 1024  # 5 MB

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "replace-this-development-key-before-deployment")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

PROFILE_COLUMNS = ["age", "gender", "education", "branch", "current_year",
                   "graduation_year", "college", "interests", "career_goal",
                   "skills", "experience_level", "certifications", "projects"]

ROLE_REQUIREMENTS = {
    "Software Developer": {"Python": 80, "SQL": 70, "DSA": 75, "HTML / CSS": 60, "JavaScript": 60, "Git": 50},
    "Cloud Engineer": {"Python": 60, "SQL": 50, "Git": 70, "Cloud": 85, "Networking": 75},
    "AI / ML Engineer": {"Python": 85, "SQL": 60, "DSA": 60, "AI / ML": 85, "Statistics": 70},
    "Data Scientist": {"Python": 80, "SQL": 80, "DSA": 55, "Data Science": 85, "Statistics": 75},
    "Cyber Security Engineer": {"Python": 60, "SQL": 50, "Cyber Security": 85, "Networking": 80, "Linux": 70},
    "UI / UX Designer": {"UI / UX": 85, "HTML / CSS": 65, "JavaScript": 45, "Design Tools": 75},
}


QUESTION_BANK = [
    {
        "id": 1,
        "skill": "Java",
        "question": "What is Java?",
        "options": [
            "A database",
            "A programming language",
            "An operating system",
            "A web browser"
        ],
        "answer": 1
    },
    {
        "id": 2,
        "skill": "Java",
        "question": "Which keyword is used for inheritance in Java?",
        "options": [
            "implements",
            "inherits",
            "extends",
            "super"
        ],
        "answer": 2
    },
    {
        "id": 3,
        "skill": "Java",
        "question": "Which of the following is a boolean datatype?",
        "options": [
            "int",
            "boolean",
            "String",
            "float"
        ],
        "answer": 1
    },
    {
        "id": 4,
        "skill": "SQL",
        "question": "SQL is used for?",
        "options": [
            "Styling websites",
            "Managing databases",
            "Creating images",
            "Operating hardware"
        ],
        "answer": 1
    },
    {
        "id": 5,
        "skill": "SQL",
        "question": "Which SQL command retrieves data?",
        "options": [
            "INSERT",
            "UPDATE",
            "SELECT",
            "DELETE"
        ],
        "answer": 2
    },
    {
        "id": 6,
        "skill": "Java",
        "question": "What is method overriding?",
        "options": [
            "Creating multiple classes",
            "Redefining a parent method in a child class",
            "Deleting a method",
            "Calling a constructor"
        ],
        "answer": 1
    },
    {
        "id": 7,
        "skill": "DSA",
        "question": "Which data structure follows FIFO?",
        "options": [
            "Stack",
            "Tree",
            "Queue",
            "Graph"
        ],
        "answer": 2
    },
    {
        "id": 8,
        "skill": "Java",
        "question": "Which collection does not allow duplicate elements?",
        "options": [
            "List",
            "Set",
            "Array",
            "Queue"
        ],
        "answer": 1
    },
    {
        "id": 9,
        "skill": "Web",
        "question": "What does HTTP stand for?",
        "options": [
            "HyperText Transfer Protocol",
            "High Transfer Text Program",
            "Host Transfer Technology Protocol",
            "Hyper Tool Transfer Process"
        ],
        "answer": 0
    },
    {
        "id": 10,
        "skill": "Java",
        "question": "Which keyword prevents inheritance?",
        "options": [
            "static",
            "private",
            "final",
            "void"
        ],
        "answer": 2
    }
]


ROADMAP_LIBRARY = {
    "Python": [("Learn Python fundamentals", "Variables, conditions, loops, functions and collections."), ("Practice Python problems", "Solve beginner and intermediate coding exercises."), ("Build a Python mini project", "Create a CLI tool or small Flask application.")],
    "SQL": [("Learn SQL basics", "Practice SELECT, INSERT, UPDATE, DELETE and filtering."), ("Practice joins and aggregation", "Work with JOIN, GROUP BY, HAVING and subqueries."), ("Build a database project", "Design tables and write queries for a small application.")],
    "DSA": [("Study data structures", "Arrays, strings, linked lists, stacks and queues."), ("Practice algorithms", "Searching, sorting, recursion and complexity analysis."), ("Solve interview problems", "Complete a curated set of role-relevant problems.")],
    "HTML / CSS": [("Strengthen HTML and CSS", "Semantic HTML, responsive layouts and Flexbox/Grid."), ("Build responsive pages", "Create accessible pages for desktop and mobile."), ("Polish a portfolio project", "Improve layout, accessibility and browser compatibility.")],
    "JavaScript": [("Learn JavaScript fundamentals", "Variables, functions, arrays, objects and DOM."), ("Practice asynchronous JavaScript", "Use fetch, promises and async/await."), ("Connect frontend to APIs", "Build a page that reads and updates backend data.")],
    "Git": [("Learn Git workflow", "Practice init, add, commit, branch and merge."), ("Use GitHub collaboration", "Create a repository and write a clear README."), ("Publish a project", "Maintain clean commits and document setup steps.")],
    "Cloud": [("Learn cloud fundamentals", "Understand compute, storage, networking and IAM."), ("Practice deployment", "Deploy a small web application to a cloud platform."), ("Review cloud security", "Study access control, monitoring and cost basics.")],
    "Networking": [("Study networking basics", "IP addressing, DNS, HTTP, ports and routing."), ("Practice network troubleshooting", "Use command-line tools to inspect connectivity."), ("Learn secure networking", "Understand firewalls, TLS and network segmentation.")],
    "AI / ML": [("Learn AI and ML foundations", "Understand datasets, features, training and evaluation."), ("Practice with Python libraries", "Explore NumPy, pandas and scikit-learn."), ("Build a small ML project", "Train and evaluate a model on a suitable dataset.")],
    "Statistics": [("Review statistics fundamentals", "Mean, variance, probability and distributions."), ("Practice data interpretation", "Work with sampling, correlation and hypothesis testing."), ("Apply statistics to a dataset", "Explain findings with charts and clear reasoning.")],
    "Data Science": [("Learn data analysis", "Clean, explore and summarize datasets."), ("Practice visualization", "Communicate patterns using suitable charts."), ("Complete an end-to-end analysis", "Document a dataset question, method and findings.")],
    "Cyber Security": [("Learn security fundamentals", "CIA triad, common threats and safe practices."), ("Study web security", "Authentication, authorization, input validation and OWASP basics."), ("Practice in a legal lab", "Use intentionally vulnerable training environments only.")],
    "Linux": [("Learn Linux commands", "Files, permissions, processes and package management."), ("Practice shell scripting", "Automate simple and repeatable tasks."), ("Understand system security", "Review users, permissions, updates and logs.")],
    "UI / UX": [("Learn UX fundamentals", "User research, personas, journeys and accessibility."), ("Practice wireframing", "Create user flows and low-fidelity layouts."), ("Build a portfolio case study", "Explain the problem, iterations and design decisions.")],
    "Design Tools": [("Learn a design tool", "Practice components, grids, typography and color."), ("Create an interactive prototype", "Connect screens and test a user flow."), ("Document design decisions", "Prepare a case study with rationale and outcomes.")],
}

OPPORTUNITY_LIBRARY = [
    {"title": "Python Developer Project Track", "kind": "Project", "roles": ["Software Developer", "AI / ML Engineer", "Data Scientist"], "detail": "Build and document a small Python application."},
    {"title": "SQL Practice Track", "kind": "Learning", "roles": ["Software Developer", "Data Scientist", "AI / ML Engineer"], "detail": "Strengthen querying, joins and relational database skills."},
    {"title": "Cloud Fundamentals Learning Path", "kind": "Course", "roles": ["Cloud Engineer", "Software Developer"], "detail": "Study cloud concepts before attempting a deployment project."},
    {"title": "Cybersecurity Lab Practice", "kind": "Project", "roles": ["Cyber Security Engineer"], "detail": "Practice defensive security in authorized learning labs."},
    {"title": "UX Portfolio Case Study", "kind": "Project", "roles": ["UI / UX Designer"], "detail": "Create a case study explaining a user problem and design process."},
    {"title": "Data Analysis Portfolio Project", "kind": "Project", "roles": ["Data Scientist", "AI / ML Engineer"], "detail": "Analyze a public dataset and explain the results."},
]

# Search bar: keywords -> page endpoint. Checked in order, first match wins.
SEARCH_ROUTES = [
    (("profile", "personalized", "personalised", "my details", "my data", "personal data"), "profile_page"),
    (("roadmap", "learning path", "tasks", "my plan"), "roadmap_page"),
    (("skill gap", "gap analysis", "gap", "skills"), "skill_page"),
    (("assessment", "assignment", "quiz", "test"), "assig_page"),
    (("opportunity", "opportunities", "internship", "internships", "job", "jobs"), "opp_page"),
    (("recommend", "recommendation", "recommendations", "suggestion", "suggestions"), "recom_page"),
    (("progress", "practice", "programming"), "prog_page"),
    (("readiness", "placement readiness"), "read_page"),
    (("dashboard", "overview", "home"), "dashboard"),
    (("setting", "settings", "account"), "setting_page"),
    (("learning library", "library", "courses"), "learning_page"),
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")

    db.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    cols = [r[1] for r in db.execute("PRAGMA table_info(users)").fetchall()]

    if "username" not in cols and "email" in cols:
        db.execute("ALTER TABLE users RENAME COLUMN email TO username")
    elif "username" not in cols:
        db.execute("ALTER TABLE users ADD COLUMN username TEXT")

    cols = [r[1] for r in db.execute("PRAGMA table_info(users)").fetchall()]

    if "email" not in cols:
        db.execute("ALTER TABLE users ADD COLUMN email TEXT")

    db.execute("""CREATE TABLE IF NOT EXISTS profiles (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        age INTEGER, gender TEXT, education TEXT, branch TEXT, current_year TEXT,
        graduation_year INTEGER, college TEXT, interests TEXT, career_goal TEXT,
        skills TEXT, experience_level TEXT, certifications TEXT, projects TEXT,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    db.execute("""CREATE TABLE IF NOT EXISTS assessment_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    score INTEGER NOT NULL,
    total INTEGER NOT NULL,
    percentage INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)""")

    db.execute("""CREATE TABLE IF NOT EXISTS assessment_answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        attempt_id INTEGER NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
        question_id INTEGER NOT NULL, skill TEXT NOT NULL,
        selected_option INTEGER NOT NULL, is_correct INTEGER NOT NULL
    )""")

    db.execute("""CREATE TABLE IF NOT EXISTS skill_results (
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill TEXT NOT NULL, score INTEGER NOT NULL,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(user_id, skill)
    )""")

    db.execute("""CREATE TABLE IF NOT EXISTS roadmap_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        task_key TEXT NOT NULL, phase TEXT NOT NULL, skill TEXT NOT NULL,
        title TEXT NOT NULL, description TEXT NOT NULL,
        completed INTEGER NOT NULL DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, task_key)
    )""")

        # Resume storage table
    db.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    db.commit()
    db.close()

init_db()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Please sign in first."}), 401
            return redirect(url_for("login_page"))
        return view(*args, **kwargs)
    return wrapped


def form_value(key):
    return (request.form.get(key) or "").strip()


def clean_list(raw):
    result = []
    for part in (raw or "").split(","):
        item = part.strip()
        if item and item.casefold() not in [x.casefold() for x in result]:
            result.append(item)
    return ", ".join(result)


def split_list(raw):
    return [x.strip() for x in (raw or "").split(",") if x.strip()]


def get_profile(user_id):
    db = get_db()
    row = get_db().execute(
    "SELECT p.*, u.name, u.username, u.email "
    "FROM profiles p JOIN users u ON u.id=p.user_id "
    "WHERE p.user_id=?",
    (user_id,)
).fetchone()
    if row:
        return dict(row)
    user = db.execute("SELECT name, username FROM users WHERE id=?", (user_id,)).fetchone()
    return dict(user) if user else {}


def profile_completion(profile):
    if not profile:
        return 0
    filled = sum(1 for col in PROFILE_COLUMNS if profile.get(col) not in (None, ""))
    return round(filled * 100 / len(PROFILE_COLUMNS))


def get_skill_scores(user_id):
    rows = get_db().execute("SELECT skill, score FROM skill_results WHERE user_id=?", (user_id,)).fetchall()
    return {r["skill"]: r["score"] for r in rows}


def current_level(skill, scores, known):
    if skill in scores:
        return scores[skill]
    return 35 if skill.casefold() in known else 0


def generate_roadmap(user_id):
    profile = get_profile(user_id)
    if not profile or not profile.get("career_goal"):
        return
    requirements = ROLE_REQUIREMENTS.get(profile["career_goal"], ROLE_REQUIREMENTS["Software Developer"])
    scores = get_skill_scores(user_id)
    known = {x.strip().casefold() for x in (profile.get("skills") or "").split(",")}
    db = get_db()
    active = [s for s, req in requirements.items() if current_level(s, scores, known) < req]
    if active:
        marks = ",".join("?" for _ in active)
        db.execute(f"DELETE FROM roadmap_tasks WHERE user_id=? AND skill NOT IN ({marks})", (user_id, *active))
    else:
        db.execute("DELETE FROM roadmap_tasks WHERE user_id=?", (user_id,))
    for skill in active:
        steps = ROADMAP_LIBRARY.get(skill) or [
            (f"Learn {skill} fundamentals", f"Study the core concepts of {skill}."),
            (f"Practice {skill}", f"Complete exercises related to {skill}."),
            (f"Build a {skill} mini project", f"Apply your {skill} knowledge in a small project.")]
        for index, (title, description) in enumerate(steps, start=1):
            key = f"{skill.lower().replace(' ', '-').replace('/', '-')}-{index}"
            phase = ["Learn", "Practice", "Apply"][min(index, 3) - 1]
            db.execute("""INSERT INTO roadmap_tasks(user_id, task_key, phase, skill, title, description)
                VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(user_id, task_key) DO UPDATE SET
                phase=excluded.phase, skill=excluded.skill, title=excluded.title, description=excluded.description""",
                (user_id, key, phase, skill, title, description))
    db.commit()


def skill_gap_data(user_id):
    profile = get_profile(user_id)
    goal = profile.get("career_goal") if profile else None
    requirements = ROLE_REQUIREMENTS.get(goal, {})
    scores = get_skill_scores(user_id)
    known = {x.strip().casefold() for x in (profile.get("skills") or "").split(",")} if profile else set()
    result = []
    for skill, required in requirements.items():
        assessed = skill in scores
        current = current_level(skill, scores, known)
        result.append({"skill": skill, "current": current, "required": required,
                       "gap": max(0, required - current), "assessed": assessed})
    return result


def readiness_data(user_id):
    db = get_db()
    profile = get_profile(user_id)
    completion = profile_completion(profile)
    latest = db.execute("SELECT percentage FROM assessment_attempts WHERE user_id=? ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
    assessment = latest["percentage"] if latest else 0
    row = db.execute("SELECT COUNT(*) total, COALESCE(SUM(completed),0) done FROM roadmap_tasks WHERE user_id=?", (user_id,)).fetchone()
    roadmap = round(row["done"] * 100 / row["total"]) if row["total"] else 0
    readiness = round(completion * .2 + assessment * .5 + roadmap * .3)
    return {"profile_completion": completion, "assessment_score": assessment,
            "roadmap_progress": roadmap, "readiness": readiness,
            "assessment_completed": latest is not None,
            "task_total": row["total"], "task_done": row["done"]}


def matching_opportunities(profile):
    goal = (profile or {}).get("career_goal")
    return [o for o in OPPORTUNITY_LIBRARY if not goal or goal in o["roles"]]


def roadmap_tasks(user_id):
    return get_db().execute(
        "SELECT * FROM roadmap_tasks WHERE user_id=? ORDER BY CASE phase WHEN 'Learn' THEN 1 WHEN 'Practice' THEN 2 ELSE 3 END, skill, id",
        (user_id,)).fetchall()


@app.context_processor
def inject_student_context():
    """Makes the saved profile available on EVERY page, not just the dashboard."""
    if "user_id" not in session:
        return {"student_profile": None, "student_name": None, "roles": list(ROLE_REQUIREMENTS)}
    profile = get_profile(session["user_id"])
    name = (profile or {}).get("name") or session.get("name") or "Student"
    return {"student_profile": profile, "student_name": name, "roles": list(ROLE_REQUIREMENTS)}


# ------------------- Authentication -------------------
@app.route("/")
@app.route("/index.html")
def home():
    return render_template("index.html")


@app.route("/signIn.html", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login_page():
    error = None
    if request.method == "POST":
        username = (form_value("username") or form_value("email")).lower()
        password = request.form.get("password") or ""
        user = get_db().execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            if get_profile(user["id"]).get("career_goal"):
                return redirect(url_for("dashboard"))
            return redirect(url_for("profile_page"))
        error = "Wrong username or password."
    return render_template("signIn.html", error=error)


@app.route("/signup.html", methods=["GET", "POST"])
def signup_page():
    error = None
    if request.method == "POST":
        name, username = form_value("name"), form_value("username").lower()
        password, confirm = request.form.get("password", ""), request.form.get("confirmPassword", "")
        if not name or not username or not password:
            error = "All fields are required."
        elif len(password) < 8:
            error = "Use a password with at least 8 characters."
        elif password != confirm:
            error = "Passwords do not match."
        else:
            db = get_db()
            try:
                cur = db.execute("INSERT INTO users(name,username,password_hash) VALUES(?,?,?)",
                                 (name, username, generate_password_hash(password)))
                db.commit()
                session.clear()
                session["user_id"] = cur.lastrowid
                session["name"] = name
                return redirect(url_for("profile_page"))
            except sqlite3.IntegrityError:
                error = "That username is already taken."
    return render_template("signup.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))


# ------------------- Profile and search -------------------
@app.route("/profile.html", methods=["GET", "POST"])
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile_page():
    error = None
    if request.method == "POST":
        data = {
            "name": form_value("name")[:100], "age": form_value("age"),
            "gender": form_value("gender"), "education": form_value("education"),
            "branch": form_value("branch")[:100], "current_year": form_value("current_year"),
            "graduation_year": form_value("graduation_year"), "college": form_value("college")[:150],
            "interests": clean_list(form_value("interests")), "career_goal": form_value("career_goal"),
            "skills": clean_list(form_value("skills")), "experience_level": form_value("experience_level"),
            "certifications": form_value("certifications")[:1000], "projects": form_value("projects")[:1000],
        }
        if not data["name"] or not data["education"] or not data["career_goal"] or not data["experience_level"]:
            error = "Please complete your name, education, career goal and experience level."
        elif data["career_goal"] not in ROLE_REQUIREMENTS:
            error = "Please choose a valid career goal."
        elif data["age"] and (not data["age"].isdigit() or not 13 <= int(data["age"]) <= 100):
            error = "Age must be between 13 and 100."
        elif data["graduation_year"] and not (data["graduation_year"].isdigit() and 1950 <= int(data["graduation_year"]) <= 2100):
            error = "Graduation year must be a valid year."

        if error:
            profile = {**data, "user_id": session["user_id"]}
            return render_template("profile.html", profile=profile, error=error, roles=list(ROLE_REQUIREMENTS))

        vals = {**data,
                "age": int(data["age"]) if data["age"] else None,
                "graduation_year": int(data["graduation_year"]) if data["graduation_year"] else None}
        cols = ",".join(PROFILE_COLUMNS)
        marks = ",".join("?" for _ in PROFILE_COLUMNS)
        updates = ",".join(f"{c}=excluded.{c}" for c in PROFILE_COLUMNS)
        db = get_db()
        db.execute(f"INSERT INTO profiles(user_id,{cols}) VALUES(?,{marks}) ON CONFLICT(user_id) DO UPDATE SET {updates}, updated_at=CURRENT_TIMESTAMP",
                   (session["user_id"], *[vals[c] for c in PROFILE_COLUMNS]))
        db.execute("UPDATE users SET name=? WHERE id=?", (data["name"], session["user_id"]))
        db.commit()
        session["name"] = data["name"]
        generate_roadmap(session["user_id"])
        flash("Profile saved. Every page now uses these details.", "success")
        return redirect(url_for("dashboard"))

    profile = get_profile(session["user_id"])
    return render_template("profile.html", profile=profile, error=None, roles=list(ROLE_REQUIREMENTS))


@app.route("/search")
@login_required
def search():
    raw = (request.args.get("q") or "").strip()
    q = raw.casefold()
    if not q:
        return redirect(url_for("dashboard"))
    for keywords, endpoint in SEARCH_ROUTES:
        if any(k in q for k in keywords):
            return redirect(url_for(endpoint))
    flash(f"No page matched \u201c{raw}\u201d. Try: profile, roadmap, skill gap, assessment, "
          "opportunities, recommendations, progress, readiness, dashboard or settings.", "info")
    return redirect(url_for("dashboard"))


@app.route("/dash.html")
@app.route("/dashboard")
@login_required
def dashboard():
    profile = get_profile(session["user_id"])

    if not profile.get("career_goal"):
        flash("Please complete your profile first.", "info")
        return redirect(url_for("profile_page"))

    name = profile.get("name") or session.get("name") or "Student"
    initials = "".join(part[0] for part in name.split()[:2]).upper() or "S"

    # Get latest assignment score from database
    db = get_db()
    latest_attempt = db.execute(
        """
        SELECT percentage, score, total
        FROM assessment_attempts
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (session["user_id"],)
    ).fetchone()

    assignment_score = latest_attempt["percentage"] if latest_attempt else 0

    return render_template(
        "dash.html",
        name=name,
        initials=initials,
        profile=profile,
        completion=profile_completion(profile),
        skills=split_list(profile.get("skills")),
        interests=split_list(profile.get("interests")),
        readiness=readiness_data(session["user_id"]),
        gaps=skill_gap_data(session["user_id"]),
        tasks=roadmap_tasks(session["user_id"])[:5],
        opportunities=matching_opportunities(profile),
        assignment_score=assignment_score
    )
 


# ------------------- JSON API -------------------
@app.route("/api/profile", methods=["GET"])
@login_required
def api_profile():
    return jsonify(get_profile(session["user_id"]))


@app.route("/api/assessment/questions")
@login_required
def api_questions():
    safe = [{k: q[k] for k in ("id", "skill", "question", "options")} for q in QUESTION_BANK]
    return jsonify({"questions": safe, "total": len(safe)})


@app.route("/api/assessment/submit", methods=["POST"])
@login_required
def api_submit_assessment():
    payload = request.get_json(silent=True) or {}
    answers = payload.get("answers", {})
    if not isinstance(answers, dict) or not answers:
        return jsonify({"error": "Please answer at least one question before submitting."}), 400
    valid = {str(q["id"]): q for q in QUESTION_BANK}
    scored = []
    for qid, selected in answers.items():
        q = valid.get(str(qid))
        if q is None:
            continue
        try:
            selected = int(selected)
        except (TypeError, ValueError):
            continue
        if not 0 <= selected < len(q["options"]):
            continue
        scored.append((q, selected, selected == q["answer"]))
    if not scored:
        return jsonify({"error": "No valid answers were received."}), 400

    score, total = sum(1 for _, _, c in scored if c), len(scored)
    percentage = round(score * 100 / total)
    session["assignment_score"] = percentage
    db = get_db()
    cur = db.execute("INSERT INTO assessment_attempts(user_id,score,total,percentage) VALUES(?,?,?,?)",
                     (session["user_id"], score, total, percentage))
    attempt_id = cur.lastrowid
    skill_totals = {}
    for q, selected, correct in scored:
        db.execute("INSERT INTO assessment_answers(attempt_id,question_id,skill,selected_option,is_correct) VALUES(?,?,?,?,?)",
                   (attempt_id, q["id"], q["skill"], selected, int(correct)))
        bucket = skill_totals.setdefault(q["skill"], [0, 0])
        bucket[0] += int(correct)
        bucket[1] += 1
    for skill, (right, count) in skill_totals.items():
        db.execute("""INSERT INTO skill_results(user_id,skill,score) VALUES(?,?,?)
            ON CONFLICT(user_id,skill) DO UPDATE SET score=excluded.score, updated_at=CURRENT_TIMESTAMP""",
                   (session["user_id"], skill, round(right * 100 / count)))
    db.commit()
    generate_roadmap(session["user_id"])
    return jsonify({"message": "Assessment saved successfully.", "attempt_id": attempt_id,
                    "score": score, "total": total, "percentage": percentage,
                    "skills": {k: round(v[0] * 100 / v[1]) for k, v in skill_totals.items()}})


@app.route("/api/roadmap/tasks")
@login_required
def api_roadmap_tasks():
    generate_roadmap(session["user_id"])
    return jsonify({"tasks": [dict(r) for r in roadmap_tasks(session["user_id"])]})


@app.route("/api/roadmap/tasks/<int:task_id>", methods=["PATCH"])
@login_required
def api_toggle_task(task_id):
    payload = request.get_json(silent=True) or {}
    completed = 1 if payload.get("completed") else 0
    db = get_db()
    cur = db.execute("UPDATE roadmap_tasks SET completed=? WHERE id=? AND user_id=?",
                     (completed, task_id, session["user_id"]))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Task not found."}), 404
    return jsonify({"message": "Progress saved.", "readiness": readiness_data(session["user_id"])})


@app.route("/api/skill-gap")
@login_required
def api_skill_gap():
    profile = get_profile(session["user_id"])
    return jsonify({"career_goal": profile.get("career_goal"),
                    "gaps": skill_gap_data(session["user_id"]),
                    "scores": get_skill_scores(session["user_id"])})


@app.route("/api/readiness")
@login_required
def api_readiness():
    return jsonify(readiness_data(session["user_id"]))


# ------------------- Resume Management -------------------

@app.route("/upload_resume", methods=["POST"])
@login_required
def upload_resume():
    file = request.files.get("resume")

    if not file or not file.filename:
        flash("Please select a resume PDF.", "error")
        return redirect(url_for("profile_page"))

    original_filename = secure_filename(file.filename)

    if not original_filename.lower().endswith(".pdf"):
        flash("Only PDF resumes are allowed.", "error")
        return redirect(url_for("profile_page"))

    # Read file and check size
    file_data = file.read()

    if len(file_data) > MAX_RESUME_SIZE:
        flash("Resume must be smaller than 5 MB.", "error")
        return redirect(url_for("profile_page"))

    # Basic PDF signature validation
    if not file_data.startswith(b"%PDF-"):
        flash("The uploaded file is not a valid PDF.", "error")
        return redirect(url_for("profile_page"))

    user_id = session["user_id"]

    # Create a unique server-side filename
    stored_filename = f"{user_id}_{uuid.uuid4().hex}.pdf"
    file_path = RESUME_FOLDER / stored_filename

    # Save new file first
    try:
        with open(file_path, "wb") as f:
            f.write(file_data)

        db = get_db()

        old_resume = db.execute(
            "SELECT stored_filename FROM resumes WHERE user_id=?",
            (user_id,)
        ).fetchone()

        db.execute("""
            INSERT INTO resumes(user_id, filename, stored_filename)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                filename=excluded.filename,
                stored_filename=excluded.stored_filename,
                uploaded_at=CURRENT_TIMESTAMP
        """, (user_id, original_filename, stored_filename))

        db.commit()

        # Delete previous resume after successful database update
        if old_resume:
            old_path = RESUME_FOLDER / old_resume["stored_filename"]

            if old_path.exists() and old_path != file_path:
                old_path.unlink()

        flash("Resume uploaded successfully!", "success")

    except Exception:
        if file_path.exists():
            file_path.unlink()

        flash("Unable to upload resume. Please try again.", "error")

    return redirect(url_for("profile_page"))


@app.route("/view_resume")
@login_required
def view_resume():
    user_id = session["user_id"]

    resume = get_db().execute(
        "SELECT stored_filename, filename FROM resumes WHERE user_id=?",
        (user_id,)
    ).fetchone()

    if not resume:
        flash("No resume uploaded yet.", "info")
        return redirect(url_for("profile_page"))

    file_path = RESUME_FOLDER / resume["stored_filename"]

    if not file_path.exists():
        flash("Resume file not found.", "error")
        return redirect(url_for("profile_page"))

    return send_file(
        file_path,
        mimetype="application/pdf",
        as_attachment=False,
        download_name=resume["filename"]
    )


@app.route("/delete_resume", methods=["POST"])
@login_required
def delete_resume():
    user_id = session["user_id"]

    db = get_db()

    resume = db.execute(
        "SELECT stored_filename FROM resumes WHERE user_id=?",
        (user_id,)
    ).fetchone()

    if not resume:
        flash("No resume found to delete.", "info")
        return redirect(url_for("profile_page"))

    file_path = RESUME_FOLDER / resume["stored_filename"]

    db.execute("DELETE FROM resumes WHERE user_id=?", (user_id,))
    db.commit()

    if file_path.exists():
        file_path.unlink()

    flash("Resume deleted successfully.", "success")
    return redirect(url_for("profile_page"))



# ------------------- App pages -------------------
@app.route("/assig.html")
@app.route("/assign.html")
@app.route("/assignment.html")
@app.route("/assessment")
@login_required
def assig_page():
    return render_template("assig.html", questions=QUESTION_BANK)


@app.route("/skill.html")
@app.route("/skill-gap.html")
@login_required
def skill_page():
    profile = get_profile(session["user_id"])

    name = (profile or {}).get("name") or session.get("name") or "Student"

    initials = "".join(
        part[0] for part in name.split()[:2]
    ).upper() or "S"

    return render_template(
        "skill.html",
        gaps=skill_gap_data(session["user_id"]),
        scores=get_skill_scores(session["user_id"]),
        name=name,
        initials=initials
    )


@app.route("/roadmap.html")
@app.route("/roadmap")
@login_required
def roadmap_page():
    generate_roadmap(session["user_id"])
    return render_template("roadmap.html", tasks=roadmap_tasks(session["user_id"]),
                           readiness=readiness_data(session["user_id"]))


@app.route("/read.html")
@app.route("/readiness.html")
@login_required
def read_page():
    return render_template("read.html", readiness=readiness_data(session["user_id"]),
                           gaps=skill_gap_data(session["user_id"]))


@app.route("/recom.html")
@app.route("/recommendations.html")
@login_required
def recom_page():
    profile = get_profile(session["user_id"])
    return render_template("recom.html", opportunities=matching_opportunities(profile),
                           gaps=skill_gap_data(session["user_id"]))


@app.route("/opp.html")
@app.route("/opportunities.html")
@login_required
def opp_page():
    profile = get_profile(session["user_id"])
    return render_template("opp.html", opportunities=matching_opportunities(profile),
                           profile=profile)


@app.route("/prog.html")
@app.route("/progress.html")
@login_required
def prog_page():
    return render_template("prog.html", tasks=roadmap_tasks(session["user_id"]),
                           readiness=readiness_data(session["user_id"]))


@app.route("/setting.html", methods=["GET", "POST"])
@app.route("/settings", methods=["GET", "POST"])
@login_required
def setting_page():

    user_id = session["user_id"]

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        username = request.form.get("username", "").strip()

        if not name or not email or not username:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("setting_page"))

        try:
            db = get_db()

            db.execute(
                "UPDATE users SET name=?, email=?, username=? WHERE id=?",
                (name, email, username, user_id)
            )

            db.commit()

            session["name"] = name

            flash("Settings saved successfully!", "success")
            return redirect(url_for("setting_page"))

        except sqlite3.IntegrityError:
            flash("Username already exists. Please choose another.", "error")
            return redirect(url_for("setting_page"))

    profile = get_profile(user_id)

    name = profile.get("name") or session.get("name") or "Student"
    initials = "".join(part[0] for part in name.split()[:2]).upper()

    return render_template(
        "setting.html",
        profile=profile,
        student_profile=profile,
        student_name=name,
        name=name,
        initials=initials
    )


@app.route("/learning.html")
@app.route("/learning")
@login_required
def learning_page():
    return render_template("learning.html", library=ROADMAP_LIBRARY,
                           skills=split_list(get_profile(session["user_id"]).get("skills")))


@app.errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "API endpoint not found."}), 404
    return render_template("base.html", student_name=session.get("name")), 404


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)),
            debug=os.environ.get("FLASK_DEBUG") == "1")
