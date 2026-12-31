# Plan: Add Expense (spec 06)

Branch: `feature/add-expense`. Source: `.claude/specs/06-add-expense.md`.

## Steps
1. Save this plan as `.claude/plans/06-add-expense.md`.
2. `database/db.py`: add `create_expense(user_id, amount, category, day, description)`.
   Parameterised insert, commit, close, return the new id; blank description becomes `NULL`.
3. `app.py`: add `_parse_amount` using `Decimal`, so `nan`, `inf` and a third decimal place are rejected.
4. `app.py`: add `_expense_error`, which returns the first failing message in the spec's order.
   Reuse `_parse_date`, treating blank as invalid, and reject dates after `date.today()`.
5. `app.py`: replace the stub with a `GET`/`POST` route above the placeholder section.
   - Same sign-in and deleted-user checks as `/profile`, run before any form handling.
   - `user_id` comes from the session only.
   - Failure: flash, re-render with typed values, status 400.
   - Success: flash `Expense saved.`, redirect to `/profile` with no date filter.
6. `templates/add_expense.html`: amount, category chips, date, optional description,
   "Save expense" and "Cancel", using the existing form classes.
7. `static/css/add_expense.css`: only for gaps, such as the full-width button on phones
   and a bold "Category" legend.
8. `templates/profile.html`: one "Add expense" button below the flashes, so it shows in all three states.
9. `CLAUDE.md`: update the route table for `GET` and `POST /expenses/add`.

## Verification
- `tests/test_add_expense.py`, written from the spec: access, each validation rule,
  saving with and without a description, and the button in all three profile states.
- Run the full suite, then have the test-runner subagent confirm it.
- Preview the form and an error state at phone and desktop width, light and dark.
  If screenshots fail again, I'll say it was not checked visually.

## Not included
CSRF protection, edit and delete. No new packages. No commit or push unless you ask.
