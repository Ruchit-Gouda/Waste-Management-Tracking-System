# Member 1: Team Lead & Authentication

## Role
You are the Team Lead and Authentication owner for the Waste Management Tracking System. You set up the base Flask project, configure the secret key and dependencies, build user registration, login, logout, and access-control decorators (`login_required` and `admin_required`), and act as the single person who reviews and merges everyone else's finished code into the main project files.

## What to Learn First
- Python basics (functions, dictionaries, `if`/`else`, imports)
- Flask basics (creating a `Flask` app, `@app.route`, `request.form`, `redirect`, `url_for`)
- Flask sessions and flash messages (`session`, `flash`)
- Password hashing (`werkzeug.security.generate_password_hash` and `check_password_hash`)
- Python decorators (`functools.wraps`)

## Step-by-Step Task List
1. **Set up the project structure:** Create `requirements.txt` listing `Flask` and `Werkzeug`, create `app.py` with `SECRET_KEY` at the top, and create the empty `templates/` and `static/` folders so the team has a working starting point.
2. **Create the home and tips routes:** Add the `/` route that renders `index.html` and the `/tips` route that renders `tips.html`.
3. **Write `login_required`:** Create a decorator that checks if `"user_id"` is in `session`. If not, flash a warning message and redirect the visitor to `/login`.
4. **Write `admin_required`:** Create a decorator that checks if `"user_id"` is in `session` (redirect to `/login` if missing) and checks if `session.get("role") == "admin"` (return HTTP `403` using `abort(403)` if not).
5. **Build `/register`:** On `POST`, read `name`, `email`, and `password` from `request.form`. Reject empty fields, reject passwords shorter than 6 characters, and reject duplicate emails. Hash the password with `generate_password_hash` and save the new citizen into the `users` table.
6. **Build `/login`:** On `POST`, look up the user by email, verify the password with `check_password_hash`, and save `user_id`, `name`, and `role` inside `session`. Send admins to `/admin` and citizens to `/dashboard`.
7. **Build `/logout`:** Clear `session` with `session.clear()`, show a flash message, and redirect to `/`.
8. **Review and merge team work:** As Members 2, 3, and 4 finish their code in `my_work/`, review their code, copy it into the main `app.py`, `templates/`, and `static/style.css`, and ask Member 5 to run `test_app.py` after each merge.

## Files in the Main Project That Belong to You
- `app.py` (app setup, `SECRET_KEY`, `login_required`, `admin_required`, `/`, `/tips`, `/register`, `/login`, `/logout`, `app.run`)
- `requirements.txt`
- Final integration/merging of `app.py`, `templates/`, and `static/`

## What to Hand to Other Members and When
- **At the very start (Day 1):** Hand the starter `app.py` and `requirements.txt` to Member 2 so they can add the SQLite tables, and share the route names (`index`, `login`, `register`, `logout`, `tips`) with Member 4 so navigation links work.
- **After auth is ready:** Tell Member 2 and Member 3 that `login_required`, `admin_required`, and `session["user_id"]` / `session["role"]` are ready to use in their routes.
- **After every merge:** Hand the updated main project to Member 5 to run the automated and manual tests.

## You Are Done When
- [ ] Running `python app.py` starts Flask without errors.
- [ ] Registering a new user hashes their password and rejects duplicate emails or passwords under 6 characters.
- [ ] Logging in sets `session["user_id"]`, `session["name"]`, and `session["role"]`.
- [ ] Citizens redirect to `/dashboard` on login, and admins redirect to `/admin`.
- [ ] `@login_required` redirects visitors to `/login`, and `@admin_required` blocks citizens with `403`.
- [ ] Logging out clears the session.
- [ ] All team members' code is merged cleanly and all 15 tests in `test_app.py` pass.

## 5 Viva Questions & Short Answers
1. **Why do we hash passwords instead of storing plain text?**
   If the database is leaked, attackers cannot read the original passwords because hashing is one-way.
2. **What is stored in the Flask `session` and how is it protected?**
   We store `user_id`, `name`, and `role`. Flask signs the session cookie using `SECRET_KEY` so users cannot tamper with it.
3. **What does `@functools.wraps(view)` do inside a decorator?**
   It preserves the original function's name and metadata so Flask's routing and `url_for()` continue to work properly.
4. **What is the difference between `401`/`login_required` redirect and `403` in `admin_required`?**
   `login_required` sends unauthenticated visitors to `/login`, while `admin_required` returns `403 Forbidden` because the user is logged in but lacks admin permission.
5. **Why should only one person (Member 1) merge edits into the main `app.py`?**
   It prevents team members from accidentally overwriting each other's code or breaking shared routes.
