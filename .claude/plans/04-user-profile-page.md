# Plan: User Profile Page (`.claude/specs/04-user-profile-page.md`)

## Decisions on gaps in the spec

- **Order:** spend strip follows `CATEGORIES` order; legend is largest first.
- **Unknown category:** coloured as "Other", name shown as stored.
- **No description:** the category is the title and the line below shows only the date.
- **Login and register:** keep the current layout and convert colours only.
- **Landing bars:** move the three inline widths and colours into CSS classes.
- **Redirects:** only a successful sign-in goes to `/profile`; signed-in visits to `/login` and `/register` still go to `/`.
- **Tests:** add `tests/test_profile.py`, which the spec does not list.

## Steps

1. Save this plan as `.claude/plans/04-user-profile-page.md`.
2. Screenshot the current pages with the skill's `preview.py`, as a before image.
3. Install the design foundation:
   - Copy `assets/tokens.css` to `static/css/tokens.css`.
   - `templates/base.html`: font links, `tokens.css`, `{% block styles %}`, logo in `currentColor`.
   - `static/css/style.css`: limit old `.card` rules to `.features .card`, merge `components.css`, remove `.btn-dark`, replace every hardcoded colour and the old font.
   - `templates/landing.html`: drop `btn-dark` and inline bar styles.
   - Keep the video modal's hidden rule and check nav and footer link underlines.
4. `database/db.py`: add `get_user_by_id`, `get_category_totals` and `get_recent_expenses`, all parameterised.
5. `app.py`:
   - Add the `inr` filter.
   - Implement `/profile`: sign-in check, deleted-user check, month range with December rollover, totals and shares.
   - Format dates without `%-d`, which fails on Windows.
   - Redirect a successful sign-in to `/profile`.
6. Create `templates/profile.html`: heading, month panel, legend, recent expenses, account details.
   - Include the empty and "Nothing spent this month" states.
   - Add `static/css/profile.css` only for the account block or a wide-screen layout.
7. `templates/base.html`: add the "Profile" link to the signed-in nav.
8. `CLAUDE.md`: update the route table, the `tokens.css` entry and the stale note that `db.py` is empty.

## Verification (by a subagent)

- Run the tests against a temporary database, never `spendly.db`.
- Cover every "Definition of done" item: access, redirects, month boundaries, the 5-item limit, user isolation, empty states and `₹1,24,500`.
- Screenshot all pages at phone and desktop width, light and dark, including form errors and both empty states.
- Start the app on port 5001.

## Known limits

- Google Fonts contacts Google and the privacy page does not say so; self-hosting is the alternative.
- Seed data can be future-dated early in a month.
- No "Add expense" button until Step 7.
