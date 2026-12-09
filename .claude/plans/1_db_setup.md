# Plan: Step 1 — SQLite DB setup (Spendly)

## Context
`database/db.py` has three stubs (`get_db`, `init_db`, `seed_db`) raising `NotImplementedError`. `app.py` already imports them (with a `# noqa` stub comment) but never calls them. Spec: `.claude/specs/1_db_setup.md`. This is the data-layer foundation for auth, profile and expense features. No new routes, packages or files.

## Changes

### 1. `database/db.py` (rewrite stubs)
Imports: `os`, `sqlite3`, `datetime.date`, `werkzeug.security.generate_password_hash`.

- `DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "spendly.db")` — project root, independent of CWD.
- `CATEGORIES = ["Food","Transport","Bills","Health","Entertainment","Shopping","Other"]` (fixed list, spec §10).
- `get_db()`: `sqlite3.connect(DB_PATH)`, `row_factory = sqlite3.Row`, `PRAGMA foreign_keys = ON`, return conn (pragma is per-connection, so set every time).
- `init_db()`: one connection, `executescript`/two `CREATE TABLE IF NOT EXISTS`:
  - `users(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT DEFAULT (datetime('now')))`
  - `expenses(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id), amount REAL NOT NULL, category TEXT NOT NULL, date TEXT NOT NULL, description TEXT, created_at TEXT DEFAULT (datetime('now')))`
  - commit; close in `try/finally`.
- `seed_db()`: `SELECT COUNT(*) FROM users`; if > 0 return. Else insert demo user (Demo User / demo@spendly.com / `generate_password_hash("demo123")`), grab `cursor.lastrowid`, then `executemany` 8 parameterized expense rows. Commit, close in `try/finally`.
  - Dates built from `date.today().replace(day=N).isoformat()` (YYYY-MM-DD), days spread e.g. 1,3,5,8,12,15,18,22 (all ≤28, valid in any month).
  - Categories: one each of the 7 + one extra (e.g. second Food) = 8 rows, floats like 12.50, 45.00, 120.00.
- All SQL uses `?` placeholders; no string formatting.

### 2. `app.py`
- Keep the existing import; drop the stale `# noqa ... stubs` comment (get_db unused still → keep `# noqa: F401` on the import or import only used names; spec says import all three, so keep noqa with updated comment).
- After `app = Flask(__name__)` add:
  ```python
  with app.app_context():
      init_db()
      seed_db()
  ```
  Runs at import time, so the DB exists before any route is hit (also under the debug reloader).

## Verification
1. Delete any existing `spendly.db`, run `python app.py` — starts without error; `spendly.db` appears in project root.
2. Run a short Python check (via `python -c`): tables exist (`sqlite_master`), 1 user with hash ≠ `demo123` and `check_password_hash` true, 8 expenses covering all 7 categories, dates match `YYYY-MM-DD` and current month.
3. Restart app / call `init_db(); seed_db()` again — counts remain 1 user / 8 expenses.
4. Constraint checks: inserting a duplicate email raises `IntegrityError`; inserting an expense with `user_id=999` raises `IntegrityError` (foreign keys on).
5. Load `/`, `/login`, `/register` in the test client — 200.

## Notes
- Add `spendly.db` to `.gitignore` if present/desired (not in spec; will mention, not change, unless asked).
- You asked for the plan at `spendly\.claude\plans\1_db_setup.md`; plan mode only permits this file, so I'll copy it there upon approval.
