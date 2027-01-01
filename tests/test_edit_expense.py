"""Edit expense (Step 7), written from .claude/specs/07-edit-expense.md."""

from datetime import date, timedelta

import pytest

from database import db
from tests.helpers import add_expense, add_user

DAY = date(2024, 3, 10)
VALID = {
    "amount": "99.50",
    "category": "Bills",
    "date": "2024-03-01",
    "description": "Water bill",
}


def rows():
    conn = db.get_db()
    try:
        return [dict(row) for row in conn.execute("SELECT * FROM expenses ORDER BY id")]
    finally:
        conn.close()


def make_expense(owner, description="Lunch", amount=45.0):
    add_expense(owner, amount, DAY, "Food", description)
    return rows()[-1]["id"]


def url(expense_id):
    return f"/expenses/{expense_id}/edit"


@pytest.fixture
def expense_id(user_id):
    return make_expense(user_id)


@pytest.mark.parametrize("method", ["get", "post"])
def test_signed_out_redirects_and_changes_nothing(client, expense_id, method):
    before = rows()
    response = getattr(client, method)(url(expense_id), data=VALID)
    assert response.status_code == 302
    assert response.location.endswith("/login")
    assert rows() == before


@pytest.mark.parametrize("method", ["get", "post"])
def test_missing_expense_is_404(auth_client, method):
    assert getattr(auth_client, method)(url(9999), data=VALID).status_code == 404
    assert rows() == []


@pytest.mark.parametrize("method", ["get", "post"])
def test_other_users_expense_is_404_and_unchanged(auth_client, method):
    other = make_expense(add_user("ravi@example.com"), "Private")
    before = rows()
    response = getattr(auth_client, method)(url(other), data=VALID)
    assert response.status_code == 404
    assert "Private" not in response.get_data(as_text=True)
    assert rows() == before


@pytest.mark.parametrize("method", ["get", "post"])
def test_id_too_large_for_sqlite_is_404(auth_client, method):
    assert getattr(auth_client, method)(url(2**63), data=VALID).status_code == 404


def test_form_shows_saved_values(auth_client, expense_id):
    html = auth_client.get(url(expense_id)).get_data(as_text=True)
    assert "Edit expense" in html and "Save changes" in html
    assert f'action="{url(expense_id)}"' in html
    assert 'value="45.00"' in html
    assert 'value="Food" required checked' in html
    assert 'value="2024-03-10"' in html
    assert 'value="Lunch"' in html


def test_null_description_is_an_empty_field(auth_client, user_id):
    expense = make_expense(user_id, None)
    html = auth_client.get(url(expense)).get_data(as_text=True)
    assert 'name="description" value=""' in html


def test_valid_save_updates_the_same_row(auth_client, expense_id):
    before = rows()[0]
    response = auth_client.post(url(expense_id), data=VALID, follow_redirects=True)
    assert response.request.path == "/profile"
    assert response.request.query_string == b""
    html = response.get_data(as_text=True)
    assert "Expense updated." in html
    assert "Water bill" in html and "₹99.50" in html and "Lunch" not in html
    assert rows() == [
        {
            **before,
            "amount": 99.5,
            "category": "Bills",
            "date": "2024-03-01",
            "description": "Water bill",
        }
    ]


def test_clearing_the_description_stores_null(auth_client, expense_id):
    response = auth_client.post(url(expense_id), data={**VALID, "description": "  "})
    assert response.status_code == 302
    assert rows()[0]["description"] is None


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("amount", "nan", "Enter an amount."),
        ("amount", "0", "Enter an amount of at least"),
        ("amount", "1.005", "no more than 2 decimal places"),
        ("amount", "10000001", "Amount cannot be more than"),
        ("category", "Travel", "Choose a category."),
        ("date", "2024-02-30", "Enter a valid date."),
        (
            "date",
            (date.today() + timedelta(days=1)).isoformat(),
            "Date cannot be in the future.",
        ),
        ("description", "x" * 201, "Description cannot be longer than 200"),
    ],
)
def test_invalid_input_keeps_values_and_saves_nothing(
    auth_client, expense_id, field, value, message
):
    before = rows()
    data = {**VALID, field: value}
    response = auth_client.post(url(expense_id), data=data)
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert message in html
    if field != "description":
        assert 'value="Water bill"' in html
    assert rows() == before


def test_profile_links_each_listed_expense(auth_client, user_id):
    ids = [make_expense(user_id, f"Item {n}") for n in range(2)]
    html = auth_client.get("/profile").get_data(as_text=True)
    for n, expense in enumerate(ids):
        assert f'href="{url(expense)}"' in html
        assert f'aria-label="Edit Item {n}, ₹45, 10 Mar 2024"' in html
