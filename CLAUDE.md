# CLAUDE.md

## Project overview

Spendly is a lightweight personal expense tracker built with Flask and SQLite.

---

## Architecture
```
spendly/
├── app.py              # All routes — single file, no blueprints
├── database/
│   └── db.py           # SQLite helpers: get_db(), init_db(), seed_db()
├── templates/
│   ├── base.html       # Shared layout — all templates must extend this
│   └── *.html          # One template per page
├── static/
│   ├── css/
│   │   ├── tokens.css      # Colour, type and spacing variables (the only colour values)
│   │   ├── style.css       # Global styles
│   │   └── landing.css     # Landing-page-only styles
│   └── js/
│       └── main.js         # Vanilla JS only
└── requirements.txt
```

**Where things belong:**
- New routes → `app.py` only, no blueprints
- DB logic → `database/db.py` only, never inline in routes
- New pages → new `.html` file extending `base.html`
- Page-specific styles → new `.css` file, not inline `<style>` tags

---

## Code style

- Python: PEP 8, snake_case for all variables and functions
- Templates: Jinja2 with `url_for()` for every internal link — never hardcode URLs
- Route functions: one responsibility only — fetch data, render template, done
- DB queries: always use parameterized queries (`?` placeholders) — never f-strings in SQL
- Error handling: use `abort()` for HTTP errors, not bare `return "error string"`

---

## Tech constraints

- **Flask only** — no FastAPI, no Django, no other web frameworks
- **SQLite only** — no PostgreSQL, no SQLAlchemy ORM, no external DB
- **Vanilla JS only** — no React, no jQuery, no npm packages
- **No new pip packages** — work within `requirements.txt` as-is unless explicitly told otherwise
- Python 3.10+ assumed — f-strings and `match` statements are fine

---

## Subagent Policy
- Always use a builtin explore subagent for codebase exploration 
  before implementing any new feature
- Always use a subagent to verify test results 
  after any implementation
- When asked to plan, delegate codebase research 
  to a subagent before presenting the plan
- always use a builtin plan subagent in plan mode

---

## Commands
```bash
# Setup
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run dev server (port 5001)
python app.py
# FLASK_DEBUG=1 turns on the debugger and reloader; set SECRET_KEY to stay signed in across restarts

# Run all tests
pytest

# Run a specific test file
pytest tests/test_foo.py

# Run a specific test by name
pytest -k "test_name"

# Run tests with output visible
pytest -s
```

---

## Implemented vs stub routes

| Route | Status |
|---|---|
| `GET /` | Implemented — renders `landing.html` |
| `GET /register` | Implemented — renders `register.html` |
| `POST /register` | Implemented — creates the user, redirects to `/login` |
| `GET /login` | Implemented — renders `login.html` |
| `POST /login` | Implemented — signs the user in, redirects to `/profile` |
| `GET /logout` | Implemented — signs the user out, redirects to `/login` |
| `GET /profile` | Implemented — renders `profile.html` for the signed-in user; optional `from` / `to` date filter and `show` (3, 5, 10 or all; default 10) |
| `GET /analytics` | Implemented — renders the "coming soon" `analytics.html` for the signed-in user |
| `GET /expenses/add` | Implemented — renders `add_expense.html` for the signed-in user |
| `POST /expenses/add` | Implemented — saves the expense, redirects to `/profile` |
| `GET /expenses/<id>/edit` | Implemented — renders `edit_expense.html` for the expense's owner |
| `POST /expenses/<id>/edit` | Implemented — updates the expense, redirects to `/profile` |
| `GET /expenses/<id>/delete` | Stub — Step 8 |

**Do not implement a stub route unless the active task explicitly targets that step.**

---

## Deferred until all features are built

- **CSRF protection** — no form has a CSRF token yet. Once the remaining roadmap steps are done, add it to every form at once, as its own task (no new packages). Until then, `SESSION_COOKIE_SAMESITE = "Lax"` is the only protection. Delete must still be POST only when Step 8 is built.

---

## Warnings and things to avoid

- **Never use raw string returns for stub routes** once a step is implemented — always render a template
- **Never hardcode URLs** in templates — always use `url_for()`
- **Never put DB logic in route functions** — it belongs in `database/db.py`
- **Never install new packages** mid-feature without flagging it — keep `requirements.txt` in sync
- **Never use JS frameworks** — the frontend is intentionally vanilla
- **Check `database/db.py` before relying on a helper** — do not assume one exists until the step that implements it
- **FK enforcement is manual** — SQLite foreign keys are off by default; `get_db()` must run `PRAGMA foreign_keys = ON` on every connection
- The app runs on **port 5001**, not the Flask default 5000 — don't change this.