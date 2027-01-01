import os
import re
import secrets
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database.db import (
    CATEGORIES,
    create_expense,
    create_user,
    get_category_totals,
    get_db,  # noqa: F401  (used in later steps)
    get_expense,
    get_recent_expenses,
    get_user_by_email,
    get_user_by_id,
    has_expenses,
    init_db,
    seed_db,
    update_expense,
)

# aliased: the route below is also called delete_expense
from database.db import delete_expense as remove_expense

# transactions listed on the profile page, chosen with ?show=
SHOW_CHOICES = ("3", "5", "10", "all")
DEFAULT_SHOW = "10"
MAX_ID = 2**63 - 1  # the largest id SQLite can hold
MIN_AMOUNT = Decimal("0.01")
MAX_AMOUNT = Decimal("10000000")  # 1 crore
MAX_DESCRIPTION = 200

app = Flask(__name__)
# Signs sessions and flashes. Without SECRET_KEY a random key is used, so
# everyone is signed out on each restart.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
# Keeps the session cookie off form posts sent from other sites.
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
# Every POST must carry the session's token. Only tests turn this off.
app.config["CSRF_ENABLED"] = True

with app.app_context():
    init_db()
    seed_db()


@app.template_filter("inr")
def format_inr(amount):
    """Format a number as rupees with Indian digit grouping."""
    sign = "-" if amount < 0 else ""
    whole, paise = f"{abs(amount):.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"\B(?=(\d\d)+$)", ",", head)
    grouped = f"{head},{tail}" if head else tail
    return f"{sign}₹{grouped}" + ("" if paise == "00" else f".{paise}")


def csrf_token():
    """Return this session's CSRF token, creating it on first use."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    """Reject a POST whose token does not match the one in the session."""
    # url_rule is None for a 404 or 405, which Flask reports itself
    if not app.config["CSRF_ENABLED"] or request.url_rule is None:
        return
    if request.method != "POST":
        return
    expected = session.get("csrf_token", "").encode()
    sent = request.form.get("csrf_token", "").encode()
    if not expected or not secrets.compare_digest(sent, expected):
        abort(400, "This form has expired. Go back, reload the page and try again.")


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #


@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("landing"))
    if request.method != "POST":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        error, status = "All fields are required.", 400
    else:
        user = get_user_by_email(email)
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("profile"))
        error, status = "Invalid email or password.", 401

    flash(error, "error")
    return render_template("login.html", email=email), status


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")  # after clear(), or it is lost
    return redirect(url_for("login"))


def _is_valid_email(email):
    local, _, domain = email.partition("@")
    return (
        email.count("@") == 1
        and not any(char.isspace() for char in email)
        and bool(local)
        and "." in domain.strip(".")
    )


def _registration_error(name, email, password, confirm_password):
    """Return the first form error message, or None if the input is valid."""
    if not all((name, email, password, confirm_password)):
        return "All fields are required."
    if not _is_valid_email(email):
        return "Enter a valid email address."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if password != confirm_password:
        return "Passwords do not match."
    return None


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("landing"))
    if request.method != "POST":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    error = _registration_error(name, email, password, confirm_password)
    status = 400
    if error is None:
        if create_user(name, email, password) is not None:
            flash("Account created. Please sign in.", "success")
            return redirect(url_for("login"))
        error = "An account with that email already exists."
        status = 409

    flash(error, "error")
    return render_template("register.html", name=name, email=email), status


def _category_class(category):
    return category.lower() if category in CATEGORIES else "other"


def _spending_summary(rows):
    """Turn category total rows into the stat cards and category list."""
    return {
        "total": sum(row["total"] for row in rows),
        "count": sum(row["count"] for row in rows),
        "categories": [  # largest first
            {
                "name": row["category"],
                "total": row["total"],
                "css": _category_class(row["category"]),
            }
            for row in rows
        ],
    }


def _ledger_entry(row):
    day = date.fromisoformat(row["date"])
    date_label = f"{day.day} {day:%b %Y}"  # %-d is not available on Windows
    description = (row["description"] or "").strip()
    return {
        "id": row["id"],
        "amount": row["amount"],
        "css": _category_class(row["category"]),
        "title": description or row["category"],
        "category": row["category"],
        "date": date_label,
    }


def _parse_date(value):
    """Return a date for YYYY-MM-DD, None if blank; raise ValueError otherwise."""
    value = value.strip()
    if not value:
        return None
    # fromisoformat alone also accepts forms such as 20260101
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(value)
    return date.fromisoformat(value)


def _date_range(args):
    """Return (start, end, error). Bad input means all time plus a message."""
    try:
        start = _parse_date(args.get("from", ""))
        end = _parse_date(args.get("to", ""))
    except ValueError:
        return None, None, "Enter valid dates."
    if start and end and start > end:
        return None, None, "The start date must be on or before the end date."
    return start, end, None


def _month_start(today, offset):
    """Return the first day of the month `offset` months from today's."""
    year, month = divmod(today.year * 12 + today.month - 1 + offset, 12)
    return date(year, month + 1, 1)


