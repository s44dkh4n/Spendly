import re
from datetime import date, datetime

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import (
    CATEGORIES,
    create_user,
    get_category_totals,
    get_db,  # noqa: F401  (used in later steps)
    get_recent_expenses,
    get_user_by_email,
    get_user_by_id,
    init_db,
    seed_db,
)

app = Flask(__name__)
app.secret_key = "spendly-dev-secret-key"  # development only; signs sessions and flashes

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


def _month_summary(rows):
    """Turn category total rows into what the month panel and legend show."""
    total = sum(row["total"] for row in rows)
    categories = [
        {
            "name": row["category"],
            "total": row["total"],
            "css": _category_class(row["category"]),
            "share": round(row["total"] / total * 100) if total else 0,
        }
        for row in rows
    ]
    order = [name.lower() for name in CATEGORIES]
    return {
        "total": total,
        "count": sum(row["count"] for row in rows),
        "categories": categories,  # largest first, for the legend
        "strip": sorted(categories, key=lambda c: order.index(c["css"])),
    }


def _ledger_entry(row):
    day = date.fromisoformat(row["date"])
    date_label = f"{day.day} {day:%b %Y}"  # %-d is not available on Windows
    description = (row["description"] or "").strip()
    return {
        "amount": row["amount"],
        "css": _category_class(row["category"]),
        "title": description or row["category"],
        "category": row["category"],
        "date": date_label,
    }


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    if not user_id:
        flash("Please sign in to view your profile.", "error")
        return redirect(url_for("login"))
    user = get_user_by_id(user_id)
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    rows = get_category_totals(user_id, "0000-01-01", "9999-12-31")  # all time
    joined = user["created_at"]

    return render_template(
        "profile.html",
        user=user,
        member_since=f"{datetime.fromisoformat(joined):%B %Y}" if joined else None,
        initials="".join(w[0] for w in user["name"].split()[:2]).upper() or "?",
        recent=[_ledger_entry(row) for row in get_recent_expenses(user_id, 8)],
        **_month_summary(rows),
    )


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — implemented in later steps                     #
# ------------------------------------------------------------------ #

@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
