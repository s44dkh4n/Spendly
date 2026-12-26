"""Tests for Step 5, the date filter on /profile. They never touch spendly.db."""

from datetime import date, timedelta
from urllib.parse import parse_qsl, urlsplit

import pytest
from flask import message_flashed

import app as app_module
from app import format_inr
from database import db
from tests.helpers import add_expense
from tests.html_page import parse

TODAY = date.today()

INVALID_MESSAGE = "Enter valid dates."
REVERSED_MESSAGE = "The start date must be on or before the end date."
PERIOD_EMPTY_MESSAGE = "No expenses in this period."
PRESET_LABELS = ("All time", "This month", "Last month", "Last 3 months")


def month_start(offset=0):
    """First day of the month `offset` months away from the current one."""
    year, month = divmod(TODAY.year * 12 + TODAY.month - 1 + offset, 12)
    return date(year, month + 1, 1)


def month_end(offset=0):
    return month_start(offset + 1) - timedelta(days=1)


PRESET_PARAMS = {
    "All time": {},
    "This month": {
        "from": month_start(0).isoformat(),
        "to": month_end(0).isoformat(),
    },
    "Last month": {
        "from": month_start(-1).isoformat(),
        "to": month_end(-1).isoformat(),
    },
    "Last 3 months": {
        "from": month_start(-2).isoformat(),
        "to": month_end(0).isoformat(),
    },
}

# description, day, amount. Amounts are powers of two, so every total
# identifies exactly which expenses were counted.
BOUNDARY_EXPENSES = [
    ("before-window", month_end(-3), 32),
    ("two-first", month_start(-2), 16),
    ("prev-first", month_start(-1), 4),
    ("prev-last", month_end(-1), 8),
    ("this-first", month_start(0), 1),
    ("this-last", month_end(0), 2),
    ("next-first", month_start(1), 64),
]

PRESET_EXPECTED = {
    "All time": {name for name, _, _ in BOUNDARY_EXPENSES},
    "This month": {"this-first", "this-last"},
    "Last month": {"prev-first", "prev-last"},
    "Last 3 months": {
        "two-first", "prev-first", "prev-last", "this-first", "this-last"
    },
}


class Page:
    def __init__(self, response):
        assert response.status_code == 200, (
            f"Expected 200, got {response.status_code}"
        )
        self.html = response.get_data(as_text=True)
        self.root = parse(self.html)

    @property
    def stats(self):
        """[total, transaction count, top category]"""
        return [n.text() for n in self.root.find_all(cls="stat-value")]

    @property
    def transactions(self):
        """Descriptions of the listed transactions, in page order."""
        return [
            row.find_all("td")[1].text()
            for table in self.root.find_all("table", "tx-table")
            for body in table.find_all("tbody")
            for row in body.find_all("tr")
        ]

    @property
    def categories(self):
        """(name, formatted amount) pairs, in page order."""
        return [
            tuple(span.text() for span in row.find_all("span"))
            for row in self.root.find_all(cls="cat-row")
        ]

    def input(self, name):
        found = [
            n for n in self.root.find_all("input")
            if n.attrs.get("name") == name
        ]
        assert len(found) == 1, f"Expected one '{name}' input, got {len(found)}"
        return found[0]

    def input_value(self, name):
        return self.input(name).attrs.get("value") or ""

    def preset(self, label):
        found = [a for a in self.root.find_all("a") if a.text() == label]
        assert len(found) == 1, (
            f"Expected one '{label}' link, got {len(found)}"
        )
        return found[0]

    @property
    def active_presets(self):
        return [
            label for label in PRESET_LABELS
            if self.preset(label).attrs.get("aria-current") == "true"
        ]


def assert_shows(page, rows):
    """Assert stats, categories and list all describe exactly `rows`.

    `rows` holds (description, day, amount, category) tuples, at least one."""
    totals = {}
    for _, _, amount, category in rows:
        totals[category] = totals.get(category, 0) + amount
    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    # same-day rows list the later insert first, so reverse before the stable sort
    newest = sorted(reversed(rows), key=lambda row: row[1], reverse=True)[:8]

    total = format_inr(sum(totals.values()))
    assert page.stats == [total, str(len(rows)), ranked[0][0]], "Stat cards"
    assert page.categories == [
        (name, format_inr(amount)) for name, amount in ranked
    ], "Category breakdown"
    assert page.transactions == [row[0] for row in newest], "Transactions"


