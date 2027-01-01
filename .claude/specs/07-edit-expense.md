# Spec: Edit Expense

## Overview
Signed-in users can correct an expense they already saved: its amount, category,
date or description. Since spec 06 users can add expenses, but a typo stays in
their totals for good. This replaces the `GET /expenses/<id>/edit` stub.
This is Step 7 in `CLAUDE.md`.

## Depends on
- 1: database setup (`expenses` table, `CATEGORIES`)
- 02 and 03: registration, login and logout (session)
- 04: profile page (where the edit links live and where saving returns to)
- 05: date filter (affects which expenses are listed, and so can be edited)
- 06: add expense (form, validation helper and styles that editing reuses)

## Routes
- `GET /expenses/<id>/edit`: show the form filled with the saved values (logged-in)
- `POST /expenses/<id>/edit`: validate, update, redirect to `/profile` (logged-in)

A signed-out visitor, or a session whose user no longer exists, is redirected
to `/login` for both methods, before the expense is looked up.

An expense that does not exist and an expense that belongs to another user both
return `abort(404)`, for both methods, so ids reveal nothing.

## Database changes
No schema changes. Add two helpers in `database/db.py`:
- `get_expense(expense_id, user_id)`: the row, or `None` if this user has no
  expense with that id
- `update_expense(expense_id, user_id, amount, category, day, description)`:
  updates one row, commits, closes the connection and returns `True` if a row
  changed. A blank description is stored as `NULL`. `id`, `user_id` and
  `created_at` never change.

Both filter on `id = ? AND user_id = ?`.

## Templates
- **Create:**
  - `templates/edit_expense.html`: heading "Edit expense", button "Save changes",
    "Cancel" link to `/profile`
  - `templates/_expense_form.html`: the fields shared by add and edit
- **Modify:**
  - `templates/add_expense.html`: use the shared fields, with no visible change
  - `templates/profile.html`: an "Edit" link on each row of Recent Transactions,
    with an accessible name that identifies the expense

## Form values
- Amount is shown with exactly 2 decimal places (`45.00`), with no ₹ or commas
- A `NULL` description is shown as an empty field
- Autofocus stays on the amount field

## Validation
The same rules, order and messages as spec 06, using `_expense_error`. On failure
the form is shown again with status 400 and the values the user typed, and the
saved expense is unchanged.

## Files to change
- `app.py`: replace the stub, move the route out of the placeholder section, and
  pass each expense's id through `_ledger_entry`
- `database/db.py`: add `get_expense` and `update_expense`
- `templates/add_expense.html`
- `templates/profile.html`
- `static/css/profile.css`: only if the edit link needs it
- `CLAUDE.md`: route table (`GET` and `POST /expenses/<id>/edit`)

## Files to create
- `templates/edit_expense.html`
- `templates/_expense_form.html`
- `tests/test_edit_expense.py`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables; never hardcode hex values
- All templates extend `base.html` (the `_expense_form.html` partial is included,
  not a page)
- DB logic only in `database/db.py`
- `url_for()` for every internal link and form action
- Take `user_id` from the session only, never from the form or URL
- Reuse `_expense_error` and `add_expense.css`; do not copy the validation
- The page must work without JavaScript
- On success, flash `Expense updated.` and redirect to `url_for("profile")` with
  no date filter
- Do not implement the delete route

## Out of scope
- Deleting expenses (Step 8).
- A separate expense list page. The profile lists the 10 newest expenses in the
  chosen period by default; `?show=all` lists every one.
- CSRF protection. It should be added to all forms together. Until then,
  `SESSION_COOKIE_SAMESITE = "Lax"` is the only protection on this form.

## Definition of done
- [ ] Signed out, `GET` and `POST` redirect to `/login` and change nothing
- [ ] A missing id and another user's id return 404 for `GET` and `POST`, and
      change nothing
- [ ] Each listed transaction has an "Edit" link to its own form
- [ ] The form shows the saved amount, category, date and description
- [ ] Saving valid changes redirects to `/profile` with "Expense updated."
- [ ] The total, category breakdown and list reflect the change, and no new
      expense is created
- [ ] Clearing the description works
- [ ] Each validation rule shows its message, keeps the typed values and leaves
      the expense unchanged
- [ ] "Cancel" returns to the profile without changing anything
- [ ] The add expense page looks and works as before
- [ ] At 390px nothing scrolls sideways, and the pages are readable in dark mode
- [ ] `pytest` passes
