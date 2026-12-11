import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

# Secret key used by Flask to sign session cookies and support flash messages.
# Set the SECRET_KEY environment variable in production instead of the fallback value.
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

# Initialize the Flask application
app = Flask(__name__)
app.secret_key = SECRET_KEY

# Store the SQLite database file inside the application root directory
app.config["DATABASE"] = os.environ.get(
    "WMTS_DATABASE",
    os.path.join(app.root_path, "waste_management.db"),
)

# Allowed waste types for citizen pickup requests
WASTE_TYPES = (
    "Household",
    "Plastic",
    "Organic / Kitchen",
    "Electronic",
    "Construction debris",
    "Hazardous",
    "Other",
)

# Ordered workflow steps used for status validation and progress bar display
STATUS_STEPS = ("Pending", "In Progress", "Collected")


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


def login_required(view):
    """Decorator that redirects unauthenticated visitors to /login."""

    @wraps(view)
    def wrapped_view(**kwargs):
        # Verify that a logged-in user is stored in the Flask session
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        return view(**kwargs)

    return wrapped_view


def admin_required(view):
    """Decorator that blocks non-admin users from accessing admin-only views."""

    @wraps(view)
    def wrapped_view(**kwargs):
        # Redirect anonymous visitors to login before checking role permissions
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        # Reject authenticated users who do not have the admin role
        if session.get("role") != "admin":
            abort(403)
        return view(**kwargs)

    return wrapped_view


@app.route("/")
def index():
    """Render the Waste Management Tracking System home page."""
    return render_template("index.html")


