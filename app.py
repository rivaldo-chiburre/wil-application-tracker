"""WIL Application Tracker - a small Flask app for tracking internship (WIL) applications.

Run locally:
    pip install -r requirements.txt
    flask --app app run --debug
"""
import hmac
import os
import secrets
import sqlite3
from datetime import date

from flask import (
    Flask, abort, flash, g, redirect, render_template, request, session, url_for,
)

STATUSES = ["Planned", "Applied", "Interview", "Offer", "Rejected"]
OPEN_STATUSES = ("Planned", "Applied", "Interview")  # still waiting on something

SCHEMA = """
CREATE TABLE IF NOT EXISTS applications (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    company      TEXT NOT NULL,
    role         TEXT NOT NULL,
    location     TEXT,
    status       TEXT NOT NULL,
    applied_on   TEXT,
    follow_up_on TEXT,
    notes        TEXT,
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE=os.path.join(app.instance_path, "wil_tracker.sqlite"),
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    app.teardown_appcontext(close_db)  # registered first so start-up connections close too
    with app.app_context():
        get_db().executescript(SCHEMA)
    app.jinja_env.globals["csrf_token"] = csrf_token
    app.before_request(csrf_protect)

    # ---------- Routes ----------
    @app.route("/")
    def index():
        status = request.args.get("status", "")
        if status not in STATUSES:
            status = ""

        db = get_db()
        if status:
            rows = db.execute(
                "SELECT * FROM applications WHERE status = ? ORDER BY created_at DESC, id DESC",
                (status,),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM applications ORDER BY created_at DESC, id DESC"
            ).fetchall()

        counts = {s: 0 for s in STATUSES}
        for r in db.execute("SELECT status, COUNT(*) AS c FROM applications GROUP BY status"):
            counts[r["status"]] = r["c"]

        return render_template(
            "index.html",
            applications=rows,
            counts=counts,
            total=sum(counts.values()),
            statuses=STATUSES,
            open_statuses=OPEN_STATUSES,
            current_status=status,
            today=date.today().isoformat(),
        )

    @app.route("/add", methods=("GET", "POST"))
    def add():
        if request.method == "POST":
            data, errors = validate(request.form)
            if not errors:
                get_db().execute(
                    "INSERT INTO applications "
                    "(company, role, location, status, applied_on, follow_up_on, notes) "
                    "VALUES (:company, :role, :location, :status, :applied_on, :follow_up_on, :notes)",
                    data,
                )
                get_db().commit()
                flash("Application added.", "success")
                return redirect(url_for("index"))
            return render_template(
                "form.html", data=data, errors=errors, statuses=STATUSES,
                heading="Add application", editing=False,
            ), 400

        blank = {"company": "", "role": "", "location": "", "status": "Planned",
                 "applied_on": "", "follow_up_on": "", "notes": ""}
        return render_template(
            "form.html", data=blank, errors={}, statuses=STATUSES,
            heading="Add application", editing=False,
        )

    @app.route("/<int:app_id>/edit", methods=("GET", "POST"))
    def edit(app_id):
        row = get_application(app_id)
        if request.method == "POST":
            data, errors = validate(request.form)
            if not errors:
                data["id"] = app_id
                get_db().execute(
                    "UPDATE applications SET company=:company, role=:role, location=:location, "
                    "status=:status, applied_on=:applied_on, follow_up_on=:follow_up_on, "
                    "notes=:notes WHERE id=:id",
                    data,
                )
                get_db().commit()
                flash("Application updated.", "success")
                return redirect(url_for("index"))
            return render_template(
                "form.html", data=data, errors=errors, statuses=STATUSES,
                heading="Edit application", editing=True,
            ), 400

        data = {k: (row[k] or "") for k in
                ("company", "role", "location", "status", "applied_on", "follow_up_on", "notes")}
        return render_template(
            "form.html", data=data, errors={}, statuses=STATUSES,
            heading="Edit application", editing=True,
        )

    @app.route("/<int:app_id>/delete", methods=("POST",))
    def delete(app_id):
        get_application(app_id)  # 404 if it does not exist
        get_db().execute("DELETE FROM applications WHERE id = ?", (app_id,))
        get_db().commit()
        flash("Application deleted.", "success")
        return redirect(url_for("index"))

    return app


# ---------- Database helpers ----------
def get_db():
    if "db" not in g:
        from flask import current_app
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def get_application(app_id):
    row = get_db().execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    if row is None:
        abort(404)
    return row


# ---------- Form validation ----------
def validate(form):
    """Clean form input. Returns (data, errors). Always validate on the server:
    browser-side checks can be bypassed."""
    data = {
        "company": form.get("company", "").strip(),
        "role": form.get("role", "").strip(),
        "location": form.get("location", "").strip(),
        "status": form.get("status", "").strip(),
        "applied_on": form.get("applied_on", "").strip(),
        "follow_up_on": form.get("follow_up_on", "").strip(),
        "notes": form.get("notes", "").strip(),
    }
    errors = {}

    for field, label in (("company", "Company"), ("role", "Role")):
        if not data[field]:
            errors[field] = f"{label} is required."
        elif len(data[field]) > 100:
            errors[field] = f"{label} must be 100 characters or fewer."
    if len(data["location"]) > 100:
        errors["location"] = "Location must be 100 characters or fewer."
    if len(data["notes"]) > 1000:
        errors["notes"] = "Notes must be 1000 characters or fewer."
    if data["status"] not in STATUSES:
        errors["status"] = "Choose a valid status."

    parsed = {}
    for field in ("applied_on", "follow_up_on"):
        if data[field]:
            try:
                parsed[field] = date.fromisoformat(data[field])
                data[field] = parsed[field].isoformat()
            except ValueError:
                errors[field] = "Enter a valid date."
    if len(parsed) == 2 and parsed["follow_up_on"] < parsed["applied_on"]:
        errors["follow_up_on"] = "Follow-up date cannot be before the application date."

    # Store empty optional fields as NULL rather than empty strings.
    for field in ("location", "applied_on", "follow_up_on", "notes"):
        if not data[field]:
            data[field] = None
    return data, errors


# ---------- CSRF protection ----------
# A random token is stored in the user's session and must come back with every
# POST form. This stops other websites from submitting forms on the user's behalf.
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def csrf_protect():
    if request.method == "POST":
        sent = request.form.get("_csrf", "")
        expected = session.get("_csrf", "")
        if not expected or not hmac.compare_digest(sent, expected):
            abort(400, "Invalid or missing CSRF token.")


if __name__ == "__main__":
    create_app().run(debug=True)
