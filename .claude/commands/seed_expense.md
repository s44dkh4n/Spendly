---
description: Seed dummy expenses for a user in last N months.
argument-hint: <user_id> <count> <months> e.g. 1 5 4 
allowed-tools: Read, Bash(python3:*)
---

Seed dummy expenses into the project's SQLite database (`expenses` table).

## 1. Arguments

The user invoked this command with: `$ARGUMENTS`

Exactly 3 arguments are required:

1. **user_id**: integer id of an existing row in `users`.
2. **Number of expenses**: positive integer.
3. **months**: positive integer.

**If any of the 3 arguments is missing or unparseable, STOP. Do not touch the database.** Ask the user to provide all 3 arguments, with this example:

```
/seed_expense 1 5 3
```

## 2. Discover the schema (do not assume)

Locate the SQLite file (e.g. `spendly.db`; see `DB_PATH` in `database/db.py`). Then query `sqlite_master` for the `expenses` table definition, and check existing rows (`SELECT * FROM expenses LIMIT 5`, `SELECT DISTINCT category FROM expenses`) so seeded data matches existing conventions. At the time of writing the table is:

```sql
expenses (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id     INTEGER NOT NULL REFERENCES users(id),
  amount      REAL NOT NULL,
  category    TEXT NOT NULL,
  date        TEXT NOT NULL,        -- YYYY-MM-DD
  description TEXT,
  created_at  TEXT DEFAULT (datetime('now'))
)
```
Use the schema you actually find if it differs.

## 3. Validate

- Verify `user_id` exists: `SELECT 1 FROM users WHERE id = ?`. If not, report it and stop.
- Date range is the last N months up to today: from (today minus N months) through today, inclusive.

## 4. Generate and insert

Run a one-off Python script using the built-in `sqlite3` module (use parameterized queries, one transaction):

- For each of N expenses:
  - `date`: random date within the last N months up to today (inclusive), formatted `YYYY-MM-DD`.
  - `category`: random from the existing categories (Food, Transport, Bills, Health, Entertainment, Shopping, Other).
  - `amount`: realistic for the category, rounded to 2 decimals (e.g. Food 5-60, Transport 5-80, Bills 30-250, Health 10-150, Entertainment 10-100, Shopping 15-200, Other 5-80).
  - `description`: short realistic text matching the category (e.g. "Lunch at cafe", "Pharmacy", "Electricity bill").
- Let SQLite fill `id` and `created_at`.
- Commit, then close the connection.

## 5. Report

Print the inserted rows (id, user_id, amount, category, date, description) as a table, followed by a one-line summary: how many expenses were added, for which user, and the period covered (the last N months up to today, with the actual start and end dates).