@app.route("/tips")
def tips():
    """Render the recycling and waste segregation tips page."""
    return render_template("tips.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Handle new citizen account registration."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Validate required input fields and minimum password length
        if not name or not email or not password:
            flash("All fields are required.", "error")
            return render_template("register.html", name=name, email=email)

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("register.html", name=name, email=email)

        db = get_db()

        # Reject duplicate email addresses before inserting the new user
        existing_user = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        if existing_user is not None:
            flash("An account with this email already exists.", "error")
            return render_template("register.html", name=name, email=email)

        # Hash the password with Werkzeug and store the new citizen user
        password_hash = generate_password_hash(password)
        try:
            db.execute(
                """
                INSERT INTO users (name, email, password_hash)
                VALUES (?, ?, ?)
                """,
                (name, email, password_hash),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("An account with this email already exists.", "error")
            return render_template("register.html", name=name, email=email)

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing user and store their details in the session."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Look up the user by email address
        db = get_db()
        user = db.execute(
            "SELECT id, name, email, password_hash, role FROM users WHERE email = ?",
            (email,),
        ).fetchone()

        # Verify that the user exists and the supplied password matches the stored hash
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "error")
            return render_template("login.html", email=email)

        # Reset the session and store the authenticated user's identity and role
        session.clear()
        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["role"] = user["role"]

        flash(f"Welcome back, {user['name']}!", "success")
        if user["role"] == "admin":
            return redirect(url_for("admin_panel"))
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Log out the current user by clearing the Flask session."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    """Display the logged-in user's waste requests and status counts."""
    db = get_db()

    # Fetch the user's requests ordered from newest to oldest
    user_requests = db.execute(
        """
        SELECT id, waste_type, description, address, area, preferred_date,
               status, admin_remark, created_at, updated_at
        FROM requests
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (session["user_id"],),
    ).fetchall()

    # Tally counts for each status stage across the user's requests
    counts = {step: 0 for step in STATUS_STEPS}
    for req in user_requests:
        if req["status"] in counts:
            counts[req["status"]] += 1

    return render_template(
        "dashboard.html",
        requests=user_requests,
        counts=counts,
    )


@app.route("/request/new", methods=["GET", "POST"])
@login_required
def request_new():
    """Render and process the form to create a new waste collection request."""
    if request.method == "POST":
        waste_type = request.form.get("waste_type", "").strip()
        description = request.form.get("description", "").strip()
        address = request.form.get("address", "").strip()
        area = request.form.get("area", "").strip()
        preferred_date_raw = request.form.get("preferred_date", "").strip()

        form_data = {
            "waste_type": waste_type,
            "description": description,
            "address": address,
            "area": area,
            "preferred_date": preferred_date_raw,
        }

        # Validate required fields and allowed waste type selection
        if waste_type not in WASTE_TYPES:
            flash("Please select a valid waste type.", "error")
            return render_template(
                "request_new.html", waste_types=WASTE_TYPES, form_data=form_data
            )

        if not description or not address or not area:
            flash("Description, address, and area are required.", "error")
            return render_template(
                "request_new.html", waste_types=WASTE_TYPES, form_data=form_data
            )

        # Validate optional preferred date when provided
        preferred_date = None
        if preferred_date_raw:
            try:
                datetime.strptime(preferred_date_raw, "%Y-%m-%d")
                preferred_date = preferred_date_raw
            except ValueError:
                flash("Preferred date must be in YYYY-MM-DD format.", "error")
                return render_template(
                    "request_new.html", waste_types=WASTE_TYPES, form_data=form_data
                )

        # Save the validated request with initial status Pending
        db = get_db()
        db.execute(
            """
            INSERT INTO requests (
                user_id, waste_type, description, address, area, preferred_date, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                waste_type,
                description,
                address,
                area,
                preferred_date,
                "Pending",
            ),
        )
        db.commit()

        flash("Your waste collection request has been submitted.", "success")
        return redirect(url_for("dashboard"))

    return render_template(
        "request_new.html", waste_types=WASTE_TYPES, form_data={}
    )


@app.route("/request/<int:request_id>")
@login_required
def request_detail(request_id):
    """Show full details, admin remark, and 3-step progress bar for a request."""
    db = get_db()

    # Load the request together with the submitting user's name and email
    waste_request = db.execute(
        """
        SELECT r.id, r.user_id, r.waste_type, r.description, r.address, r.area,
               r.preferred_date, r.status, r.admin_remark, r.created_at, r.updated_at,
               u.name AS user_name, u.email AS user_email
        FROM requests r
        JOIN users u ON r.user_id = u.id
        WHERE r.id = ?
        """,
        (request_id,),
    ).fetchone()

    if waste_request is None:
        abort(404)

    # Allow access only to the request owner or an admin
    if (
        session.get("role") != "admin"
        and waste_request["user_id"] != session.get("user_id")
    ):
        abort(403)

    # Determine the 0-based index of the current status for the 3-step progress bar
    current_step_index = (
        STATUS_STEPS.index(waste_request["status"])
        if waste_request["status"] in STATUS_STEPS
        else 0
    )

    return render_template(
        "request_detail.html",
        req=waste_request,
        status_steps=STATUS_STEPS,
        current_step_index=current_step_index,
    )


@app.route("/request/<int:request_id>/cancel", methods=["POST"])
@login_required
def cancel_request(request_id):
    """Allow the request owner to cancel a request while its status is Pending."""
    db = get_db()

    waste_request = db.execute(
        "SELECT id, user_id, status FROM requests WHERE id = ?",
        (request_id,),
    ).fetchone()

    if waste_request is None:
        abort(404)

    # Only the citizen who owns the request may cancel it
    if waste_request["user_id"] != session.get("user_id"):
        abort(403)

    # Only Pending requests can be cancelled
    if waste_request["status"] != "Pending":
        flash("Only Pending requests can be cancelled.", "error")
        return redirect(url_for("request_detail", request_id=request_id))

    db.execute(
        "DELETE FROM requests WHERE id = ? AND user_id = ? AND status = ?",
        (request_id, session["user_id"], "Pending"),
    )
    db.commit()

    flash("Request has been cancelled.", "info")
    return redirect(url_for("dashboard"))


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


if __name__ == "__main__":
    # Start the Flask development server
    app.run(debug=True)
