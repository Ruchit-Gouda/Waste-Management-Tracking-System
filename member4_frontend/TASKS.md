# Member 4: Frontend Templates & Styling

## Role
You are the Frontend owner for the Waste Management Tracking System. You build all HTML pages using Jinja2 templates extending `base.html` and style the entire application in `static/style.css` with a responsive green theme, status badges, a 3-step progress bar, flash messages, and the recycling tips page.

## What to Learn First
- HTML5 basics (semantic tags, forms, `<select>`, `<textarea>`, `<table>`)
- Jinja2 templating (`{% extends "base.html" %}`, `{% block content %}`, `{% for %}`, `{% if %}`, `{{ url_for(...) }}`)
- CSS basics (Flexbox, CSS Grid, colors, borders, rounded corners, hover states)
- Responsive design with CSS `@media` queries for phone screens

## Step-by-Step Task List
1. **Build `templates/base.html`:** Add the `<head>` linking `static/style.css` via `url_for('static', filename='style.css')`, a green top navbar (`Home`, `Recycling Tips`, and conditional `Dashboard`, `New Request`, `Admin Panel`, `Logout` vs `Login`, `Register`), flash message display (`get_flashed_messages(with_categories=true)`), and `{% block content %}{% endblock %}`.
2. **Build `templates/index.html` and `templates/tips.html`:** Create the welcome home page and the 4-card `/tips` page (Green Bin for wet waste, Blue Bin for dry waste, Red Bin for hazardous waste, and E-Waste).
3. **Build `templates/register.html` and `templates/login.html`:** Create clean auth forms with `method="post"` and links between login and register.
4. **Build `templates/dashboard.html` and `templates/request_new.html`:** Show the 3 status count cards, the user's request table (with a friendly empty-state box when empty), and the new request form with all 7 waste type options.
5. **Build `templates/request_detail.html`:** Show all request fields, the admin remark, the 3-step progress bar (`Pending`, `In Progress`, `Collected`) highlighting steps green up to `current_step_index`, and the `Pending`-only Cancel button.
6. **Build `templates/admin.html`:** Show 4 stat cards (citizens + 3 statuses), the top 5 areas list, the status filter dropdown, and the requests table with an inline `POST` form (status dropdown, remark box, Save button) in each row.
7. **Style everything in `static/style.css`:** Apply the green theme, light background, white rounded cards, distinct flash colors (`success`, `error`, `warning`, `info`), colored status badges (`Pending` orange, `In Progress` blue, `Collected` green), green progress steps, and phone-screen `@media` rules.

## Files in the Main Project That Belong to You
- `templates/base.html`
- `templates/index.html`
- `templates/login.html`
- `templates/register.html`
- `templates/dashboard.html`
- `templates/request_new.html`
- `templates/request_detail.html`
- `templates/admin.html`
- `templates/tips.html`
- `static/style.css`

## What to Hand to Other Members and When
- **First:** Confirm route names and template variables with Members 1, 2, and 3 before finalizing forms and links.
- **When complete:** Hand all finished `.html` files and `style.css` from `my_work/` to Member 1 to place into `templates/` and `static/`, then notify Member 5 for browser and mobile responsiveness testing.

## You Are Done When
- [ ] Every template extends `base.html`.
- [ ] The navbar includes `Recycling Tips` and shows role-appropriate links.
- [ ] Flash messages appear in different colors for `success`, `error`, `warning`, and `info`.
- [ ] Status badges show orange for `Pending`, blue for `In Progress`, and green for `Collected`.
- [ ] The 3-step progress bar highlights steps green up to the current status.
- [ ] Empty tables show a friendly message, and layouts stack cleanly on phone screens.

## 5 Viva Questions & Short Answers
1. **Why do we use `{% extends "base.html" %}` in every template?**
   It avoids repeating the header, navbar, CSS link, and flash message code in every HTML file.
2. **Why should links and form actions use `{{ url_for('route_name') }}` instead of hardcoded URLs?**
   `url_for()` automatically generates the correct URL from the Flask route function name, even if the path changes later.
3. **How does `get_flashed_messages(with_categories=true)` help styling?**
   It gives both the category (`success`, `error`, `warning`, `info`) and text so CSS can color each alert differently.
4. **How do CSS `@media (max-width: 640px)` rules make the site work on phones?**
   They switch multi-column grids and horizontal navbars into single-column layouts on narrow screens.
5. **Why is `.table-wrap` given `overflow-x: auto`?**
   Wide tables can scroll horizontally inside their container on small phones without breaking the whole page width.
