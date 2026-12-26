# Plan: Date filter for the profile page (Step 05)

Spec: `.claude/specs/05-date-filter-profile.md`

## Steps
1. `database/db.py`: add optional `start` / `end` to `get_category_totals` and `get_recent_expenses`.
   - Fixed SQL: `AND (? IS NULL OR date >= ?) AND (? IS NULL OR date <= ?)`.
2. `app.py`: add small helpers outside the route.
   - `_parse_date`: blank is open-ended; only a real `YYYY-MM-DD` date is accepted.
   - `_date_range`: invalid or reversed input gives all time plus an error message.
   - `_month_start` and `_presets`: the four periods and which one is active, safe across year ends.
3. `profile()`: after the sign-in checks, parse the range, flash any error, pass it to the helpers.
   - If the range is empty, an unfiltered query tells "no expenses at all" from "none in this period".
4. `templates/profile.html`: preset links, a GET From / To form and the empty-period state.
   - Show flashed messages here; the page does not render them today.
5. `static/css/profile.css`: wrapping rows, active preset style, date inputs that fit 390px.
   - Reuse `.card`, `.field` and `.btn`; colours come from tokens only.
6. `CLAUDE.md`: note the filter on the `GET /profile` row.

## Verification
- New `tests/test_date_filter.py`: inclusive and one-sided bounds, year-end and leap-year presets.
- Also: bad and reversed dates, empty states, user isolation, signed-out redirect.
- A subagent runs `pytest`, including the existing profile tests.
- Visual check at 390px, in light and dark mode.

## Choices to confirm
- After invalid input, the fields clear and "All time" is marked active.
- Unpadded dates such as `2026-1-5` are rejected.
- The headings "Total spent" and "Recent Transactions" stay as they are.
