# Spec: Add Expense

## Overview
Signed-in users can record a spend: amount, category, date and an optional
description. Until now the only expenses in the app are seeded ones, so a new
account has nothing to show on its profile. This replaces the
`GET /expenses/add` stub and is the first form that writes expense data.
`CLAUDE.md` and spec 04 call this route "Step 7"; this is spec file 06.

## Depends on
- 1: database setup (`expenses` table, `CATEGORIES`)
- 02 and 03: registration, login and logout (session)
- 04: profile page (where the button lives and where saving returns to)
- 05: date filter (affects what is visible after saving)

## Routes
- `GET /expenses/add`: show the empty form, date set to today (logged-in)
- `POST /expenses/add`: validate, save, redirect to `/profile` (logged-in)

A signed-out visitor, or a session whose user no longer exists, is redirected
to `/login` for both methods, the same way `/profile` does it. Nothing is saved.

## Database changes
No schema changes. Add one helper in `database/db.py`:
`create_expense(user_id, amount, category, day, description)`, which inserts
one row, commits, closes the connection and returns the new id. A blank
description is stored as `NULL`.

## Templates
- **Create:** `templates/add_expense.html`, using `.page .page-narrow` and, in this order:
  1. Amount: the largest field, ₹ prefix, `type="number"`, `step="0.01"`,
     `min="0.01"`, `inputmode="decimal"`, autofocus (`.field .field-amount`)
  2. Category: radio chips built from `CATEGORIES` (`.chips` / `.chip`)
  3. Date: `type="date"`, default today, `max` today
  4. Description: labelled optional, `maxlength="200"`
  5. "Save expense" button (full width on phones) and a "Cancel" link to `/profile`
- **Modify:** `templates/profile.html`: add an "Add expense" button that shows in
  every state (normal, no expenses yet, empty date range).

## Validation
Checked on the server, in this order, showing the first failure:

| Field | Rule | Message |
|---|---|---|
| Amount | required, a finite number (reject `nan`, `inf`) | Enter an amount. |
| Amount | at least 0.01, at most 2 decimal places | Enter an amount of at least ₹0.01, with no more than 2 decimal places. |
| Amount | at most 1,00,00,000 | Amount cannot be more than ₹1,00,00,000. |
| Category | one of `CATEGORIES` | Choose a category. |
| Date | required, real `YYYY-MM-DD` date | Enter a valid date. |
| Date | not after today | Date cannot be in the future. |
| Description | optional, trimmed, at most 200 characters | Description cannot be longer than 200 characters. |

On failure the form is shown again with status 400 and everything the user typed
still filled in.

## Files to change
- `app.py`: replace the stub and move the route out of the placeholder section
- `database/db.py`: add `create_expense`
- `templates/profile.html`: "Add expense" button
- `static/css/style.css` or `static/css/profile.css`: only if the button or form needs it
- `CLAUDE.md`: route table (`GET` and `POST /expenses/add`)

## Files to create
- `templates/add_expense.html`
- `static/css/add_expense.css`: only if the shared form styles are not enough
- `tests/test_add_expense.py`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables; never hardcode hex values
- All templates extend `base.html`
- DB logic only in `database/db.py`
- `url_for()` for every internal link and form action
- Take `user_id` from the session only, never from the form
- Keep validation in a helper so the route stays small, as the other forms do
- Use `date.today()` through the `date` imported in `app.py`, so tests can freeze it
- Reuse the existing form classes; the page must work without JavaScript
- On success, flash `Expense saved.` and redirect to `url_for("profile")` with no
  date filter, so the filter cannot hide the new expense
- Do not implement the edit or delete routes

## Out of scope
- CSRF protection. No form in the app has it yet; it should be added to all forms
  together as a separate task.
- Editing and deleting expenses (Steps 8 and 9).

## Definition of done
- [ ] Signed out, `GET` and `POST /expenses/add` redirect to `/login` and save nothing
- [ ] Signed in, the form shows all seven categories and today's date
- [ ] Saving a valid expense redirects to `/profile` with "Expense saved."
- [ ] The new expense is counted in the total and category breakdown, and is listed
      if it is among the most recent
- [ ] Saving with no description works
- [ ] Each rule in the validation table shows its message, keeps the typed values
      and saves nothing
- [ ] The "Add expense" button appears on the profile in all three states
- [ ] "Cancel" returns to the profile without saving
- [ ] At 390px nothing scrolls sideways, and the page is readable in dark mode
- [ ] `pytest` passes
