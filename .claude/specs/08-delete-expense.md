# Spec: Delete Expense

## Overview
Signed-in users can remove an expense they no longer want counted, such as a
duplicate or one entered by mistake. Since spec 07 users can correct an expense
but cannot get rid of it. This replaces the `/expenses/<id>/delete` stub and is
Step 8 in `CLAUDE.md`, the last stub route.

Each row of Recent Transactions on the profile page has a "Delete" control next
to "Edit". It takes two clicks: "Delete", then "Yes, delete it". The
confirmation is a pop-up over the page, not inside the card. It uses the HTML
`popover` attribute, so it needs no JavaScript and no extra page.

## Depends on
- 1: database setup (`expenses` table)
- 02 and 03: registration, login and logout (session)
- 04: profile page (where the Edit links are and where deleting returns to)
- 06: add expense (the route id limit, `MAX_ID`, and form styles)
- 07: edit expense (the Edit link that Delete sits beside)

## Routes
- `POST /expenses/<id>/delete`: delete the expense, redirect to `/profile`
  (logged-in)

The route accepts POST only, replacing the stub's `GET`. A `GET` returns 405 and
changes nothing.

A signed-out visitor, or a session whose user no longer exists, is redirected to
`/login` before the expense is looked up.

An expense that does not exist and an expense that belongs to another user both
return `abort(404)`, so ids reveal nothing. Submitting the same delete twice
returns 404 the second time.

The route uses the same `<int(max={MAX_ID}):id>` converter as the edit route.

## Database changes
No schema changes. Add one helper in `database/db.py`:
- `delete_expense(expense_id, user_id)`: deletes the row matching
  `id = ? AND user_id = ?`, commits, closes the connection and returns `True` if
  a row was deleted.

The route function in `app.py` is also named `delete_expense`, so the helper must
not be imported under a name that the route overwrites. Import the module's
helper with an alias (`delete_expense as remove_expense`) and keep the endpoint
name `delete_expense`.

The delete is permanent: there is no soft delete and no undo.

## Templates
- **Create:** none
- **Modify:**
  - `templates/profile.html`: in each row's actions cell, after "Edit", a
    "Delete" button, with an accessible name that identifies the expense. It
    opens a `popover` centred over a dimmed page, holding a "Cancel" button, the message "Are you sure you want to
    delete this expense?", the expense's amount, category and date (expenses have
    no time of day) and a `method="post"` form with a "Yes, delete it" button
    (`btn btn-danger`). The edit page has no delete control.

## Files to change
- `app.py`: replace the stub, move the route out of the placeholder section and
  remove that section's heading, as no stubs remain
- `database/db.py`: add `delete_expense`
- `templates/profile.html`
- `static/css/profile.css`: the row actions
- `CLAUDE.md`: route table (`POST /expenses/<id>/delete`, implemented)

## Files to create
- `tests/test_delete_expense.py`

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
- Take `user_id` from the session only, never from the form or URL
- Nothing is deleted by a `GET` request
- The page must work without JavaScript
- On success, flash `Expense deleted.` and redirect to `url_for("profile")` with
  no date filter

## Added after review
- The pop-up also shows the description, if there is one, and focus starts on
  "Cancel"
- The accessible names of "Edit" and "Delete" include the amount
- CSRF protection on every POST form: a POST without the session's token gets a
  400 and changes nothing. This is checked before sign-in, so it applies to
  signed-out visitors too

## Out of scope
- A delete control on the edit page, or deleting several expenses at once
- Undo, soft delete and an audit history
- Deleting user accounts

## Definition of done
- [ ] Each listed transaction shows "Delete" next to "Edit", and the confirm
      button is hidden until "Delete" is clicked
- [ ] Confirming redirects to `/profile` with "Expense deleted."
- [ ] The expense is gone from the list, and the total, count and category
      breakdown reflect that
- [ ] Only that expense is removed
- [ ] Deleting the only expense shows the "No expenses yet" state
- [ ] A `GET` to the delete URL returns 405 and deletes nothing
- [ ] Signed out, a `POST` redirects to `/login` and deletes nothing
- [ ] A missing id and another user's id return 404 and delete nothing
- [ ] An expense dated in the future (possible with seed data) can be deleted
- [ ] The edit page looks and works as before
- [ ] With JavaScript off, deleting still works
- [ ] At 390px nothing scrolls sideways, and the control is readable in dark mode
- [ ] `pytest` passes
