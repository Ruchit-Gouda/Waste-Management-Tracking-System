# Reference copy, the real code is in app.py.
# Do not import this file from app.py.

from datetime import datetime
from flask import abort, flash, redirect, render_template, request, session, url_for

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
