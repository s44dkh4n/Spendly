# Page recipes

Order is the order on a phone. Check `database/db.py` for what data actually exists.

## Profile / dashboard (`/profile`)
Job: how much this month, and on what.
1. `.page-head`: the user's name or the month; primary action "Add expense"
2. `.note-panel`: month total, expense count, spend strip
3. Category legend
4. Recent expenses (`.ledger`), newest first
5. Account details (email, member since) last and small; they are not why people visit

Empty: no panel of zeros. One `.empty` block with "Add expense".

## Add / edit expense (`/expenses/add`, `/expenses/<id>/edit`)
Job: record a spend in a few seconds, one-handed. Use `.page .page-narrow`.
1. Amount first and largest: `.field .field-amount` with a ₹ prefix, `inputmode="decimal"`, `type="number" step="0.01" min="0.01"`, autofocus on add
2. Category chips from `CATEGORIES`
3. Date, defaulting to today
4. Description, optional and labelled so
5. "Save expense" (full width on phones) and a quiet "Cancel" link

After an error, keep everything the user typed. Edit is the same template, prefilled.

## Delete (`/expenses/<id>/delete`)
A link must never delete. The route is POST only, and there is no confirmation page: each transaction row has a "Delete" button next to "Edit" that opens a `popover` over the page, asking "Are you sure you want to delete this expense?" with the amount, category, date and any description (focus starts on Cancel), then a `method="post"` form and a `.btn-danger` "Yes, delete it". "Cancel", Escape or a click outside keeps the expense.

## Sign in / register
Job: get in. `.page .page-narrow` with a `.card`, fields as `.field`, a full-width button, and the switch link underneath. Add `autocomplete` (`name`, `email`, `current-password`, `new-password`). Keep the existing field names, flash messages and validation attributes; the routes and tests depend on them. No note panel or decoration.

## Landing (`/`)
Job: show what Spendly gives you, then invite sign-up. The hero is a real-looking `.note-panel` with spend strip and legend, the product itself, not a browser-window mockup or a row of three feature cards. Keep the demo button, its `id` and `data-video-url` (main.js depends on them). Only promise what the app does today or the user confirms is coming.

## Legal pages
Comfortable reading width (about 68 characters), headings, nothing else.
