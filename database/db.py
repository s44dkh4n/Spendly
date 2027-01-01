"""SQLite helpers for Spendly."""

import os
import sqlite3
from datetime import date

from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "spendly.db"
)

CATEGORIES = [
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
]


def get_db():
    """Return a SQLite connection with row_factory = sqlite3.Row and
    foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables using CREATE TABLE IF NOT EXISTS."""
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT DEFAULT (datetime('now'))
            )
            """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL REFERENCES users(id),
                amount      REAL NOT NULL,
                category    TEXT NOT NULL,
                date        TEXT NOT NULL,
                description TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            )
            """)
        conn.commit()
    finally:
        conn.close()


def create_user(name, email, password):
    """Insert a new user and return its id, or None if the email is taken.

    Expects a trimmed name and a trimmed, lowercased email."""
    conn = get_db()
    try:
        existing = conn.execute(
            "SELECT id FROM users WHERE lower(email) = ?", (email,)
        ).fetchone()
        if existing:
            return None

        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        # Another request registered the same email after the check above.
        return None
    finally:
        conn.close()


def get_user_by_email(email):
    """Return the user row for a trimmed, lowercased email, or None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, name, email, password_hash FROM users "
            "WHERE lower(email) = ?",
            (email,),
        ).fetchone()
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Return the user row without the password hash, or None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()


def create_expense(user_id, amount, category, day, description):
    """Insert an expense and return its id. A blank description is stored as NULL.

    day is a YYYY-MM-DD string; the caller validates the values."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, day, description or None),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_expense(expense_id, user_id):
    """Return the expense row if it belongs to this user, otherwise None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, amount, category, date, description FROM expenses "
            "WHERE id = ? AND user_id = ?",
            (expense_id, user_id),
        ).fetchone()
    finally:
        conn.close()


def update_expense(expense_id, user_id, amount, category, day, description):
    """Update this user's expense. Return True if a row changed.

    A blank description is stored as NULL. The caller validates the values."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "UPDATE expenses SET amount = ?, category = ?, date = ?, description = ? "
            "WHERE id = ? AND user_id = ?",
            (amount, category, day, description or None, expense_id, user_id),
        )
        conn.commit()
        return cursor.rowcount == 1
    finally:
        conn.close()


def delete_expense(expense_id, user_id):
    """Delete this user's expense. Return True if a row was deleted."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "DELETE FROM expenses WHERE id = ? AND user_id = ?",
            (expense_id, user_id),
        )
        conn.commit()
        return cursor.rowcount == 1
    finally:
        conn.close()


def get_category_totals(user_id, start=None, end=None):
    """Return category, total and count rows, largest total first.

    start and end are inclusive YYYY-MM-DD strings; None leaves a side open."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT category, SUM(amount) AS total, COUNT(*) AS count "
            "FROM expenses WHERE user_id = :user_id "
            "AND (:start IS NULL OR date >= :start) "
            "AND (:end IS NULL OR date <= :end) "
            "GROUP BY category ORDER BY total DESC, category",
            {"user_id": user_id, "start": start, "end": end},
        ).fetchall()
    finally:
        conn.close()


def get_recent_expenses(user_id, limit=5, start=None, end=None):
    """Return the user's newest expenses, within start and end if given.

    A limit of None returns all of them."""
    if limit is None:
        limit = -1  # SQLite: a negative LIMIT returns every row
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, amount, category, date, description FROM expenses "
            "WHERE user_id = :user_id "
            "AND (:start IS NULL OR date >= :start) "
            "AND (:end IS NULL OR date <= :end) "
            "ORDER BY date DESC, id DESC LIMIT :limit",
            {"user_id": user_id, "start": start, "end": end, "limit": limit},
        ).fetchall()
    finally:
        conn.close()


def has_expenses(user_id):
    """Return True if the user has any expense, whatever its date."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT 1 FROM expenses WHERE user_id = ? LIMIT 1", (user_id,)
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def seed_db():
    """Insert sample data for development (only if no users exist)."""
    conn = get_db()
    try:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
            return

        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
        )
        user_id = cur.lastrowid

        today = date.today()
        samples = [
            (1, 12.50, "Food", "Lunch at cafe"),
            (3, 45.00, "Transport", "Monthly bus pass top-up"),
            (5, 120.00, "Bills", "Electricity bill"),
            (8, 35.75, "Health", "Pharmacy"),
            (12, 28.00, "Entertainment", "Movie tickets"),
            (15, 89.99, "Shopping", "New shoes"),
            (18, 15.00, "Other", "Gift card"),
            (22, 54.30, "Food", "Weekly groceries"),
        ]
        rows = [
            (user_id, amount, category, today.replace(day=day).isoformat(), desc)
            for day, amount, category, desc in samples
        ]
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        conn.commit()
    finally:
        conn.close()
