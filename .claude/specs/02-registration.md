# Spec: Registration

## Overview

Implement user registration so new visitors can create a Spendly account. This step upgrades the existing stub GET /register route into a fully functional form that accepts a POST, validates input, hashes the password, and inserts a new row into the users table. On success the user is shown with a success message and then redirected to the login page. This is the entry point for all authenticated features that follow.

## Depends on

- Step 01 — Database setup (users table, get_db())

## Routes

No new paths. Changes to existing routes:

- GET /register — render registration form — public (already exists as stub, upgrade it)
- POST /register — process registration form, insert user, redirect to /login — public

## Database changes

No database changes. The `users` table in `database/db.py` already has `name`, `email` (unique), `password_hash`, and `created_at`.

One new helper in `database/db.py`:

`create_user(name, email, password)`

- Takes an already trimmed `name`, an already trimmed and lowercased `email`, and the plain-text `password`
- Opens a connection with `get_db()` and always closes it (`try` / `finally`)
- Checks for an existing account with `SELECT id FROM users WHERE lower(email) = ?` (the unique constraint alone is case-sensitive)
- Hashes the password with `generate_password_hash`, inserts the row, and commits
- Catches `sqlite3.IntegrityError`, so two simultaneous requests cannot cause a 500
- Returns the new user's `id`, or `None` if the email is already registered

## Templates
- **Modify:** templates/register.html
Change the form action to url_for('register') with method="post"
Add name attributes to all inputs: name, email, password, confirm_password
Add a block to display a flash error message (e.g. "Email already registered", "Passwords do not match")
Keep all existing visual design

## Files to change

app.py — upgrade register() to handle GET and POST; add flash + redirect logic
database/db.py — add create_user() helper
templates/register.html — wire up form action/method and flash message display

## Files to create

None.

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only — never use f-strings in SQL
- Hash passwords with werkzeug.security.generate_password_hash — never store plaintext
- app.secret_key must be set in app.py for flash() to work (use a hardcoded dev string for now)
- Server-side validation must check:
- All fields are non-empty
- password == confirm_password
- Email is not already registered (catch sqlite3.IntegrityError)
- On any validation failure, re-render the form with a flashed error message — do not redirect
- On success, flash a success message and redirect to url_for('login')
- Use abort(405) if an unsupported HTTP method reaches the route
- All templates extend base.html
- Use CSS variables — never hardcode hex values
- Use url_for() for every internal link — never hardcode URLs

## Definition of done

- [ ]  GET /register renders the registration form without errors
- [ ] A valid submission redirects to `/login?registered=1` and shows "Account created. Please sign in."
- [ ] The new row in `users` has a trimmed name, a lowercased email, and a hashed password
- [ ] Blank fields (for example, a name of only spaces) show "All fields are required." with status 400
- [ ] An invalid email sent directly to the server shows "Enter a valid email address." with status 400
- [ ] A short password sent directly to the server shows "Password must be at least 8 characters." with status 400
- [ ] Registering `DEMO@spendly.com` shows "An account with that email already exists." with status 409 and adds no row
- [ ] Name and email stay filled in after an error, and the password does not
- [ ] Error and success messages are styled
- [ ] `GET /register` and `GET /login` show no message by default
- [ ] The app starts without errors on port 5001
