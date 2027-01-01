"""CSRF protection: every POST form carries the session's token."""

from datetime import date

import pytest

from database import db
from tests.helpers import add_expense
from tests.html_page import parse

DAY = date(2024, 3, 10)


@pytest.fixture(autouse=True)
def csrf_on(app, monkeypatch):
    monkeypatch.setitem(app.config, "CSRF_ENABLED", True)


def token_in(client, path):
    page = parse(client.get(path).get_data(as_text=True))
    fields = [
        n for n in page.find_all("input") if n.attrs.get("name") == "csrf_token"
    ]
    assert fields, f"No token on {path}"
    return fields[0].attrs["value"]


def signed_in(client):
    response = client.post(
        "/login",
        data={
            "email": "asha@example.com",
            "password": "password123",
            "csrf_token": token_in(client, "/login"),
        },
    )
    assert response.status_code == 302
    return client


def expense_count():
    conn = db.get_db()
    try:
        return conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    finally:
        conn.close()


@pytest.mark.parametrize("path", ["/login", "/register", "/expenses/add"])
@pytest.mark.parametrize("data", [{}, {"csrf_token": "wrong"}, {"csrf_token": "\u00e9"}])
def test_post_without_the_right_token_is_400(client, path, data):
    client.get("/register")  # the session now holds a token
    assert client.post(path, data=data).status_code == 400


def test_delete_needs_the_token(client, user_id):
    add_expense(user_id, 45.0, DAY)
    signed_in(client)
    assert client.post("/expenses/1/delete").status_code == 400
    assert expense_count() == 1
    token = token_in(client, "/profile")
    response = client.post("/expenses/1/delete", data={"csrf_token": token})
    assert response.status_code == 302
    assert expense_count() == 0


@pytest.mark.parametrize("path", ["/expenses/add", "/expenses/1/edit"])
def test_expense_forms_carry_the_token(client, user_id, path):
    add_expense(user_id, 45.0, DAY)
    signed_in(client)
    assert token_in(client, path)


def test_wrong_method_and_unknown_url_are_unchanged(client):
    assert client.post("/nowhere").status_code == 404
    assert client.post("/terms").status_code == 405
