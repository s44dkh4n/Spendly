"""Tests for Step 4, the profile page. They never touch spendly.db."""

import os
import tempfile
from datetime import date, timedelta

import pytest

from database import db

# Importing app creates and seeds the database, so redirect it first.
db.DB_PATH = os.path.join(tempfile.mkdtemp(), "import.db")

from app import app as flask_app, format_inr  # noqa: E402

THIS_MONTH = date.today().replace(day=1)
LAST_MONTH = THIS_MONTH - timedelta(days=1)
NEXT_MONTH = (THIS_MONTH + timedelta(days=32)).replace(day=1)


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
    assert "note-panel" not in html
    assert "asha@example.com" in html
    assert "Member since" in html


def test_month_total_excludes_other_months(client):
    user_id = add_user()
    add_expense(user_id, 100, THIS_MONTH)
    add_expense(user_id, 300, THIS_MONTH, "Bills")
    add_expense(user_id, 5000, LAST_MONTH)
    add_expense(user_id, 7000, NEXT_MONTH)
    sign_in(client)
    html = profile_html(client)
    assert ">₹400</p>" in html
    assert "2 expenses" in html
    assert "75%" in html and "25%" in html
    # Legend is largest first; the strip follows the category order.
    legend = html[html.index('class="legend"'):html.index('class="ledger"')]
    assert legend.index("Bills") < legend.index("Food")
    assert html.index('class="cat-food"') < html.index('class="cat-bills"')


def test_only_older_expenses(client):
    user_id = add_user()
    add_expense(user_id, 50, LAST_MONTH, description="Old lunch")
    sign_in(client)
    html = profile_html(client)
    assert "Nothing spent this month" in html
    assert "note-panel" not in html
    assert "Old lunch" in html


def test_recent_is_five_newest(client):
    user_id = add_user()
    for n in range(7):
        add_expense(user_id, 10, LAST_MONTH - timedelta(days=n), description=f"item-{n}")
    sign_in(client)
    html = profile_html(client)
    positions = [html.index(f"item-{n}") for n in range(5)]
    assert positions == sorted(positions)
    assert "item-5" not in html and "item-6" not in html


def test_users_do_not_see_each_others_expenses(client):
    add_user()
    other = add_user("ravi@example.com")
    add_expense(other, 999, THIS_MONTH, description="ravi-secret")
    sign_in(client)
    html = profile_html(client)
    assert "ravi-secret" not in html and "999" not in html


def test_missing_description_and_unknown_category(client):
    user_id = add_user()
    add_expense(user_id, 20, THIS_MONTH, "Travel", None)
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
