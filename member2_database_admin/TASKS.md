# Member 2: Database & Admin Panel

## Role
You are the Database and Admin Panel owner for the Waste Management Tracking System. You design and initialize the SQLite database (`users` and `requests` tables), seed the default admin account on startup, and build the `/admin` dashboard logic with statistics, top areas, status filtering, and status/remark updates.

## What to Learn First
- Basic SQL (`CREATE TABLE`, `INSERT`, `SELECT`, `UPDATE`, `COUNT`, `GROUP BY`, `ORDER BY`, `LIMIT`, `JOIN`)
- SQLite in Python (`sqlite3.connect`, `sqlite3.Row`, `PRAGMA foreign_keys = ON`)
- SQL injection prevention using `?` placeholders
- Flask application context (`g`, `@app.teardown_appcontext`)
- Reading URL query parameters (`request.args.get`) and form data (`request.form.get`)

## Step-by-Step Task List
1. **Write `get_db()` and `close_db()`:** Open a SQLite connection stored on Flask's `g` object, set `row_factory = sqlite3.Row` so columns can be read by name, turn on `PRAGMA foreign_keys = ON`, and close the connection when the request ends.
2. **Create the `users` table in `init_db()`:** Include `id` (primary key), `name`, `email` (`UNIQUE`), `password_hash`, `role` (default `'citizen'`), and `created_at`.
3. **Create the `requests` table in `init_db()`:** Include `id`, `user_id` (foreign key referencing `users.id`), `waste_type`, `description`, `address`, `area`, `preferred_date`, `status` (default `'Pending'` with a `CHECK` for `'Pending'`, `'In Progress'`, `'Collected'`), `admin_remark`, `created_at`, and `updated_at`.
4. **Seed the default admin user:** In `init_db()`, check if an admin already exists; if not, insert `admin@wmts.com` with password `admin123` hashed via `generate_password_hash` and `role = 'admin'`, then call `init_db()` when the app starts.
5. **Build `/admin` (`GET`):** Protect it with `@login_required` and `@admin_required`. Query the number of citizens (`WHERE role = ?`), request counts grouped by status, and the top 5 areas (`GROUP BY area ORDER BY request_count DESC LIMIT ?`).
6. **Add status filtering to `/admin`:** Read `request.args.get("status", "All")`. If it is one of `Pending`, `In Progress`, or `Collected`, filter requests with `WHERE r.status = ?`; otherwise return all requests newest first joined with citizen names.
7. **Build `/admin/request/<int:request_id>/update` (`POST`):** Protect it with `@login_required` and `@admin_required`. Reject any status not in `('Pending', 'In Progress', 'Collected')`, update `status`, `admin_remark`, and `updated_at = CURRENT_TIMESTAMP` using `?` placeholders, flash a message, and redirect back to `/admin`.

## Files in the Main Project That Belong to You
- `app.py` (`get_db`, `close_db`, `init_db`, `admin_panel`, `admin_update_request`)

## What to Hand to Other Members and When
- **First (right after setup):** Hand the table column names (`users` and `requests`) and `get_db()` helper to Member 1 (for `/register` and `/login`) and Member 3 (for citizen request queries).
- **After `/admin` routes are ready:** Hand the variable names passed to `admin.html` (`citizen_count`, `status_counts`, `top_areas`, `requests`, `status_steps`, `selected_status`) to Member 4 so they can build the admin template.
- **When complete:** Send your finished code in `my_work/` to Member 1 to merge into `app.py`.

## You Are Done When
- [ ] `waste_management.db` is created automatically on startup with `users` and `requests` tables.
- [ ] Admin `admin@wmts.com` / `admin123` is seeded once (not duplicated on restart).
- [ ] Every SQL query with user input or parameters uses `?` placeholders.
- [ ] `/admin` is blocked for citizens (`403`) and shows citizen count, status counts, top 5 areas, and all requests.
- [ ] Status filter dropdown (`All`, `Pending`, `In Progress`, `Collected`) filters the table properly.
- [ ] `/admin/request/<id>/update` rejects invalid statuses and updates `status`, `admin_remark`, and `updated_at`.

## 5 Viva Questions & Short Answers
1. **Why do we use `?` placeholders in SQL queries instead of Python f-strings?**
   Placeholders separate SQL code from user data, preventing SQL injection attacks.
2. **Why do we run `PRAGMA foreign_keys = ON` in `get_db()`?**
   SQLite disables foreign key enforcement by default on new connections, so turning it on ensures `requests.user_id` must match an existing user.
3. **What does `sqlite3.Row` do?**
   It lets us access columns by name like `user["email"]` instead of numeric indexes like `user[2]`.
4. **How does the app avoid creating duplicate admin users on every restart?**
   `init_db()` runs a `SELECT` check first and only inserts `admin@wmts.com` if no admin exists yet.
5. **What does the `CHECK` constraint on `requests.status` enforce?**
   It guarantees at the database level that `status` can only be `'Pending'`, `'In Progress'`, or `'Collected'`.
