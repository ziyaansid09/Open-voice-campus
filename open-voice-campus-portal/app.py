import os
from functools import wraps
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session
)
from dotenv import load_dotenv

import firebase_admin
from firebase_admin import credentials, firestore


# -----------------------------
# App Setup
# -----------------------------
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "").strip()
FIREBASE_CREDENTIALS_PATH = os.getenv(
    "FIREBASE_CREDENTIALS_PATH",
    "firebase_key/serviceAccountKey.json"
)

# Department -> Categories mapping (used for UI dropdown)
DEPARTMENT_CATEGORIES = {
    "Administration": [
        "Admissions", "Fees", "Scholarship", "ID Card", "Exams", "Attendance", "Other"
    ],
    "Academic": [
        "Teaching Quality", "Syllabus Coverage", "Lab Facilities", "Assignments", "Evaluation/Marks", "Other"
    ],
    "IT": [
        "Wi-Fi/Network", "Portal/ERP", "Computer Lab", "Website", "Email/Accounts", "Other"
    ],
    "Infrastructure": [
        "Classroom", "Washroom", "Water", "Electricity", "Furniture", "Cleanliness", "Other"
    ],
    "Canteen/Hostel": [
        "Food Quality", "Cleanliness", "Pricing", "Hostel Rooms", "Mess Timings", "Other"
    ],
    "Transport": [
        "Bus Timing", "Routes", "Overcrowding", "Driver/Staff", "Other"
    ],
}

DEPARTMENTS = list(DEPARTMENT_CATEGORIES.keys())
TYPES = [("complaint", "Complaint"), ("suggestion", "Suggestion")]


# -----------------------------
# Firebase Init
# -----------------------------
def init_firebase():
    """
    Initializes Firebase Admin SDK once.
    If credentials are missing, prints a clear console error and raises.
    """
    if firebase_admin._apps:
        return

    if not os.path.exists(FIREBASE_CREDENTIALS_PATH):
        print("\n[ERROR] Firebase service account key JSON not found!")
        print(f"        Expected at: {FIREBASE_CREDENTIALS_PATH}")
        print("        Fix: Place your serviceAccountKey.json there, or set FIREBASE_CREDENTIALS_PATH in .env\n")
        raise FileNotFoundError(f"Missing Firebase credentials at {FIREBASE_CREDENTIALS_PATH}")

    cred = credentials.Certificate(FIREBASE_CREDENTIALS_PATH)
    firebase_admin.initialize_app(cred)


def get_db():
    init_firebase()
    return firestore.client()


# -----------------------------
# Admin Auth (Optional)
# -----------------------------
def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        # If no admin password set, admin pages are open (demo mode)
        if not ADMIN_PASSWORD:
            return fn(*args, **kwargs)

        # If password set, require session login
        if session.get("is_admin") is True:
            return fn(*args, **kwargs)

        flash("Admin login required.", "warning")
        return redirect(url_for("admin_login"))
    return wrapper


# -----------------------------
# Helpers
# -----------------------------
def safe_str(value: str) -> str:
    return (value or "").strip()


def validate_issue(form):
    issue_type = safe_str(form.get("type"))
    department = safe_str(form.get("department"))
    category = safe_str(form.get("category"))
    description = safe_str(form.get("description"))

    errors = []
    if issue_type not in [t[0] for t in TYPES]:
        errors.append("Please select a valid Type (Complaint/Suggestion).")
    if department not in DEPARTMENTS:
        errors.append("Please select a valid Department.")
    if not category:
        errors.append("Category is required.")
    if not description:
        errors.append("Description is required.")

    return errors, {
        "type": issue_type,
        "department": department,
        "category": category,
        "description": description
    }


def format_created_at(ts):
    """
    Firestore timestamp -> readable string (handles missing/None)
    """
    if not ts:
        return "-"
    # Firestore timestamp often has .to_datetime()
    try:
        dt = ts.to_datetime()
    except Exception:
        # If it already is a datetime
        dt = ts if isinstance(ts, datetime) else None

    if not dt:
        return "-"
    return dt.strftime("%Y-%m-%d %H:%M:%S")


# -----------------------------
# Routes
# -----------------------------
@app.get("/")
def index():
    return render_template(
        "index.html",
        departments=DEPARTMENTS,
        dept_categories=DEPARTMENT_CATEGORIES,
        types=TYPES
    )


@app.post("/submit")
def submit():
    errors, data = validate_issue(request.form)
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("index"))

    db = get_db()

    doc = {
        "type": data["type"],
        "department": data["department"],
        "category": data["category"],
        "description": data["description"],
        "status": "Active",
        "created_at": firestore.SERVER_TIMESTAMP
    }

    db.collection("issues").add(doc)
    flash("Submitted successfully. Thank you!", "success")
    return redirect(url_for("index"))


@app.get("/admin/login")
def admin_login():
    # If admin password not set, no need to login
    if not ADMIN_PASSWORD:
        return redirect(url_for("admin_dashboard"))
    return render_template("admin_login.html")


@app.post("/admin/login")
def admin_login_post():
    if not ADMIN_PASSWORD:
        return redirect(url_for("admin_dashboard"))

    password = safe_str(request.form.get("password"))
    if password == ADMIN_PASSWORD:
        session["is_admin"] = True
        flash("Logged in as admin.", "success")
        return redirect(url_for("admin_dashboard"))

    flash("Incorrect admin password.", "error")
    return redirect(url_for("admin_login"))


@app.post("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("Logged out.", "success")
    return redirect(url_for("index"))


@app.get("/admin")
@admin_required
def admin_dashboard():
    db = get_db()

    # Active issues only
    docs = (
        db.collection("issues")
        .where("status", "==", "Active")
        .order_by("created_at", direction=firestore.Query.DESCENDING)
        .stream()
    )

    issues = []
    for d in docs:
        obj = d.to_dict()
        obj["id"] = d.id
        obj["created_at_fmt"] = format_created_at(obj.get("created_at"))
        issues.append(obj)

    return render_template("admin.html", issues=issues, admin_protected=bool(ADMIN_PASSWORD))


@app.post("/resolve/<doc_id>")
@admin_required
def resolve_issue(doc_id):
    db = get_db()

    ref = db.collection("issues").document(doc_id)
    snap = ref.get()
    if not snap.exists:
        flash("Issue not found.", "error")
        return redirect(url_for("admin_dashboard"))

    ref.update({"status": "Resolved"})
    flash("Issue marked Resolved", "success")
    return redirect(url_for("admin_dashboard"))


@app.get("/all")
@admin_required
def all_issues():
    db = get_db()

    docs = (
        db.collection("issues")
        .order_by("created_at", direction=firestore.Query.DESCENDING)
        .stream()
    )

    issues = []
    for d in docs:
        obj = d.to_dict()
        obj["id"] = d.id
        obj["created_at_fmt"] = format_created_at(obj.get("created_at"))
        issues.append(obj)

    return render_template("all.html", issues=issues, admin_protected=bool(ADMIN_PASSWORD))


if __name__ == "__main__":
    # Runs on http://127.0.0.1:5000
    app.run(debug=True)