def _presets(today, start, end):
    """Return the preset filter links, marking the one that matches the range."""
    this_month = _month_start(today, 0)
    month_end = _month_start(today, 1) - timedelta(days=1)
    ranges = [
        ("All time", None, None),
        ("This month", this_month, month_end),
        ("Last month", _month_start(today, -1), this_month - timedelta(days=1)),
        ("Last 3 months", _month_start(today, -2), month_end),
    ]
    return [
        {
            "label": label,
            "args": {
                "from": first.isoformat() if first else None,
                "to": last.isoformat() if last else None,
            },
            "active": (first, last) == (start, end),
        }
        for label, first, last in ranges
    ]


def _show_choice(args):
    """Return the requested transaction count, or the default if not offered."""
    show = args.get("show")
    return show if show in SHOW_CHOICES else DEFAULT_SHOW


def _show_options(show, date_from, date_to):
    """Return the transaction count links, keeping the date filter."""
    return [
        {
            "label": choice.capitalize(),
            "args": {
                "from": date_from,
                "to": date_to,
                "show": None if choice == DEFAULT_SHOW else choice,
            },
            "active": choice == show,
        }
        for choice in SHOW_CHOICES
    ]


def _date_filter(args):
    """Flash any input error and return the template's filter values."""
    start, end, error = _date_range(args)
    if error:
        flash(error, "error")
    return {
        "date_from": start.isoformat() if start else None,
        "date_to": end.isoformat() if end else None,
        "presets": _presets(date.today(), start, end),
    }


def _current_user(message):
    """Return (user, None), or (None, a redirect to login) if not signed in."""
    user_id = session.get("user_id")
    if not user_id:
        flash(message, "error")
        return None, redirect(url_for("login"))
    user = get_user_by_id(user_id)
    if user is None:
        session.clear()
        return None, redirect(url_for("login"))
    return user, None


@app.route("/profile")
def profile():
    user, response = _current_user("Please sign in to view your profile.")
    if response:
        return response

    user_id = user["id"]
    joined = user["created_at"]
    show = _show_choice(request.args)
    filters = _date_filter(request.args)
    date_from, date_to = filters["date_from"], filters["date_to"]
    limit = None if show == "all" else int(show)
    recent = get_recent_expenses(user_id, limit, date_from, date_to)

    return render_template(
        "profile.html",
        user=user,
        member_since=f"{datetime.fromisoformat(joined):%B %Y}" if joined else None,
        initials="".join(w[0] for w in user["name"].split()[:2]).upper() or "?",
        recent=[_ledger_entry(row) for row in recent],
        # left out of links at the default, to keep URLs clean
        show_arg=None if show == DEFAULT_SHOW else show,
        show_options=_show_options(show, date_from, date_to),
        # tells an empty period apart from an account with no expenses at all
        has_expenses=has_expenses(user_id),
        **filters,
        **_spending_summary(get_category_totals(user_id, date_from, date_to)),
    )


@app.route("/analytics")
def analytics():
    _, response = _current_user("Please sign in to view analytics.")
    if response:
        return response
    return render_template("analytics.html")


