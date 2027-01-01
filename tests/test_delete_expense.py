"""Delete expense (Step 8), written from .claude/specs/08-delete-expense.md."""

import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pytest
from flask import url_for

from database import db
from tests.helpers import add_expense, add_user, sign_in
from tests.html_page import parse

DAY = date(2024, 3, 10)
DAY_LABEL = "10 Mar 2024"
QUESTION = "Are you sure you want to delete this expense?"
FLASH = "Expense deleted."
MAX_ID = 2**63 - 1
PROFILE_CSS = Path(__file__).resolve().parents[1] / "static" / "css" / "profile.css"


def rows():
    conn = db.get_db()
    try:
        return [dict(row) for row in conn.execute("SELECT * FROM expenses ORDER BY id")]
    finally:
        conn.close()


def make_expense(owner, description="Lunch", amount=45.0, day=DAY, category="Food"):
    add_expense(owner, amount, day, category, description)
    return rows()[-1]["id"]


def delete_url(app, expense_id):
    with app.test_request_context():
        return url_for("delete_expense", id=expense_id)


def profile_page(client, query=""):
    response = client.get(f"/profile{query}")
    assert response.status_code == 200, "Expected the profile page"
    return parse(response.get_data(as_text=True))


def transaction_rows(page):
    return [row for body in page.find_all("tbody") for row in body.find_all("tr")]


def accessible_name(node):
    return node.attrs.get("aria-label") or node.text()


def delete_controls(row):
    """Return (opener button, the popover it opens) for one transaction row."""
    [opener] = [
        button
        for button in row.find_all("button")
        if "popovertarget" in button.attrs and button.text().startswith("Delete")
    ]
    [popover] = [
        node
        for node in row.find_all()
        if node.attrs.get("id") == opener.attrs["popovertarget"]
    ]
    return opener, popover


@pytest.fixture
def expense_id(user_id):
    return make_expense(user_id)


@pytest.fixture
def other_expense_id(app):
    return make_expense(add_user("ravi@example.com"), "Private")


class TestDeleteRoute:
    def test_delete_endpoint_is_post_only_at_the_specified_path(self, app):
        assert delete_url(app, 7) == "/expenses/7/delete"
        methods = set()
        for rule in app.url_map.iter_rules("delete_expense"):
            methods |= rule.methods
        assert methods - {"OPTIONS"} == {"POST"}, "Delete must accept POST only"

    def test_delete_own_expense_redirects_to_profile(
        self, app, auth_client, expense_id
    ):
        response = auth_client.post(delete_url(app, expense_id))
        assert response.status_code == 302
        assert response.location == "/profile"
        assert rows() == [], "The row should be permanently removed"

    def test_delete_success_flashes_message_once(self, app, auth_client, expense_id):
        response = auth_client.post(delete_url(app, expense_id), follow_redirects=True)
        assert response.status_code == 200
        assert response.get_data(as_text=True).count(FLASH) == 1
        again = auth_client.get("/profile").get_data(as_text=True)
        assert FLASH not in again, "A flash message must not persist"

    def test_delete_from_filtered_view_redirects_without_date_filter(
        self, app, auth_client, expense_id
    ):
        query = "?from=2024-03-01&to=2024-03-31"
        response = auth_client.post(
            delete_url(app, expense_id) + query,
            headers={"Referer": f"http://localhost/profile{query}"},
        )
        assert response.status_code == 302
        assert response.location == "/profile"

    def test_delete_one_of_identical_duplicates_keeps_the_rest_unchanged(
        self, app, auth_client, user_id, other_expense_id
    ):
        make_expense(user_id)
        duplicate = make_expense(user_id)
        before = rows()
        assert auth_client.post(delete_url(app, duplicate)).status_code == 302
        assert rows() == [row for row in before if row["id"] != duplicate]

    def test_delete_future_dated_expense_removes_it(self, app, auth_client, user_id):
        expense = make_expense(user_id, day=date.today() + timedelta(days=30))
        assert auth_client.post(delete_url(app, expense)).status_code == 302
        assert rows() == []

    def test_delete_twice_returns_404_the_second_time(
        self, app, auth_client, user_id, expense_id
    ):
        keep = make_expense(user_id, "Dinner")
        url = delete_url(app, expense_id)
        assert auth_client.post(url).status_code == 302
        assert auth_client.post(url).status_code == 404
        assert [row["id"] for row in rows()] == [keep]