# -------------------------------------------------------------------- Fixtures

class FrozenDate(date):
    @classmethod
    def today(cls):
        return TODAY


@pytest.fixture(autouse=True)
def frozen_today(monkeypatch):
    """Keep the app on the same day as TODAY, even across midnight."""
    monkeypatch.setattr(app_module, "date", FrozenDate)


@pytest.fixture
def flashes(app):
    """(category, message) pairs flashed during the test."""
    recorded = []

    def record(sender, message, category, **extra):
        recorded.append((category, message))

    with message_flashed.connected_to(record, app):
        yield recorded


def add_rows(user_id, rows):
    for description, day, amount, category in rows:
        add_expense(user_id, amount, day, category, description)


def get_page(client, **params):
    """GET /profile. Use date_from / date_to for the `from` / `to` params."""
    names = {"date_from": "from", "date_to": "to"}
    query = {names.get(key, key): value for key, value in params.items()}
    return Page(client.get("/profile", query_string=query))


# A fixed history for custom ranges. Every partial range has its own total,
# so a page that mixes periods cannot pass.
HISTORY = [
    # description, day, amount, category
    ("dec-rent", date(2023, 12, 31), 900, "Bills"),
    ("start-day", date(2024, 1, 10), 100, "Food"),
    ("middle", date(2024, 1, 15), 50, "Transport"),
    ("end-day", date(2024, 1, 20), 70, "Food"),
    ("feb-shoes", date(2024, 2, 5), 500, "Shopping"),
]


@pytest.fixture
def history(user_id):
    add_rows(user_id, HISTORY)


def history_rows(*names):
    return [row for row in HISTORY if row[0] in names]


ALL_NAMES = tuple(row[0] for row in HISTORY)


# ---------------------------------------------------------------------- Bounds

@pytest.mark.usefixtures("history")
class TestRange:
    @pytest.mark.parametrize(
        "params, names",
        [
            pytest.param(
                {"date_from": "2024-01-10", "date_to": "2024-01-20"},
                ("start-day", "middle", "end-day"),
                id="both-bounds-inclusive",
            ),
            pytest.param(
                {"date_from": "2024-01-11", "date_to": "2024-01-19"},
                ("middle",),
                id="days-outside-bounds-excluded",
            ),
            pytest.param(
                {"date_from": "2024-01-10", "date_to": "2024-01-10"},
                ("start-day",),
                id="single-day",
            ),
            pytest.param(
                {"date_from": "2024-01-20"},
                ("end-day", "feb-shoes"),
                id="from-only",
            ),
            pytest.param(
                {"date_to": "2024-01-10"},
                ("dec-rent", "start-day"),
                id="to-only",
            ),
            pytest.param(
                {"date_from": "2024-01-20", "date_to": ""},
                ("end-day", "feb-shoes"),
                id="blank-to",
            ),
            pytest.param(
                {"date_from": "", "date_to": "2024-01-10"},
                ("dec-rent", "start-day"),
                id="blank-from",
            ),
            pytest.param(
                {"date_from": "", "date_to": ""}, ALL_NAMES, id="both-blank"
            ),
            pytest.param({}, ALL_NAMES, id="no-params"),
        ],
    )
    def test_profile_with_range_shows_only_that_period(
        self, auth_client, flashes, params, names
    ):
        page = get_page(auth_client, **params)

        assert_shows(page, history_rows(*names))
        assert flashes == [], "A valid range must not flash anything"

    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"date_from": "2024-01-10"},
            {"date_to": "2024-01-20"},
            {"date_from": "2024-01-10", "date_to": "2024-01-20"},
            {"date_from": "", "date_to": ""},
        ],
    )
    def test_inputs_keep_applied_values(self, auth_client, params):
        page = get_page(auth_client, **params)

        assert page.input_value("from") == params.get("date_from", "")
        assert page.input_value("to") == params.get("date_to", "")

    def test_filtered_page_keeps_account_card(self, auth_client):
        page = get_page(
            auth_client, date_from="2024-01-10", date_to="2024-01-20"
        )

        assert "asha@example.com" in page.html
        assert "Member since" in page.html

    def test_filter_form_is_labelled_get_form_to_profile(self, auth_client):
        page = get_page(auth_client)

        form = page.input("from").parent
        while form is not None and form.tag != "form":
            form = form.parent
        assert form is not None, "From input should be inside a form"
        assert form.attrs.get("method", "get").lower() == "get"
        assert form.attrs.get("action") == "/profile"
        assert page.input("to") in form.find_all("input")

        labels = {
            n.attrs.get("for"): n.text() for n in form.find_all("label")
        }
        for name, text in (("from", "From"), ("to", "To")):
            field = page.input(name)
            assert field.attrs.get("type") == "date"
            assert labels.get(field.attrs.get("id")) == text

        assert any(b.text() == "Apply" for b in form.find_all("button"))

    def test_filter_sits_between_account_card_and_stats(self, auth_client):
        html = get_page(auth_client).html

        assert (
            html.index("Member since")
            < html.index("This month")
            < html.index('type="date"')
            < html.index("stat-card")
        )


