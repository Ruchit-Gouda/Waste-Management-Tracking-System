# Reference copy, the real code is in app.py.
# Do not import this file from app.py.

import os
from functools import wraps
from flask import (
    Flask,
    abort,
    flash,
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


if __name__ == "__main__":
    # Start the Flask development server
    app.run(debug=True)