class TestTotalsAfterDelete:
    def test_delete_updates_list_total_count_and_breakdown(
        self, app, auth_client, user_id
    ):
        make_expense(user_id, "Water", 30.0, category="Bills")
        gone = make_expense(user_id, "Lunch", 45.0)
        response = auth_client.post(delete_url(app, gone), follow_redirects=True)
        page = parse(response.get_data(as_text=True))

        [row] = transaction_rows(page)
        assert "Water" in row.text() and "Lunch" not in row.text()
        stats = [node.text() for node in page.find_all(cls="stat-value")]
        assert stats == ["₹30", "1", "Bills"], "Total, count and top category"
        [breakdown] = page.find_all("ul", "cat-list")
        assert breakdown.text() == "Bills₹30"

    def test_delete_only_expense_shows_no_expenses_state(
        self, app, auth_client, expense_id
    ):
        response = auth_client.post(delete_url(app, expense_id), follow_redirects=True)
        html = response.get_data(as_text=True)
        assert "No expenses yet" in html
        assert transaction_rows(parse(html)) == []


class TestAuthGuard:
    @pytest.mark.parametrize("target", ["own", "other", "missing"])
    def test_delete_signed_out_redirects_to_login_before_lookup(
        self, app, client, expense_id, other_expense_id, target
    ):
        chosen = {"own": expense_id, "other": other_expense_id, "missing": 9999}
        before = rows()
        response = client.post(delete_url(app, chosen[target]))
        assert response.status_code == 302
        assert response.location == "/login"
        assert rows() == before

    @pytest.mark.parametrize("target", ["existing", "missing"])
    def test_delete_with_session_of_missing_user_redirects_to_login(
        self, app, client, expense_id, target
    ):
        with client.session_transaction() as session:
            session["user_id"] = 9999
        before = rows()
        chosen = expense_id if target == "existing" else 9999
        response = client.post(delete_url(app, chosen))
        assert response.status_code == 302
        assert response.location == "/login"
        assert rows() == before

    def test_delete_after_logout_redirects_and_keeps_expense(
        self, app, auth_client, expense_id
    ):
        auth_client.get("/logout")
        before = rows()
        response = auth_client.post(delete_url(app, expense_id))
        assert response.status_code == 302
        assert response.location == "/login"
        assert rows() == before


class TestNotFound:
    def test_delete_other_users_expense_returns_404_and_keeps_it(
        self, app, auth_client, other_expense_id
    ):
        before = rows()
        response = auth_client.post(delete_url(app, other_expense_id))
        assert response.status_code == 404
        assert "Private" not in response.get_data(as_text=True)
        assert rows() == before
        assert FLASH not in auth_client.get("/profile").get_data(as_text=True)

    def test_delete_other_users_and_missing_ids_look_identical(
        self, app, auth_client, other_expense_id
    ):
        foreign = auth_client.post(delete_url(app, other_expense_id))
        missing = auth_client.post(delete_url(app, 9999))
        assert foreign.status_code == missing.status_code == 404
        assert foreign.data == missing.data, "404s must not reveal which ids exist"

    @pytest.mark.parametrize(
        "bad_id",
        ["0", "9999", str(MAX_ID), str(MAX_ID + 1), "-1", "1.5", "abc", "1 OR 1=1"],
    )
    def test_delete_missing_or_invalid_id_returns_404_and_deletes_nothing(
        self, auth_client, expense_id, bad_id
    ):
        before = rows()
        response = auth_client.post(f"/expenses/{bad_id}/delete")
        assert response.status_code == 404
        assert rows() == before

    def test_delete_ignores_user_id_from_form_and_query(
        self, app, auth_client, other_expense_id
    ):
        owner = rows()[0]["user_id"]
        before = rows()
        response = auth_client.post(
            f"{delete_url(app, other_expense_id)}?user_id={owner}",
            data={"user_id": owner},
        )
        assert response.status_code == 404
        assert rows() == before


