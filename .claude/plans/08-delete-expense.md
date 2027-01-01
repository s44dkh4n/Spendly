# Plan: Step 8, delete expense

Follows `.claude/specs/08-delete-expense.md`, on branch `feature/delete-expense`.

## Build
1. `database/db.py`: add `delete_expense(expense_id, user_id)` after `update_expense`.
   It filters on both ids and returns `cursor.rowcount == 1`.
2. `app.py`: import it as `remove_expense`, so the route name does not overwrite it.
3. `app.py`: replace the stub with a POST-only route after `edit_expense`, using
   `<int(max={MAX_ID}):id>`.
   - Check sign-in first ("Please sign in to delete an expense.").
   - `abort(404)` if nothing was deleted; otherwise flash "Expense deleted." and
     redirect to the profile.
   - Remove the "Placeholder routes" heading.
4. `templates/profile.html`: a "Delete" button next to "Edit" on each row,
   opening a pop-up (HTML `popover`) over the page,
   holding an "Are you sure" message with the amount, category and date, and its
   own POST form and red button. Nothing on the edit page.
5. `static/css/profile.css`: lay out the row actions, existing variables only.
6. `CLAUDE.md`: update the route table and the CSRF note.
7. Update the spec (delete sits in the transaction rows) and the delete recipe in the
   design skill's `references/pages.md`, so both match what is built.

## Test
8. New `tests/test_delete_expense.py`, following `test_edit_expense.py`:
   - success, only that row removed, totals updated, empty state, future-dated row
   - signed out, deleted user, another user's id, missing or oversized id,
     second submit, GET returns 405
   - each row's confirmation is closed by default, and the edit page has none
9. A subagent runs `pytest` and verifies the results.
10. Check the running app: 390px width, dark mode, no reliance on JavaScript.

Not included: bulk delete, undo, and nothing else.

## After review
- Description in the pop-up, focus on "Cancel", amount in the Edit and Delete labels.
- CSRF token on every POST form, with `tests/test_csrf.py`.