class TestCap:
    def test_list_is_eight_newest_in_range_while_stats_cover_all(
        self, auth_client, user_id
    ):
        inside = [
            (f"in-{n:02d}", date(2024, 3, n), 10, "Food")
            for n in range(1, 13)
        ]
        add_rows(user_id, inside)
        add_expense(user_id, 5000, date(2024, 4, 1), "Bills", "newer-outside")
        add_expense(user_id, 7000, date(2024, 2, 29), "Bills", "older-outside")

        page = get_page(
            auth_client, date_from="2024-03-01", date_to="2024-03-31"
        )

        assert page.transactions == [f"in-{n:02d}" for n in range(12, 4, -1)]
        assert page.stats == [format_inr(120), "12", "Food"]
        assert page.categories == [("Food", format_inr(120))]


# --------------------------------------------------------------- Invalid input

@pytest.mark.usefixtures("history")
class TestInvalidInput:
    def assert_all_time_with_error(self, page, flashes, message):
        assert flashes == [("error", message)]
        assert message in page.html
        assert_shows(page, HISTORY)
        assert page.input_value("from") == "", "No range was applied"
        assert page.input_value("to") == "", "No range was applied"
        assert page.active_presets == ["All time"]

    @pytest.mark.parametrize("field", ["date_from", "date_to"])
    @pytest.mark.parametrize(
        "value",
        [
            "abc",
            "2026-02-30",
            "2025-02-29",
            "2024-13-01",
            "2024-00-10",
            "31-01-2024",
            "2024/01/10",
            "2024-01-10' OR '1'='1",
            "x" * 2000,
        ],
    )
    def test_invalid_date_flashes_and_shows_all_time(
        self, auth_client, flashes, field, value
    ):
        page = get_page(auth_client, **{field: value})

        self.assert_all_time_with_error(page, flashes, INVALID_MESSAGE)

    @pytest.mark.parametrize(
        "params",
        [
            {"date_from": "abc", "date_to": "2024-01-20"},
            {"date_from": "2024-01-10", "date_to": "abc"},
            {"date_from": "abc", "date_to": "def"},
        ],
    )
    def test_one_bad_side_discards_the_whole_range(
        self, auth_client, flashes, params
    ):
        page = get_page(auth_client, **params)

        self.assert_all_time_with_error(page, flashes, INVALID_MESSAGE)

    @pytest.mark.parametrize(
        "date_from, date_to",
        [("2024-01-20", "2024-01-10"), ("2024-01-11", "2024-01-10")],
    )
    def test_reversed_range_flashes_and_shows_all_time(
        self, auth_client, flashes, date_from, date_to
    ):
        page = get_page(auth_client, date_from=date_from, date_to=date_to)

        self.assert_all_time_with_error(page, flashes, REVERSED_MESSAGE)

    def test_error_does_not_carry_over_to_next_request(self, auth_client):
        get_page(auth_client, date_from="abc")

        assert INVALID_MESSAGE not in get_page(auth_client).html

    def test_leap_day_is_a_real_date(self, auth_client, flashes):
        page = get_page(auth_client, date_to="2024-02-29")

        assert flashes == []
        assert_shows(page, HISTORY)
        assert page.input_value("to") == "2024-02-29"

    def test_injection_attempt_leaves_data_unchanged(
        self, auth_client, user_id
    ):
        get_page(auth_client, date_from="'; DROP TABLE expenses; --")

        rows = db.get_recent_expenses(user_id, limit=100)
        assert len(rows) == len(HISTORY), "The filter must be read-only"


# --------------------------------------------------------------------- Presets

@pytest.fixture
def boundary_history(user_id):
    for name, day, amount in BOUNDARY_EXPENSES:
        add_expense(user_id, amount, day, "Food", name)


