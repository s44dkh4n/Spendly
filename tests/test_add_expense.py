"""Tests for spec 06, adding an expense. They never touch spendly.db."""

from datetime import date, timedelta

import pytest
from flask import message_flashed

import app as app_module
from database import db
from tests.helpers import add_expense
from tests.html_page import parse

URL = "/expenses/add"

# A fixed day that is not the real one, so the app has to use its own `date`.
TODAY = date(2024, 3, 15)
TOMORROW = TODAY + timedelta(days=1)

SEVEN_CATEGORIES = [
    "Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other",
]

NO_AMOUNT = "Enter an amount."
BAD_AMOUNT = (
    "Enter an amount of at least ₹0.01, with no more than 2 decimal places."
)
TOO_MUCH = "Amount cannot be more than ₹1,00,00,000."
NO_CATEGORY = "Choose a category."
BAD_DATE = "Enter a valid date."
FUTURE_DATE = "Date cannot be in the future."
TOO_LONG = "Description cannot be longer than 200 characters."

VALID = {
    "amount": "250.50",
    "category": "Transport",
    "date": "2024-03-10",
    "description": "Cab home",
}


class FrozenDate(date):
    @classmethod
    def today(cls):
        return TODAY


@pytest.fixture(autouse=True)
def frozen_today(monkeypatch):
    monkeypatch.setattr(app_module, "date", FrozenDate)


@pytest.fixture
def flashes(app):
    """(category, message) pairs flashed during the test."""
    recorded = []

    def record(sender, message, category, **extra):
        recorded.append((category, message))

    with message_flashed.connected_to(record, app):
        yield recorded


def saved():
    """Every stored expense, whoever owns it."""
    conn = db.get_db()
    try:
        return [
            dict(row) for row in conn.execute(
                "SELECT user_id, amount, category, date, description "
                "FROM expenses ORDER BY id"
            )
        ]
    finally:
        conn.close()


def delete_user(user_id):
    conn = db.get_db()
    try:
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()


def form_data(**changes):
    """VALID with changes applied. A value of None leaves the field out."""
    data = {**VALID, **changes}
    return {key: value for key, value in data.items() if value is not None}


def named(root, name):
    return [
        n for n in root.find_all("input") if n.attrs.get("name") == name
    ]


def field(root, name):
    found = named(root, name)
    assert len(found) == 1, f"Expected one '{name}' input, got {len(found)}"
    return found[0]


def links(root, text):
    return [a.attrs.get("href") for a in root.find_all("a") if a.text() == text]


# ------------------------------------------------------------------------ Auth

@pytest.mark.parametrize("method", ["get", "post"])
class TestAuth:
    def test_signed_out_redirects_to_login_and_saves_nothing(
        self, client, user_id, method
    ):
        data = {**VALID, "user_id": user_id} if method == "post" else None

        response = client.open(URL, method=method.upper(), data=data)

        assert response.status_code == 302
        assert response.headers["Location"] == "/login"
        assert saved() == []

    def test_deleted_user_redirects_to_login_and_saves_nothing(
        self, auth_client, user_id, method
    ):
        delete_user(user_id)
        data = VALID if method == "post" else None

        response = auth_client.open(URL, method=method.upper(), data=data)

        assert response.status_code == 302
        assert response.headers["Location"] == "/login"
        assert saved() == []
        with auth_client.session_transaction() as session:
            assert "user_id" not in session


# ------------------------------------------------------------------------ Form

class TestForm:
    @pytest.fixture
    def page(self, auth_client):
        response = auth_client.get(URL)
        assert response.status_code == 200
        return parse(response.get_data(as_text=True))

    def test_form_posts_to_add_expense(self, page):
        forms = page.find_all("form")

        assert len(forms) == 1
        assert forms[0].attrs.get("method", "").lower() == "post"
        assert forms[0].attrs.get("action") == URL
        assert [b.text() for b in forms[0].find_all("button")] == [
            "Save expense"
        ]
        assert links(forms[0], "Cancel") == ["/profile"]

    def test_fields_appear_in_spec_order(self, page):
        names = [n.attrs.get("name") for n in page.find_all("input")]

        assert names == ["amount"] + ["category"] * 7 + ["date", "description"]

    def test_amount_field(self, page):
        amount = field(page, "amount")

        expected = {
            "type": "number", "step": "0.01", "min": "0.01",
            "inputmode": "decimal",
        }
        assert {k: amount.attrs.get(k) for k in expected} == expected
        assert "autofocus" in amount.attrs
        assert not amount.attrs.get("value")
        wrapper = page.find_all(cls="field-amount")
        assert len(wrapper) == 1 and amount in list(wrapper[0].walk())
        assert "₹" in wrapper[0].text()

    def test_all_seven_categories_are_unchecked_radio_chips(self, page):
        radios = named(page, "category")

        assert [r.attrs.get("value") for r in radios] == SEVEN_CATEGORIES
        assert all(r.attrs.get("type") == "radio" for r in radios)
        assert not any("checked" in r.attrs for r in radios)
        chips = page.find_all(cls="chip")
        assert [c.text() for c in chips] == SEVEN_CATEGORIES

    def test_date_defaults_to_today_and_cannot_be_later(self, page):
        day = field(page, "date")

        assert day.attrs.get("type") == "date"
        assert day.attrs.get("value") == TODAY.isoformat()
        assert day.attrs.get("max") == TODAY.isoformat()

    def test_description_is_labelled_optional_and_limited(self, page):
        description = field(page, "description")

        assert description.attrs.get("maxlength") == "200"
        assert "required" not in description.attrs
        labels = [
            n.text() for n in page.find_all("label")
            if n.attrs.get("for") == description.attrs.get("id")
        ]
        assert len(labels) == 1 and "optional" in labels[0].lower()

    def test_viewing_and_cancelling_save_nothing(self, auth_client, page):
        response = auth_client.get(links(page, "Cancel")[0])

        assert response.status_code == 200
        assert saved() == []


