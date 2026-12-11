# Team Collaboration Guide — Waste Management Tracking System

Welcome to the Waste Management Tracking System team! This guide explains who owns which files, the order we build in, and how we combine everyone's work without breaking the main project.

## Golden Rule (Important!)

**ONLY Member 1 (Team Lead) edits the main `app.py`, `templates/`, and `static/` files.**

- Members 2, 3, 4, and 5 must **NOT** edit the main `app.py`, `templates/`, `static/`, `test_app.py`, or `README.md` directly unless Member 1 asks them to merge.
- Write your practice/draft code inside your own `my_work/` folder.
- Use your `reference/` folder only to read and study how your code fits into the project.
- When your feature or file is finished and checked, send it to **Member 1** so Member 1 can review and merge it into the main project.

## Member Ownership Table

| Member | Role | Member Folder | Owned Main Project Files / Sections |
| :--- | :--- | :--- | :--- |
| **Member 1** | Team Lead & Authentication | `member1_lead_auth/` | `requirements.txt`, `app.py` (`SECRET_KEY`, `login_required`, `admin_required`, `/`, `/tips`, `/register`, `/login`, `/logout`), final merges |
| **Member 2** | Database & Admin Panel | `member2_database_admin/` | `app.py` (`get_db`, `close_db`, `init_db`, `/admin`, `/admin/request/<id>/update`) |
| **Member 3** | Citizen Request Features | `member3_citizen_requests/` | `app.py` (`WASTE_TYPES`, `STATUS_STEPS`, `/dashboard`, `/request/new`, `/request/<id>`, `/request/<id>/cancel`) |
| **Member 4** | Frontend & Styling | `member4_frontend/` | All HTML files in `templates/` and `static/style.css` |
| **Member 5** | Testing & Documentation | `member5_testing_docs/` | `test_app.py`, `README.md`, screenshots, report, user manual, viva slides, manual browser testing |

## Recommended Order of Work

1. **Step 1 — Project Setup (Member 1):** Set up the project folder, `requirements.txt`, `app.py` starter, and `SECRET_KEY`.
2. **Step 2 — Database Schema (Member 2):** Add `get_db()`, `close_db()`, and `init_db()` (`users` and `requests` tables + default admin seed). Hand table details to Members 1 and 3.
3. **Step 3 — Authentication (Member 1):** Build `/register`, `/login`, `/logout`, `login_required`, and `admin_required`. Notify Members 2 and 3 when decorators and `session` keys (`user_id`, `name`, `role`) are ready.
4. **Step 4 — Citizen & Admin Routes (Members 2 & 3 in parallel):**
   - **Member 2** builds `/admin` and `/admin/request/<id>/update`.
   - **Member 3** builds `/dashboard`, `/request/new`, `/request/<id>`, and `/request/<id>/cancel`.
   - Send finished code to Member 1 to merge into `app.py`, and share template variable names with Member 4.
5. **Step 5 — Templates & CSS (Member 4):** Build all templates extending `base.html` and style the site in `static/style.css`. Send finished files to Member 1 to place in `templates/` and `static/`.
6. **Step 6 — Testing & Docs (Member 5):** Run `python -m unittest -v test_app.py` (all 15 tests must pass), perform manual desktop & mobile browser testing, and finalize `README.md`, screenshots, report, user manual, and viva slides.
7. **Step 7 — Final Zip (Member 1):** Confirm all 15 tests pass, then run `python make_zip.py` to generate `../Waste_Management_Tracker.zip` for sharing.
