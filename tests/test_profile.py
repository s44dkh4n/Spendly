"""Tests for Step 4, the profile page. They never touch spendly.db."""

from datetime import date, timedelta

import pytest

from app import format_inr
from database import db
from tests.helpers import add_expense, add_user, sign_in

TODAY = date.today()
LAST_YEAR = TODAY - timedelta(days=365)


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


def test_recent_is_ten_newest_by_default(client):
    user_id = add_user()
    for n in range(12):
        add_expense(user_id, 10, TODAY - timedelta(days=n), description=f"item-{n}")
    sign_in(client)
    html = profile_html(client)
    positions = [html.index(f"item-{n}<") for n in range(10)]
    assert positions == sorted(positions)
    assert "item-10<" not in html and "item-11<" not in html


@pytest.mark.parametrize(
    "query, shown",
    [("?show=3", 3), ("?show=5", 5), ("?show=10", 10), ("?show=all", 12),
     ("?show=7", 10), ("?show=-1", 10)],
)
def test_show_sets_how_many_are_listed(client, query, shown):
    user_id = add_user()
    for n in range(12):
        add_expense(user_id, 10, TODAY - timedelta(days=n), description=f"item-{n}")
    sign_in(client)
    html = client.get(f"/profile{query}").get_data(as_text=True)
    assert [n for n in range(12) if f"item-{n}<" in html] == list(range(shown))
    assert '<p class="stat-value">12</p>' in html  # totals ignore the choice


def test_show_and_date_filter_keep_each_other(client):
    user_id = add_user()
    add_expense(user_id, 10, TODAY)
    sign_in(client)
    day = TODAY.isoformat()
    html = client.get(f"/profile?from={day}&to={day}&show=3").get_data(as_text=True)
    assert f'href="/profile?from={day}&amp;to={day}&amp;show=5"' in html
    assert '<input type="hidden" name="show" value="3">' in html
    assert 'href="/profile?show=3"' in html  # "All time" keeps the choice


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
