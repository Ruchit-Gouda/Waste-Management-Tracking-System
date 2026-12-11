# Waste Management Tracking System

A web application built with Flask and SQLite for citizens to submit and track waste collection requests, learn proper waste segregation, and allow administrators to monitor and update pickup statuses.

## Tech Stack

- **Backend:** Python, Flask, Werkzeug (password hashing)
- **Database:** SQLite (`sqlite3`)
- **Frontend:** HTML (Jinja2 templates), CSS

## Features

- **Authentication:** Citizen registration, login, logout, hashed passwords, and session-based role access control (`login_required` and `admin_required`).
- **Citizen Portal:** Personal dashboard with request counts (`Pending`, `In Progress`, `Collected`), new pickup request form, request detail view with a 3-step progress bar and admin remarks, and cancellation of `Pending` requests.
- **Admin Panel:** Overview of citizen count, per-status request counts, top 5 areas by request volume, status filtering, and inline status/remark updates.
- **Recycling Tips:** Public guide at `/tips` covering Green Bin (wet waste), Blue Bin (dry waste), Red Bin (hazardous waste), and E-Waste.

## How to Install and Run

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start the application:
   ```bash
   python app.py
   ```
   The SQLite database (`waste_management.db`) and tables are created automatically on startup, along with the default admin account if none exists.

3. Open your browser and visit:
   ```text
   http://127.0.0.1:5000
   ```

## Demo Admin Login

- **Email:** `admin@wmts.com`
- **Password:** `admin123`

## Running Tests

The test suite uses Python's built-in `unittest` module with the Flask test client and temporary SQLite databases (so your local database is never modified):

```bash
python -m unittest -v test_app.py
```

## Folder Structure

```text
.
├── app.py                  # Flask application, SQLite setup, auth, citizen & admin routes
├── requirements.txt        # Python dependencies
├── test_app.py             # Unit & integration tests (15 test cases)
├── README.md               # Project documentation
├── static/
│   └── style.css           # Site-wide responsive green-themed stylesheet
└── templates/
    ├── base.html           # Shared layout, navigation bar, and flash messages
    ├── index.html          # Home page
    ├── login.html          # Login form
    ├── register.html       # Citizen registration form
    ├── dashboard.html      # Citizen request dashboard and status counts
    ├── request_new.html    # New waste collection request form
    ├── request_detail.html # Request details, admin remark, and 3-step progress bar
    ├── admin.html          # Admin panel with stats, top areas, filter, and status updates
    └── tips.html           # Recycling & waste segregation tips page
```