class TestPresets:
    @pytest.mark.usefixtures("boundary_history")
    @pytest.mark.parametrize("label", PRESET_LABELS)
    def test_preset_link_sets_expected_range(self, auth_client, label):
        href = urlsplit(get_page(auth_client).preset(label).attrs["href"])

        assert href.path == "/profile"
        assert dict(parse_qsl(href.query)) == PRESET_PARAMS[label]

    @pytest.mark.usefixtures("boundary_history")
    @pytest.mark.parametrize("label", PRESET_LABELS)
    def test_following_preset_shows_only_that_period_and_marks_it(
        self, auth_client, flashes, label
    ):
        href = get_page(auth_client).preset(label).attrs["href"]

        page = Page(auth_client.get(href))

        rows = [
            (name, day, amount, "Food")
            for name, day, amount in BOUNDARY_EXPENSES
            if name in PRESET_EXPECTED[label]
        ]
        assert_shows(page, rows)
        assert page.active_presets == [label]
        assert page.input_value("from") == PRESET_PARAMS[label].get("from", "")
        assert page.input_value("to") == PRESET_PARAMS[label].get("to", "")
        assert flashes == []

    @pytest.mark.usefixtures("boundary_history")
    @pytest.mark.parametrize("label", PRESET_LABELS)
    def test_typed_range_matching_a_preset_marks_it(self, auth_client, label):
        page = Page(
            auth_client.get("/profile", query_string=PRESET_PARAMS[label])
        )

        assert page.active_presets == [label]

    def test_blank_params_mark_all_time(self, auth_client, boundary_history):
        page = get_page(auth_client, date_from="", date_to="")

        assert page.active_presets == ["All time"]

    @pytest.mark.usefixtures("history")
    @pytest.mark.parametrize(
        "params",
        [
            {"date_from": "2024-01-10", "date_to": "2024-01-20"},
            {"date_from": month_start(0).isoformat()},
            {"date_to": month_end(0).isoformat()},
        ],
        ids=["custom", "this-month-from-only", "this-month-to-only"],
    )
    def test_range_matching_no_preset_marks_none(self, auth_client, params):
        page = get_page(auth_client, **params)

        assert page.active_presets == []


# ---------------------------------------------------------------- Empty states

class TestEmptyStates:
    @pytest.mark.usefixtures("history")
    def test_empty_period_keeps_filter_and_offers_all_time(self, auth_client):
        page = get_page(
            auth_client, date_from="2022-01-01", date_to="2022-01-31"
        )

        assert PERIOD_EMPTY_MESSAGE in page.html
        assert "No expenses yet" not in page.html
        assert "stat-card" not in page.html, "No zero-value stat cards"
        assert page.stats == []
        assert page.transactions == []
        assert page.categories == []
        assert page.input_value("from") == "2022-01-01"
        assert page.input_value("to") == "2022-01-31"
        assert page.active_presets == []
        assert "asha@example.com" in page.html

        after = parse(page.html[page.html.index(PERIOD_EMPTY_MESSAGE):])
        assert any(
            a.attrs.get("href") == "/profile" for a in after.find_all("a")
        ), "Expected a link back to all time after the message"

    def test_empty_preset_period_stays_marked(self, auth_client, user_id):
        add_expense(user_id, 10, month_start(-6))

        page = Page(
            auth_client.get(
                "/profile", query_string=PRESET_PARAMS["This month"]
            )
        )

        assert PERIOD_EMPTY_MESSAGE in page.html
        assert page.active_presets == ["This month"]

    @pytest.mark.parametrize(
        "query",
        [
            {},
            {"from": "2024-01-01", "to": "2024-01-31"},
            {"from": "abc"},
            {"from": "2024-02-01", "to": "2024-01-01"},
        ],
    )
    def test_account_without_expenses_sees_original_empty_state(
        self, auth_client, query
    ):
        page = Page(auth_client.get("/profile", query_string=query))

        assert "No expenses yet" in page.html
        assert PERIOD_EMPTY_MESSAGE not in page.html
        assert "stat-card" not in page.html
        assert not [
            n for n in page.root.find_all("input")
            if n.attrs.get("type") == "date"
        ], "No filter inputs expected"
        links = {a.text() for a in page.root.find_all("a")}
        assert not links & set(PRESET_LABELS), "No preset links expected"


# ------------------------------------------------------------------- Isolation

