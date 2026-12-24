"""Tests for Step 4, the profile page. They never touch spendly.db."""

import os
import tempfile
from datetime import date, timedelta

import pytest

from database import db

# Importing app creates and seeds the database, so redirect it first.
db.DB_PATH = os.path.join(tempfile.mkdtemp(), "import.db")

from app import app as flask_app, format_inr  # noqa: E402

TODAY = date.today()
LAST_YEAR = TODAY - timedelta(days=365)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


def add_user(email="asha@example.com"):
    return db.create_user("Asha", email, "password123")


def add_expense(user_id, amount, day, category="Food", description="Item"):
    conn = db.get_db()
    conn.execute(
        "INSERT INTO expenses (user_id, amount, category, date, description) "
        "VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, category, day.isoformat(), description),
    )
    conn.commit()
    conn.close()


def sign_in(client, email="asha@example.com"):
    return client.post("/login", data={"email": email, "password": "password123"})


def profile_html(client):
    response = client.get("/profile")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_signed_out_is_sent_to_login(client):
    response = client.get("/profile", follow_redirects=True)
    assert response.request.path == "/login"
    assert "Please sign in to view your profile." in response.get_data(as_text=True)


def test_sign_in_lands_on_profile(client):
    add_user()
    assert sign_in(client).headers["Location"] == "/profile"


def test_nav_link_only_when_signed_in(client):
    assert 'href="/profile"' not in client.get("/").get_data(as_text=True)
    add_user()
    sign_in(client)
    assert 'href="/profile"' in client.get("/").get_data(as_text=True)


def test_new_account_sees_empty_state(client):
    add_user()
    sign_in(client)
    html = profile_html(client)
    assert "No expenses yet" in html
    assert "stat-card" not in html
    assert "asha@example.com" in html
    assert "Member since" in html


def test_totals_cover_all_time(client):
    user_id = add_user()
    add_expense(user_id, 100, TODAY)
    add_expense(user_id, 300, LAST_YEAR, "Bills")
    sign_in(client)
    html = profile_html(client)
    assert '<p class="stat-value">₹400</p>' in html
    assert '<p class="stat-value">2</p>' in html
    assert '<p class="stat-value">Bills</p>' in html  # top category
    by_category = html[html.index('class="cat-list"'):]
    assert by_category.index("Bills") < by_category.index("Food")
    assert "width: 100.0%" in by_category and "width: 33.3" in by_category


def test_recent_is_eight_newest(client):
    user_id = add_user()
    for n in range(10):
        add_expense(user_id, 10, TODAY - timedelta(days=n), description=f"item-{n}")
    sign_in(client)
    html = profile_html(client)
    positions = [html.index(f"item-{n}<") for n in range(8)]
    assert positions == sorted(positions)
    assert "item-8" not in html and "item-9" not in html


def test_zero_amounts_do_not_crash(client):
    user_id = add_user()
    add_expense(user_id, 0, TODAY)
    sign_in(client)
    assert "width: 0%" in profile_html(client)


def test_users_do_not_see_each_others_expenses(client):
    add_user()
    other = add_user("ravi@example.com")
    add_expense(other, 999, TODAY, description="ravi-secret")
    sign_in(client)
    html = profile_html(client)
    assert "ravi-secret" not in html and "999" not in html


def test_missing_description_and_unknown_category(client):
    user_id = add_user()
    add_expense(user_id, 20, TODAY, "Travel", None)
    sign_in(client)
    html = profile_html(client)
    assert "None" not in html
    assert "cat-other" in html and "Travel" in html


def test_deleted_user_session(client):
    user_id = add_user()
    sign_in(client)
    conn = db.get_db()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
    with client.session_transaction() as session:
        assert "user_id" not in session


@pytest.mark.parametrize(
    "amount, expected",
    [
        (0, "₹0"),
        (999, "₹999"),
        (1000, "₹1,000"),
        (124500, "₹1,24,500"),
        (12.5, "₹12.50"),
        (10000000, "₹1,00,00,000"),
    ],
)
def test_inr(amount, expected):
    assert format_inr(amount) == expected
