# Spec: Date Filter for Profile Page

## Overview

The profile page (Step 04) only shows all-time figures, so a user cannot answer "what did I spend this month?". This step adds a date filter to `/profile`: a few preset periods and a custom From / To range. The selected range applies to the three stat cards, the recent transactions and the category breakdown together, so the page never mixes periods. The filter lives in the URL, works without JavaScript and is read-only.

## Depends on

- Step 01 — Database setup (`expenses.date` stored as `YYYY-MM-DD` text)
- Step 03 — Login and Logout (`session["user_id"]`)
- Step 04 — User Profile Page (`/profile`, its helpers, template and styles)

## Routes

No new routes. One existing route changes:

- `GET /profile` — accepts optional `from` and `to` query parameters — logged-in

### Query parameters

- `from`, `to` — dates as `YYYY-MM-DD`. Both bounds are inclusive.
- Either may be omitted or blank, which leaves that side open. With neither, the page shows all time, exactly as it does today.
- A value that is not a real date (`abc`, `2026-02-30`): flash "Enter valid dates." (category `error`) and show all time.
- `from` later than `to`: flash "The start date must be on or before the end date." (category `error`) and show all time.
- Invalid input returns 200, never a 500.
- The signed-out and deleted-user behaviour is unchanged and is checked first.

### Presets

Plain links that set `from` and `to`, computed on the server from today's date:

| Preset | `from` | `to` |
|---|---|---|
| All time | none | none |
| This month | 1st of the current month | last day of the current month |
| Last month | 1st of the previous month | last day of the previous month |
| Last 3 months | 1st of the month two months before the current one | last day of the current month |

A preset is marked active (`aria-current="true"`) when the applied range matches it. A custom range that matches no preset marks none.

## Database changes

No database changes. `expenses.date` is ISO text, so string comparison orders dates correctly.

Helper changes in `database/db.py`:

- `get_category_totals(user_id, start=None, end=None)`
- `get_recent_expenses(user_id, limit=5, start=None, end=None)`

`start` and `end` are ISO date strings or `None`. Existing calls keep working. The SQL stays a fixed string, for example `AND (? IS NULL OR date >= ?)`; do not build it with f-strings or concatenated values.

## Page content

The filter sits between the account card and the stat cards:

1. Preset links
2. A `method="get"` form with labelled From and To `type="date"` inputs and an "Apply" button. The inputs keep the applied values.

The account card is never affected by the filter.

States:

- **User has no expenses at all:** the existing empty state, with no filter shown
- **User has expenses, but none in the range:** the filter stays, followed by "No expenses in this period." and a link to All time. No zero-value stat cards.
- **Filtered:** total, count, top category, category bars and transactions all use the same range. The transaction list is still capped at the 8 newest in the range, while total and count cover the whole range.

## Templates

- **Create:** none
- **Modify:** `templates/profile.html` — add the filter and the "no expenses in this period" state

## Files to change

- `app.py` — read and validate `from` / `to`, compute the presets, pass the range to the helpers. Keep the parsing and preset logic in small functions outside the route.
- `database/db.py` — the optional `start` / `end` arguments
- `templates/profile.html`
- `static/css/profile.css` — filter styles
- `CLAUDE.md` — note the date filter on the `GET /profile` row

## Files to create

- `tests/test_date_filter.py`

## New dependencies

No new dependencies.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- DB logic lives in `database/db.py` only; routes live in `app.py` only
- Use `url_for()` for every internal link and the form action
- Always take the user id from the session, never from the URL
- Pass parsed dates (`.isoformat()`) to the helpers, not the raw query strings
- No JavaScript, no `<style>` tags and no new `style=""` attributes
- Follow the `frontend-design` skill for the filter markup and styles
- Keep the app on port 5001

## Definition of done

- [ ] `/profile` with no parameters looks and totals the same as before, apart from the filter
- [ ] "This month", "Last month", "Last 3 months" and "All time" each show only that period, and the active one is marked
- [ ] A custom range includes expenses dated exactly on `from` and on `to`
- [ ] Only `from`, or only `to`, filters that one side
- [ ] Total, count, top category, category amounts and transactions agree for the same range
- [ ] The date inputs still show the applied range after submitting
- [ ] A range with no expenses shows "No expenses in this period." and a way back to All time
- [ ] A newly registered account still sees the original empty state, with no filter
- [ ] Invalid or reversed dates show the matching message and all-time figures, with no 500
- [ ] One user never sees another user's expenses through any range
- [ ] Signed out, `/profile?from=2026-01-01` redirects to `/login`
- [ ] At 390px wide nothing scrolls sideways, and the filter is readable in light and dark mode
- [ ] `pytest` passes, including `tests/test_profile.py`