def _parse_amount(value):
    """Return a finite Decimal, or None if the text is not one."""
    try:
        amount = Decimal(value)
    except InvalidOperation:
        return None
    return amount if amount.is_finite() else None


def _decimal_places(number):
    """Count decimal places, ignoring trailing zeros. Exact: nothing is rounded."""
    _, digits, exponent = number.as_tuple()
    text = "".join(map(str, digits))
    return max(0, -(exponent + len(text) - len(text.rstrip("0"))))


def _expense_error(amount, category, day, description):
    """Return the first form error message, or None if the input is valid."""
    number = _parse_amount(amount)
    if number is None:
        return "Enter an amount."
    if number < MIN_AMOUNT or _decimal_places(number) > 2:
        return (
            f"Enter an amount of at least {format_inr(MIN_AMOUNT)}, "
            "with no more than 2 decimal places."
        )
    if number > MAX_AMOUNT:
        return f"Amount cannot be more than {format_inr(MAX_AMOUNT)}."
    if category not in CATEGORIES:
        return "Choose a category."
    try:
        parsed = _parse_date(day)
    except ValueError:
        parsed = None
    if parsed is None:
        return "Enter a valid date."
    if parsed > date.today():
        return "Date cannot be in the future."
    if len(description) > MAX_DESCRIPTION:
        return f"Description cannot be longer than {MAX_DESCRIPTION} characters."
    return None


def _amount_to_store(text):
    """Convert an already validated amount for the database."""
    return float(_parse_amount(text))


def _expense_form_values(form):
    """Return the submitted expense fields, named as _expense_error expects."""
    return {
        "amount": form.get("amount", "").strip(),
        "category": form.get("category", ""),
        "day": form.get("date", "").strip(),
        "description": form.get("description", "").strip(),
    }


def _render_expense_form(template, values, status, **context):
    """Render the add or edit form with the values to show in it."""
    return (
        render_template(
            template,
            categories=CATEGORIES,
            today=date.today().isoformat(),
            min_amount=MIN_AMOUNT,
            max_description=MAX_DESCRIPTION,
            **values,
            **context,
        ),
        status,
    )


@app.route("/expenses/add", methods=["GET", "POST"])
def add_expense():
    user, response = _current_user("Please sign in to add an expense.")
    if response:
        return response

    values = {
        "amount": "",
        "category": "",
        "day": date.today().isoformat(),
        "description": "",
    }
    status = 200
    if request.method == "POST":
        values = _expense_form_values(request.form)
        error = _expense_error(**values)
        if error is None:
            create_expense(
                user["id"],
                _amount_to_store(values["amount"]),
                values["category"],
                values["day"],
                values["description"],
            )
            flash("Expense saved.", "success")
            return redirect(url_for("profile"))
        flash(error, "error")
        status = 400

    return _render_expense_form("add_expense.html", values, status)


@app.route(f"/expenses/<int(max={MAX_ID}):id>/edit", methods=["GET", "POST"])
def edit_expense(id):
    user, response = _current_user("Please sign in to edit an expense.")
    if response:
        return response
    expense = get_expense(id, user["id"])
    if expense is None:
        abort(404)

    values = {
        "amount": f"{expense['amount']:.2f}",
        "category": expense["category"],
        "day": expense["date"],
        "description": expense["description"] or "",
    }
    status = 200
    if request.method == "POST":
        values = _expense_form_values(request.form)
        error = _expense_error(**values)
        if error is None:
            updated = update_expense(
                id,
                user["id"],
                _amount_to_store(values["amount"]),
                values["category"],
                values["day"],
                values["description"],
            )
            if not updated:
                abort(404)
            flash("Expense updated.", "success")
            return redirect(url_for("profile"))
        flash(error, "error")
        status = 400

    return _render_expense_form("edit_expense.html", values, status, expense_id=id)


@app.route(f"/expenses/<int(max={MAX_ID}):id>/delete", methods=["POST"])
def delete_expense(id):
    user, response = _current_user("Please sign in to delete an expense.")
    if response:
        return response
    if not remove_expense(id, user["id"]):
        abort(404)
    flash("Expense deleted.", "success")
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=5001)