@pytest.fixture
def other_history(app):
    other = db.create_user("Ravi", "ravi@example.com", "password123")
    add_expense(other, 7777, date(2024, 1, 15), "Health", "ravi-old")
    add_expense(other, 8888, TODAY, "Health", "ravi-today")
    add_expense(other, 6666, month_start(-1), "Health", "ravi-prev")
    return other


class TestIsolation:
    @pytest.mark.usefixtures("history", "other_history")
    @pytest.mark.parametrize(
        "query",
        [
            {},
            {"from": "2024-01-10"},
            {"to": "2024-01-20"},
            {"from": "2024-01-10", "to": "2024-01-20"},
            {"from": "abc"},
            {"from": "2024-02-01", "to": "2024-01-01"},
            *PRESET_PARAMS.values(),
        ],
    )
    def test_no_range_shows_another_users_expenses(self, auth_client, query):
        page = Page(auth_client.get("/profile", query_string=query))

        assert "ravi" not in page.html
        assert "Health" not in page.html

    def test_user_id_in_url_is_ignored(
        self, auth_client, history, other_history
    ):
        page = get_page(
            auth_client,
            date_from="2024-01-10",
            date_to="2024-01-20",
            user_id=other_history,
        )

        assert_shows(page, history_rows("start-day", "middle", "end-day"))

    def test_other_users_expenses_do_not_fill_an_empty_period(
        self, auth_client, user_id, other_history
    ):
        add_expense(user_id, 10, date(2022, 5, 1))

        page = get_page(
            auth_client, date_from="2024-01-01", date_to="2024-01-31"
        )

        assert PERIOD_EMPTY_MESSAGE in page.html
        assert page.transactions == []

    def test_other_users_expenses_do_not_show_the_filter(
        self, auth_client, other_history
    ):
        page = get_page(auth_client)

        assert "No expenses yet" in page.html
        assert 'type="date"' not in page.html


# ------------------------------------------------------------------------ Auth

class TestAuth:
    @pytest.mark.parametrize(
        "url",
        [
            "/profile?from=2026-01-01",
            "/profile?to=2026-01-31",
            "/profile?from=abc",
            "/profile?from=2026-02-01&to=2026-01-01",
        ],
    )
    def test_signed_out_redirects_to_login(self, client, flashes, url):
        response = client.get(url)

        assert response.status_code == 302
        assert urlsplit(response.headers["Location"]).path == "/login"
        messages = [message for _, message in flashes]
        assert INVALID_MESSAGE not in messages, "Auth is checked first"
        assert REVERSED_MESSAGE not in messages, "Auth is checked first"

    def test_deleted_user_with_bad_dates_redirects_to_login(
        self, auth_client, user_id, flashes
    ):
        conn = db.get_db()
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        conn.close()

        response = auth_client.get("/profile?from=abc")

        assert response.status_code == 302
        assert urlsplit(response.headers["Location"]).path == "/login"
        assert INVALID_MESSAGE not in [message for _, message in flashes]
        with auth_client.session_transaction() as session:
            assert "user_id" not in session


# --------------------------------------------------------------------- Helpers

@pytest.mark.usefixtures("history")
class TestHelpers:
    @pytest.mark.parametrize(
        "start, end, expected",
        [
            (None, None, {"Bills": 900, "Food": 170,
                          "Shopping": 500, "Transport": 50}),
            ("2024-01-10", "2024-01-20", {"Food": 170, "Transport": 50}),
            ("2024-01-20", None, {"Food": 70, "Shopping": 500}),
            (None, "2024-01-10", {"Bills": 900, "Food": 100}),
            ("2022-01-01", "2022-01-31", {}),
        ],
    )
    def test_get_category_totals_respects_bounds(
        self, user_id, start, end, expected
    ):
        rows = db.get_category_totals(user_id, start=start, end=end)

        assert {r["category"]: r["total"] for r in rows} == expected

    def test_get_recent_expenses_applies_limit_within_range(self, user_id):
        rows = db.get_recent_expenses(
            user_id, limit=2, start="2024-01-10", end="2024-01-20"
        )

        assert [r["description"] for r in rows] == ["end-day", "middle"]

    def test_existing_calls_still_cover_all_time(self, user_id):
        recent = db.get_recent_expenses(user_id)
        totals = db.get_category_totals(user_id)

        assert len(recent) == 5
        assert sum(r["count"] for r in totals) == len(HISTORY)
