# Plan: Edit Expense (spec 07, Step 7)

Branch: `feature/edit-expense`. Source: `.claude/specs/07-edit-expense.md`.

## Steps
1. Save this plan as `.claude/plans/07-edit-expense.md`.
2. Renumber in `CLAUDE.md`: edit becomes Step 7, delete becomes Step 8.
3. Match that numbering in the delete stub's text in `app.py` and in spec 07 (lines 7 and 91). Older specs and plans stay as historical records.
4. `database/db.py`: add `get_expense` and `update_expense`, both filtering on `id` and `user_id`.
5. Move the form fields from `add_expense.html` into `_expense_form.html`, keeping the markup and field order the same.
6. Add `edit_expense.html`, loading `add_expense.css`, with "Save changes" and "Cancel".
7. `app.py`: replace the edit stub with GET and POST.
   - Check sign-in first, then return 404 for a missing or another user's expense.
   - Prefill the amount with 2 decimals and a blank description for `NULL`.
   - Validate with `_expense_error`; return 400 and keep typed values on failure.
   - On success, flash `Expense updated.` and redirect to the profile.
8. `app.py`: pass `id` through `_ledger_entry`.
9. `profile.html`: add an "Edit" column after Amount, so existing column-based tests still hold. Give each link an accessible name built from the title and date.
10. `profile.css`: space the new column and give it its own place in the phone layout (520px and below).
11. Mark both edit routes implemented in `CLAUDE.md`.

## Verification
- Write `tests/test_edit_expense.py` from the spec's definition of done.
- Run the full `pytest` suite, then have a subagent verify the results.
- Check add, edit and profile at 390px, about 780px and desktop, in light and dark.

## Not included
Delete, a full expense list and CSRF protection. No commit or push until you ask.
