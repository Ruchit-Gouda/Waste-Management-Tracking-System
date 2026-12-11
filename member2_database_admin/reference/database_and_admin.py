# Reference copy, the real code is in app.py.
# Do not import this file from app.py.

import os
import sqlite3
from flask import abort, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

# Store the SQLite database file inside the application root directory
app.config["DATABASE"] = os.environ.get(
    "WMTS_DATABASE",
    os.path.join(app.root_path, "waste_management.db"),
)


def get_db():
    """Return a SQLite database connection for the current application context."""
    # Reuse the existing connection within the same request/app context
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        # Return rows as dictionary-like objects so columns can be accessed by name
        g.db.row_factory = sqlite3.Row
        # Enable foreign key constraint enforcement for every SQLite connection
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    """Close the database connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create database tables if needed and seed the default admin user."""
    with app.app_context():
        db = get_db()

        # Create the users table for citizen and admin accounts
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'citizen',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Create the requests table for waste pickup/tracking requests linked to users
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                waste_type TEXT NOT NULL,
                description TEXT,
                address TEXT NOT NULL,
                area TEXT NOT NULL,
                preferred_date TEXT,
                status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK (status IN ('Pending', 'In Progress', 'Collected')),
                admin_remark TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
            """
        )

        # Check whether any admin user already exists before seeding the default admin
        existing_admin = db.execute(
            "SELECT id FROM users WHERE role = ? OR email = ? LIMIT 1",
            ("admin", "admin@wmts.com"),
        ).fetchone()

        if existing_admin is None:
            # Hash the default admin password instead of storing plain text
            admin_password_hash = generate_password_hash("admin123")
            db.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                ("Admin", "admin@wmts.com", admin_password_hash, "admin"),
            )

        # Persist schema creation and any initial seed data
        db.commit()


# Automatically initialize the database and tables when the app starts
init_db()


@app.route("/admin")
@login_required
@admin_required
def admin_panel():
    """Render the admin dashboard with summary stats, top areas, and all requests."""
    db = get_db()

    # Count total registered citizen accounts
    citizen_count_row = db.execute(
        "SELECT COUNT(*) AS total FROM users WHERE role = ?",
        ("citizen",),
    ).fetchone()
    citizen_count = citizen_count_row["total"] if citizen_count_row else 0

    # Count requests grouped by status, ensuring all three valid statuses appear
    status_counts = {step: 0 for step in STATUS_STEPS}
    status_rows = db.execute(
        "SELECT status, COUNT(*) AS total FROM requests GROUP BY status"
    ).fetchall()
    for row in status_rows:
        if row["status"] in status_counts:
            status_counts[row["status"]] = row["total"]

    # Find the top 5 areas ordered by request volume
    top_areas = db.execute(
        """
        SELECT area, COUNT(*) AS request_count
        FROM requests
        GROUP BY area
        ORDER BY request_count DESC, area ASC
        LIMIT ?
        """,
        (5,),
    ).fetchall()

    # Read optional status filter from query string
    selected_status = request.args.get("status", "All").strip()
    if selected_status in STATUS_STEPS:
        all_requests = db.execute(
            """
            SELECT r.id, r.user_id, r.waste_type, r.description, r.address, r.area,
                   r.preferred_date, r.status, r.admin_remark, r.created_at, r.updated_at,
                   u.name AS citizen_name
            FROM requests r
            JOIN users u ON r.user_id = u.id
            WHERE r.status = ?
            ORDER BY r.created_at DESC, r.id DESC
            """,
            (selected_status,),
        ).fetchall()
    else:
        selected_status = "All"
        all_requests = db.execute(
            """
            SELECT r.id, r.user_id, r.waste_type, r.description, r.address, r.area,
                   r.preferred_date, r.status, r.admin_remark, r.created_at, r.updated_at,
                   u.name AS citizen_name
            FROM requests r
            JOIN users u ON r.user_id = u.id
            ORDER BY r.created_at DESC, r.id DESC
            """
        ).fetchall()

    return render_template(
        "admin.html",
        citizen_count=citizen_count,
        status_counts=status_counts,
        top_areas=top_areas,
        requests=all_requests,
        status_steps=STATUS_STEPS,
        selected_status=selected_status,
    )


@app.route("/admin/request/<int:request_id>/update", methods=["POST"])
@login_required
@admin_required
def admin_update_request(request_id):
    """Validate and update a request's status, admin remark, and updated_at timestamp."""
    db = get_db()

    existing_request = db.execute(
        "SELECT id FROM requests WHERE id = ?",
        (request_id,),
    ).fetchone()
    if existing_request is None:
        abort(404)

    new_status = request.form.get("status", "").strip()
    admin_remark = request.form.get("admin_remark", "").strip()
    filter_status = request.form.get("filter_status", "All").strip()

    # Reject any status outside the three valid workflow values
    if new_status not in STATUS_STEPS:
        flash("Invalid status selected. Allowed values: Pending, In Progress, Collected.", "error")
        if filter_status in STATUS_STEPS:
            return redirect(url_for("admin_panel", status=filter_status))
        return redirect(url_for("admin_panel"))

    db.execute(
        """
        UPDATE requests
        SET status = ?, admin_remark = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (new_status, admin_remark or None, request_id),
    )
    db.commit()

    flash(f"Request #{request_id} updated to {new_status}.", "success")
    if filter_status in STATUS_STEPS:
        return redirect(url_for("admin_panel", status=filter_status))
    return redirect(url_for("admin_panel"))
