import os
import sqlite3
import tempfile
import unittest

# Configure a temporary database path before importing app so the real DB is never touched
_IMPORT_TEMP_DB_FD, _IMPORT_TEMP_DB_PATH = tempfile.mkstemp(suffix=".db")
os.close(_IMPORT_TEMP_DB_FD)
os.environ["WMTS_DATABASE"] = _IMPORT_TEMP_DB_PATH

from app import app, init_db  # noqa: E402


class WasteManagementTestCase(unittest.TestCase):
    """Integration tests for authentication, citizen requests, and admin workflows."""

    @classmethod
    def tearDownClass(cls):
        """Remove the temporary database file created during module import."""
        if os.path.exists(_IMPORT_TEMP_DB_PATH):
            os.remove(_IMPORT_TEMP_DB_PATH)

    def setUp(self):
        """Create an isolated temporary SQLite database and Flask test client for each test."""
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(self.db_fd)
        app.config["DATABASE"] = self.db_path
        app.config["TESTING"] = True
        init_db()
        self.client = app.test_client()

    def tearDown(self):
        """Delete the per-test temporary SQLite database file."""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def register_user(self, name, email, password, follow_redirects=False):
        """Helper to submit the registration form."""
        return self.client.post(
            "/register",
            data={"name": name, "email": email, "password": password},
            follow_redirects=follow_redirects,
        )

    def login_user(self, email, password, follow_redirects=False):
        """Helper to submit the login form."""
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=follow_redirects,
        )

    def fetch_one(self, query, params=()):
        """Execute a read query against the temporary test DB and close the connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            return conn.execute(query, params).fetchone()
        finally:
            conn.close()

    def test_01_register_succeeds(self):
        """1) Registering a valid citizen account succeeds and stores the user."""
        response = self.register_user(
            "Alice", "alice@example.com", "secret123", follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Registration successful! Please log in.", response.data)

        user = self.fetch_one(
            "SELECT name, email, role FROM users WHERE email = ?",
            ("alice@example.com",),
        )
        self.assertIsNotNone(user)
        self.assertEqual(user["name"], "Alice")
        self.assertEqual(user["role"], "citizen")

    def test_02_register_duplicate_email_fails(self):
        """2) Registering with an already registered email is rejected."""
        self.register_user("Alice", "alice@example.com", "secret123")
        response = self.register_user(
            "Alice Two", "alice@example.com", "another123", follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"An account with this email already exists.", response.data)

        row = self.fetch_one(
            "SELECT COUNT(*) AS cnt FROM users WHERE email = ?",
            ("alice@example.com",),
        )
        self.assertEqual(row["cnt"], 1)

    def test_03_register_short_password_fails(self):
        """3) Registering with a password shorter than 6 characters is rejected."""
        response = self.register_user(
            "Bob", "bob@example.com", "12345", follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Password must be at least 6 characters long.", response.data)

        user = self.fetch_one(
            "SELECT id FROM users WHERE email = ?",
            ("bob@example.com",),
        )
        self.assertIsNone(user)

    def test_04_login_succeeds(self):
        """4) Logging in with valid credentials succeeds and sets session data."""
        self.register_user("Alice", "alice@example.com", "secret123")
        response = self.login_user("alice@example.com", "secret123", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Welcome back, Alice!", response.data)

        with self.client.session_transaction() as sess:
            self.assertIn("user_id", sess)
            self.assertEqual(sess["name"], "Alice")
            self.assertEqual(sess["role"], "citizen")

    def test_05_login_wrong_password_fails(self):
        """5) Logging in with an incorrect password fails."""
        self.register_user("Alice", "alice@example.com", "secret123")
        response = self.login_user("alice@example.com", "wrongpass", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid email or password.", response.data)

        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

    def test_06_dashboard_requires_login(self):
        """6) Accessing /dashboard without logging in redirects to /login."""
        response = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))

    def test_07_submit_valid_request_saves_pending(self):
        """7) Submitting a valid pickup request saves it with status Pending."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")

        response = self.client.post(
            "/request/new",
            data={
                "waste_type": "Plastic",
                "description": "Two bags of clean plastic bottles",
                "address": "42 Oak Street",
                "area": "Greenwood",
                "preferred_date": "2026-12-20",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your waste collection request has been submitted.", response.data)

        req = self.fetch_one(
            "SELECT waste_type, description, address, area, preferred_date, status FROM requests"
        )
        self.assertIsNotNone(req)
        self.assertEqual(req["waste_type"], "Plastic")
        self.assertEqual(req["description"], "Two bags of clean plastic bottles")
        self.assertEqual(req["address"], "42 Oak Street")
        self.assertEqual(req["area"], "Greenwood")
        self.assertEqual(req["preferred_date"], "2026-12-20")
        self.assertEqual(req["status"], "Pending")

    def test_08_submit_request_empty_description_rejected(self):
        """8) Submitting a request with an empty description is rejected."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")

        response = self.client.post(
            "/request/new",
            data={
                "waste_type": "Household",
                "description": "   ",
                "address": "42 Oak Street",
                "area": "Greenwood",
                "preferred_date": "",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Description, address, and area are required.", response.data)

        row = self.fetch_one("SELECT COUNT(*) AS cnt FROM requests")
        self.assertEqual(row["cnt"], 0)

    def test_09_admin_updates_status_to_collected_with_remark(self):
        """9) Admin sets status to Collected with a remark and the citizen sees both."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")
        self.client.post(
            "/request/new",
            data={
                "waste_type": "Electronic",
                "description": "Old monitor and keyboard",
                "address": "10 Pine Ave",
                "area": "Midtown",
                "preferred_date": "",
            },
        )
        self.client.get("/logout")

        req_id = self.fetch_one("SELECT id FROM requests")["id"]

        # Log in as the seeded admin user and update the request
        self.login_user("admin@wmts.com", "admin123")
        update_resp = self.client.post(
            f"/admin/request/{req_id}/update",
            data={
                "status": "Collected",
                "admin_remark": "Picked up by recycling van",
            },
            follow_redirects=True,
        )
        self.assertEqual(update_resp.status_code, 200)
        self.assertIn(b"updated to Collected.", update_resp.data)
        self.client.get("/logout")

        # Citizen logs back in and verifies status and remark on the detail page
        self.login_user("alice@example.com", "secret123")
        detail_resp = self.client.get(f"/request/{req_id}")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertIn(b"Collected", detail_resp.data)
        self.assertIn(b"Picked up by recycling van", detail_resp.data)

    def test_10_citizen_cannot_open_admin(self):
        """10) A citizen is blocked from opening /admin."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")
        response = self.client.get("/admin")
        self.assertEqual(response.status_code, 403)

    def test_11_citizen_cannot_view_another_citizens_request(self):
        """11) A citizen cannot view another citizen's request."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")
        self.client.post(
            "/request/new",
            data={
                "waste_type": "Household",
                "description": "General household waste",
                "address": "101 Maple Rd",
                "area": "Westside",
                "preferred_date": "",
            },
        )
        self.client.get("/logout")

        req_id = self.fetch_one("SELECT id FROM requests")["id"]

        self.register_user("Bob", "bob@example.com", "secret123")
        self.login_user("bob@example.com", "secret123")
        response = self.client.get(f"/request/{req_id}")
        self.assertEqual(response.status_code, 403)

    def test_12_citizen_can_cancel_pending_request(self):
        """12) A citizen can cancel their own Pending request."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")
        self.client.post(
            "/request/new",
            data={
                "waste_type": "Organic / Kitchen",
                "description": "Garden trimmings and kitchen peels",
                "address": "77 Birch Ln",
                "area": "Northpark",
                "preferred_date": "",
            },
        )

        req_id = self.fetch_one("SELECT id FROM requests")["id"]

        response = self.client.post(
            f"/request/{req_id}/cancel", follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Request has been cancelled.", response.data)

        req = self.fetch_one(
            "SELECT id FROM requests WHERE id = ?", (req_id,)
        )
        self.assertIsNone(req)

    def test_13_citizen_cannot_cancel_in_progress_request(self):
        """13) A citizen cannot cancel a request once its status is In Progress."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")
        self.client.post(
            "/request/new",
            data={
                "waste_type": "Construction debris",
                "description": "Broken tiles and bricks",
                "address": "88 Cedar Blvd",
                "area": "Eastend",
                "preferred_date": "",
            },
        )
        self.client.get("/logout")

        req_id = self.fetch_one("SELECT id FROM requests")["id"]

        # Admin moves the request to In Progress
        self.login_user("admin@wmts.com", "admin123")
        self.client.post(
            f"/admin/request/{req_id}/update",
            data={"status": "In Progress", "admin_remark": "Crew dispatched"},
        )
        self.client.get("/logout")

        # Citizen attempts to cancel the In Progress request
        self.login_user("alice@example.com", "secret123")
        response = self.client.post(
            f"/request/{req_id}/cancel", follow_redirects=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Only Pending requests can be cancelled.", response.data)

        req = self.fetch_one(
            "SELECT status FROM requests WHERE id = ?", (req_id,)
        )
        self.assertIsNotNone(req)
        self.assertEqual(req["status"], "In Progress")

    def test_14_admin_filter_empty_for_unused_status(self):
        """14) Admin status filter shows no results when no requests have that status."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")
        self.client.post(
            "/request/new",
            data={
                "waste_type": "Hazardous",
                "description": "Old paint cans",
                "address": "15 Willow Way",
                "area": "Southgate",
                "preferred_date": "",
            },
        )
        self.client.get("/logout")

        self.login_user("admin@wmts.com", "admin123")
        response = self.client.get("/admin?status=Collected")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No requests found.", response.data)
        self.assertNotIn(b"15 Willow Way", response.data)

    def test_15_logout_works(self):
        """15) Logging out clears the session and blocks subsequent protected access."""
        self.register_user("Alice", "alice@example.com", "secret123")
        self.login_user("alice@example.com", "secret123")

        # Confirm authenticated access works before logout
        self.assertEqual(self.client.get("/dashboard").status_code, 200)

        logout_resp = self.client.get("/logout", follow_redirects=True)
        self.assertEqual(logout_resp.status_code, 200)
        self.assertIn(b"You have been logged out.", logout_resp.data)

        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

        # Confirm protected route redirects to /login after logout
        after_resp = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(after_resp.status_code, 302)
        self.assertTrue(after_resp.headers["Location"].endswith("/login"))


if __name__ == "__main__":
    unittest.main()
