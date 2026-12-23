# Spec: Login and Logout

## Overview

Login and Logout let a registered user sign in to Spendly and sign out again. `login.html` already posts to `/login`, but the route only accepts `GET`, so submitting it returns **405 Method Not Allowed**, and `/logout` is still a stub. This step verifies the password against the stored hash, remembers the user in Flask's session, and makes the navigation bar reflect whether someone is signed in. Every later feature (profile and expenses) needs to know who the current user is, so it comes straight after registration.

## Depends on

- Step 01 — Database setup (`users` table, `get_db()`)
- Step 02 — Registration (`create_user()`, `app.secret_key`, flashed messages and their styles)

## Routes

No new paths. Changes to existing routes:

- `GET /login` — render the sign-in form; a signed-in user is redirected to `/` — public
- `POST /login` — check the credentials and start a session — public (**new method**)
- `GET /logout` — end the session and redirect to `/login` (replaces the stub) — public
- `GET /register`, `POST /register` — a signed-in user is redirected to `/` — public

### `POST /login`

1. Read `email` and `password` with `request.form.get(..., "")`
2. Trim and lowercase `email`. Do not trim or change `password`
3. If either is empty, flash "All fields are required." and re-render with status 400
4. Look the user up with `get_user_by_email()` and verify with `check_password_hash()`
5. If there is no such user or the password is wrong, flash "Invalid email or password." and re-render with status 401. The message must be the same in both cases
6. On success, call `session.clear()`, set `session["user_id"]` and `session["user_name"]`, and `redirect(url_for("landing"))`

On an error, the typed email stays filled in and the password does not. Do not apply the registration rules (email format, 8-character minimum) here, or the demo account (`demo123`) could not sign in.

### `GET /logout`

Call `session.clear()`, flash "You have been signed out.", and `redirect(url_for("login"))`. Visiting it while signed out does the same and must not fail.

The redirect after sign-in goes to the landing page because `/profile` is still a stub (Step 4).

## Database changes

No database changes. The `users` table in `database/db.py` already has `email` and `password_hash`.

One new helper in `database/db.py`:

`get_user_by_email(email)`

- Takes an already trimmed and lowercased `email`
- Runs `SELECT id, name, email, password_hash FROM users WHERE lower(email) = ?`
- Always closes the connection (`try` / `finally`)
- Returns the row, or `None` if there is no match

## Templates

- **Create:** none
- **Modify:**
    - `templates/base.html` — when `session.get("user_id")` is set, the nav shows "Signed in as {name}" and a "Sign out" link (`url_for('logout')`); otherwise it shows the current "Sign in" and "Get started" links
    - `templates/login.html` — refill the email with `value="{{ email }}"`; the message block is already there

## Files to change

- `app.py` — import `session`, `check_password_hash`, and `get_user_by_email`; accept `GET` and `POST` on `/login`; implement `/logout` and move it out of the placeholder section; redirect signed-in users away from `/login` and `/register`
- `database/db.py` — add `get_user_by_email()`
- `templates/base.html`
- `templates/login.html`
- `static/css/style.css` — add a `.nav-user` class, with its color defined as a variable in `:root`
- `CLAUDE.md` — update the route table for `POST /login` and `GET /logout`

## Files to create

None.

## New dependencies

No new dependencies. `session` comes with Flask and `check_password_hash` with werkzeug.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug; compare only with `check_password_hash`
- Use CSS variables — never hardcode hex values in new rules
- All templates extend `base.html`
- DB logic lives in `database/db.py` only
- Routes live in `app.py` only, no blueprints
- Use `url_for()` for every internal link and redirect
- Store only `user_id` and `user_name` in the session, never the password or its hash
- Use Flask's built-in `session`; no new packages such as Flask-Login
- Keep the existing development `secret_key`
- Do not implement `/profile` or the expense routes, and do not add login protection to them in this step
- Keep the app on port 5001

## Definition of done

- [ ] Submitting the sign-in form no longer returns 405
- [ ] `demo@spendly.com` / `demo123` signs in and lands on `/`
- [ ] A newly registered account can sign in
- [ ] The email works in any letter case and with surrounding spaces
- [ ] After sign-in, the nav shows the user's name and "Sign out" on every page, and no "Sign in" or "Get started" links
- [ ] A wrong password and an unknown email both show "Invalid email or password." with status 401
- [ ] A blank field sent directly to the server shows "All fields are required." with status 400
- [ ] The email stays filled in after an error, and the password does not
- [ ] While signed in, visiting `/login` or `/register` redirects to `/`
- [ ] "Sign out" ends the session, shows "You have been signed out." on the sign-in page, and restores the signed-out nav
- [ ] Visiting `/logout` while signed out redirects to `/login` without an error
- [ ] The app starts without errors on port 5001
