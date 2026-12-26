"""Helpers shared by the test files."""

from database import db


def add_expense(user_id, amount, day, category="Food", description="Item"):
    conn = db.get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, day.isoformat(), description),
        )
        conn.commit()
    finally:
        conn.close()


def add_user(email="asha@example.com"):
    return db.create_user("Asha", email, "password123")


def sign_in(client, email="asha@example.com"):
    return client.post("/login", data={"email": email, "password": "password123"})