# ------------------------------------------------------------------------ Save

class TestSave:
    def test_valid_expense_is_saved_and_shown_on_profile(
        self, auth_client, user_id, flashes
    ):
        response = auth_client.post(URL, data=VALID)

        assert response.status_code == 302
        assert response.headers["Location"] == "/profile", "No date filter"
        assert flashes == [("success", "Expense saved.")]
        assert saved() == [{
            "user_id": user_id,
            "amount": 250.5,
            "category": "Transport",
            "date": "2024-03-10",
            "description": "Cab home",
        }]

        html = auth_client.get("/profile").get_data(as_text=True)
        page = parse(html)
        assert "Expense saved." in html
        assert [n.text() for n in page.find_all(cls="stat-value")] == [
            "₹250.50", "1", "Transport"
        ]
        assert [
            [span.text() for span in row.find_all("span")]
            for row in page.find_all(cls="cat-row")
        ] == [["Transport", "₹250.50"]]
        assert "Cab home" in page.find_all("table", "tx-table")[0].text()

    @pytest.mark.parametrize(
        "description", [None, "", "   "], ids=["omitted", "empty", "spaces"]
    )
    def test_blank_description_is_stored_as_null(
        self, auth_client, flashes, description
    ):
        response = auth_client.post(
            URL, data=form_data(description=description)
        )

        assert response.status_code == 302
        assert flashes == [("success", "Expense saved.")]
        assert [row["description"] for row in saved()] == [None]

    @pytest.mark.parametrize(
        "changes, column, expected",
        [
            ({"amount": "0.01"}, "amount", 0.01),
            ({"amount": "10000000"}, "amount", 10000000),
            ({"amount": "10000000.00"}, "amount", 10000000),
            ({"amount": "12.3"}, "amount", 12.3),
            ({"date": TODAY.isoformat()}, "date", TODAY.isoformat()),
            ({"date": "2024-02-29"}, "date", "2024-02-29"),
            ({"description": "x" * 200}, "description", "x" * 200),
            ({"description": f"  {'x' * 200}  "}, "description", "x" * 200),
            ({"description": "  Cab  "}, "description", "Cab"),
            (
                {"description": "'); DROP TABLE expenses; --"},
                "description",
                "'); DROP TABLE expenses; --",
            ),
        ],
        ids=[
            "min-amount", "max-amount", "max-amount-2dp", "1dp", "today",
            "leap-day", "200-chars", "200-after-trim", "trimmed", "sql-text",
        ],
    )
    def test_accepted_boundary_values(
        self, auth_client, changes, column, expected
    ):
        response = auth_client.post(URL, data=form_data(**changes))

        assert response.status_code == 302
        assert [row[column] for row in saved()] == [expected]

    @pytest.mark.parametrize("category", SEVEN_CATEGORIES)
    def test_every_category_can_be_saved(self, auth_client, category):
        response = auth_client.post(URL, data=form_data(category=category))

        assert response.status_code == 302
        assert [row["category"] for row in saved()] == [category]

    def test_user_id_from_the_request_is_ignored(self, auth_client, user_id):
        other = db.create_user("Ravi", "ravi@example.com", "password123")

        response = auth_client.post(
            URL,
            query_string={"user_id": other},
            data=form_data(user_id=str(other)),
        )

        assert response.status_code == 302
        assert [row["user_id"] for row in saved()] == [user_id]


# ------------------------------------------------------------------ Validation

def rejected(field_name, value, message, case_id):
    return pytest.param({field_name: value}, message, id=case_id)