class TestNothingDeletedByGet:
    @pytest.mark.parametrize("method", ["get", "head", "put", "delete"])
    def test_non_post_request_returns_405_and_deletes_nothing(
        self, app, auth_client, expense_id, method
    ):
        before = rows()
        response = getattr(auth_client, method)(delete_url(app, expense_id))
        assert response.status_code == 405
        assert rows() == before

    def test_get_signed_out_returns_405_and_deletes_nothing(
        self, app, client, expense_id
    ):
        before = rows()
        assert client.get(delete_url(app, expense_id)).status_code == 405
        assert rows() == before


class TestDeleteHelper:
    def test_helper_deletes_own_row_returns_true_and_closes_connection(
        self, monkeypatch, user_id, expense_id
    ):
        opened = []
        real_get_db = db.get_db

        def tracking_get_db():
            opened.append(real_get_db())
            return opened[-1]

        monkeypatch.setattr(db, "get_db", tracking_get_db)
        result = db.delete_expense(expense_id, user_id)
        monkeypatch.setattr(db, "get_db", real_get_db)

        assert result is True
        assert rows() == [], "The delete must be committed"
        [conn] = opened
        with pytest.raises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")

    @pytest.mark.parametrize("case", ["wrong_user", "missing_id", "injection"])
    def test_helper_without_a_matching_row_returns_false(
        self, user_id, expense_id, case
    ):
        args = {
            "wrong_user": (expense_id, user_id + 1),
            "missing_id": (9999, user_id),
            "injection": ("1 OR 1=1", user_id),
        }[case]
        before = rows()
        assert db.delete_expense(*args) is False
        assert rows() == before


