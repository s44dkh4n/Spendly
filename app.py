from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import (
    create_user,
    get_db,  # noqa: F401  (used in later steps)
    get_user_by_email,
    init_db,
    seed_db,
)

app = Flask(__name__)
app.secret_key = "spendly-dev-secret-key"  # development only; signs sessions and flashes

with app.app_context():
    init_db()
    seed_db()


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
            return redirect(url_for("landing"))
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


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — implemented in later steps                     #
# ------------------------------------------------------------------ #

@app.route("/profile")
def profile():
    return "Profile page — coming in Step 4"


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