INVALID = [
    rejected("amount", None, NO_AMOUNT, "amount-omitted"),
    rejected("amount", "", NO_AMOUNT, "amount-empty"),
    rejected("amount", "abc", NO_AMOUNT, "amount-text"),
    rejected("amount", "nan", NO_AMOUNT, "amount-nan"),
    rejected("amount", "inf", NO_AMOUNT, "amount-inf"),
    rejected("amount", "-inf", NO_AMOUNT, "amount-minus-inf"),
    rejected("amount", "0", BAD_AMOUNT, "amount-zero"),
    rejected("amount", "-5", BAD_AMOUNT, "amount-negative"),
    rejected("amount", "0.009", BAD_AMOUNT, "amount-below-min"),
    rejected("amount", "12.345", BAD_AMOUNT, "amount-3dp"),
    rejected("amount", "1." + "0" * 30 + "1", BAD_AMOUNT, "amount-31dp"),
    rejected("amount", "10000000.001", BAD_AMOUNT, "amount-3dp-over-max"),
    rejected("amount", "10000000.01", TOO_MUCH, "amount-just-over-max"),
    rejected("amount", "10000001", TOO_MUCH, "amount-over-max"),
    rejected("amount", "1e999999999", TOO_MUCH, "amount-huge-exponent"),
    rejected("category", None, NO_CATEGORY, "category-omitted"),
    rejected("category", "", NO_CATEGORY, "category-empty"),
    rejected("category", "Travel", NO_CATEGORY, "category-unknown"),
    rejected("category", "food", NO_CATEGORY, "category-wrong-case"),
    rejected("date", None, BAD_DATE, "date-omitted"),
    rejected("date", "", BAD_DATE, "date-empty"),
    rejected("date", "abc", BAD_DATE, "date-text"),
    rejected("date", "2023-02-29", BAD_DATE, "date-not-real"),
    rejected("date", "20240310", BAD_DATE, "date-no-dashes"),
    rejected("date", "10-03-2024", BAD_DATE, "date-wrong-order"),
    rejected("date", TOMORROW.isoformat(), FUTURE_DATE, "date-tomorrow"),
    rejected("date", "9999-12-31", FUTURE_DATE, "date-far-future"),
    rejected("description", "x" * 201, TOO_LONG, "description-201"),
]

# Several things wrong at once: the first rule in the table wins.
FIRST_FAILURE = [
    pytest.param(
        {"amount": "", "category": "", "date": "", "description": "x" * 201},
        NO_AMOUNT,
        id="amount-first",
    ),
    pytest.param(
        {"category": "", "date": "", "description": "x" * 201},
        NO_CATEGORY,
        id="then-category",
    ),
    pytest.param(
        {"date": TOMORROW.isoformat(), "description": "x" * 201},
        FUTURE_DATE,
        id="then-date",
    ),
]


@pytest.mark.parametrize("changes, message", INVALID + FIRST_FAILURE)
def test_invalid_input_is_rejected_and_kept(
    auth_client, flashes, changes, message
):
    data = form_data(**changes)

    response = auth_client.post(URL, data=data)

    assert response.status_code == 400
    assert flashes == [("error", message)]
    assert saved() == []
    html = response.get_data(as_text=True)
    assert message in html
    page = parse(html)
    assert field(page, "amount").attrs.get("value", "") == data.get("amount", "")
    assert field(page, "description").attrs.get("value", "") == data.get(
        "description", ""
    )
    # An omitted or blank date has nothing typed to keep.
    if data.get("date"):
        assert field(page, "date").attrs.get("value") == data["date"]
    checked = [
        r.attrs.get("value") for r in named(page, "category")
        if "checked" in r.attrs
    ]
    assert checked == [
        c for c in SEVEN_CATEGORIES if c == data.get("category")
    ]


def test_markup_in_description_is_escaped_when_kept(auth_client):
    text = '"><script>alert(1)</script>'

    response = auth_client.post(
        URL, data=form_data(amount="", description=text)
    )

    html = response.get_data(as_text=True)
    assert "<script>alert(1)" not in html
    assert field(parse(html), "description").attrs.get("value") == text


# --------------------------------------------------------------------- Profile

@pytest.mark.parametrize(
    "expense_day, query, landmark",
    [
        (TODAY, {}, "stat-card"),
        (None, {}, "No expenses yet"),
        (
            TODAY,
            {"from": "2020-01-01", "to": "2020-01-31"},
            "No expenses in this period.",
        ),
    ],
    ids=["normal", "no-expenses", "empty-range"],
)
def test_profile_has_add_expense_link(
    auth_client, user_id, expense_day, query, landmark
):
    if expense_day:
        add_expense(user_id, 10, expense_day)

    response = auth_client.get("/profile", query_string=query)

    html = response.get_data(as_text=True)
    assert landmark in html, "Profile is not in the intended state"
    assert links(parse(html), "Add expense") == [URL]


def test_underscore_amount_saves_the_validated_value(auth_client, user_id):
    """float() rejects "10_" although Decimal accepts it; it must not crash."""
    response = auth_client.post("/expenses/add", data={
        "amount": "10_", "category": "Food",
        "date": TODAY.isoformat(), "description": "",
    })

    assert response.status_code == 302
    conn = db.get_db()
    try:
        rows = conn.execute(
            "SELECT amount FROM expenses WHERE user_id = ?", (user_id,)
        ).fetchall()
    finally:
        conn.close()
    assert [row["amount"] for row in rows] == [10]