class TestProfileControls:
    @pytest.mark.parametrize("query, listed", [("", 10), ("?show=all", 12)])
    def test_each_listed_row_has_delete_after_edit(
        self, app, auth_client, user_id, query, listed
    ):
        for number in range(12):
            make_expense(user_id, f"Item {number}")
        table = transaction_rows(profile_page(auth_client, query))
        assert len(table) == listed

        popover_ids = set()
        for row in table:
            opener, popover = delete_controls(row)
            popover_ids.add(popover.attrs["id"])
            [cell] = [td for td in row.find_all("td") if opener in list(td.walk())]
            [edit] = [a for a in cell.find_all("a") if a.text() == "Edit"]
            order = list(cell.walk())
            assert order.index(edit) < order.index(opener), "Delete follows Edit"
        assert len(popover_ids) == listed, "Each row needs its own popover"

    def test_delete_button_name_and_popover_identify_the_row_expense(
        self, app, auth_client, user_id
    ):
        lunch = make_expense(user_id, "Lunch", 45.0, date(2024, 3, 10), "Food")
        water = make_expense(user_id, "Water", 30.0, date(2024, 3, 9), "Bills")
        expected = [
            (lunch, "Lunch", "₹45", "Food", "10 Mar 2024"),
            (water, "Water", "₹30", "Bills", "9 Mar 2024"),
        ]
        table = transaction_rows(profile_page(auth_client))

        for row, (expense, title, amount, category, day) in zip(
            table, expected, strict=True
        ):
            opener, popover = delete_controls(row)
            name = accessible_name(opener)
            assert name.startswith("Delete") and title in name
            assert amount in name
            text = popover.text()
            assert QUESTION in text
            assert amount in text and category in text and day in text
            assert title in text, "The description tells similar expenses apart"
            assert not re.search(r"\d:\d\d", text), "Expenses have no time of day"
            [form] = popover.find_all("form")
            assert form.attrs["action"] == delete_url(app, expense)

    def test_confirmation_is_a_popover_with_cancel_and_post_confirm(
        self, auth_client, expense_id
    ):
        [row] = transaction_rows(profile_page(auth_client))
        opener, popover = delete_controls(row)
        assert opener.attrs.get("type") == "button", "Opening must not submit"
        assert "popover" in popover.attrs, "Confirm stays hidden until opened"

        [cancel] = [b for b in popover.find_all("button") if b.text() == "Cancel"]
        assert cancel.attrs.get("popovertarget") == popover.attrs["id"]
        assert cancel.attrs.get("popovertargetaction") == "hide"
        assert cancel.attrs.get("type") == "button", "Cancel must not submit"
        assert "autofocus" in cancel.attrs, "Focus starts on the safe choice"

        [form] = popover.find_all("form")
        assert form.attrs["method"].lower() == "post"
        [confirm] = form.find_all("button")
        assert confirm.text() == "Yes, delete it"
        assert confirm.attrs.get("type", "submit") == "submit"
        assert {"btn", "btn-danger"} <= set(confirm.attrs["class"].split())

    def test_submitting_the_rendered_form_without_javascript_deletes(
        self, auth_client, expense_id
    ):
        [row] = transaction_rows(profile_page(auth_client))
        _, popover = delete_controls(row)
        [form] = popover.find_all("form")
        response = auth_client.post(form.attrs["action"], follow_redirects=True)
        assert FLASH in response.get_data(as_text=True)
        assert rows() == []

    @pytest.mark.parametrize("description", [None, ""])
    def test_delete_button_without_description_still_identifies_expense(
        self, auth_client, user_id, description
    ):
        make_expense(user_id, description)
        [row] = transaction_rows(profile_page(auth_client))
        opener, _ = delete_controls(row)
        name = accessible_name(opener)
        assert name.startswith("Delete")
        assert "Food" in name or DAY_LABEL in name

    def test_description_with_markup_is_escaped_in_delete_control(
        self, auth_client, user_id
    ):
        description = 'O\'Brien "x" <b>bold</b>'
        make_expense(user_id, description)
        html = auth_client.get("/profile").get_data(as_text=True)
        assert "<b>bold</b>" not in html, "Description must be escaped"
        [row] = transaction_rows(parse(html))
        opener, _ = delete_controls(row)
        assert description in accessible_name(opener)

    def test_form_action_and_redirect_respect_the_url_prefix(
        self, client, user_id, expense_id
    ):
        prefix = {"SCRIPT_NAME": "/spendly"}
        assert sign_in(client).status_code == 302
        html = client.get("/profile", environ_overrides=prefix).get_data(as_text=True)
        [row] = transaction_rows(parse(html))
        _, popover = delete_controls(row)
        [form] = popover.find_all("form")
        action = form.attrs["action"]
        assert action == f"/spendly/expenses/{expense_id}/delete"
        response = client.post(
            f"/expenses/{expense_id}/delete", environ_overrides=prefix
        )
        assert response.location == "/spendly/profile"


class TestRulesAndUnchangedBehaviour:
    def test_edit_page_has_no_delete_control_and_still_works(
        self, app, auth_client, expense_id
    ):
        response = auth_client.get(f"/expenses/{expense_id}/edit")
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        assert "Edit expense" in html and "Save changes" in html
        assert delete_url(app, expense_id) not in html
        assert "Delete" not in html

    def test_profile_css_has_no_hardcoded_hex_colours(self):
        css = PROFILE_CSS.read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", css), "Use CSS variables"

    def test_session_cookie_is_samesite_lax(self, app):
        assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
