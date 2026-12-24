# Spec: User Profile Page

## Overview

Replace the `/profile` stub with a real page for the signed-in user. It shows the account details (name, email, member since), then answers "how much have I spent, and where did it go?" with all-time totals, the most recent transactions and a breakdown by category. This is the first page that shows a user their own data, and the first that requires sign-in. It is read-only: adding, editing and deleting expenses come in Steps 7–9.

## Depends on

- Step 01 — Database setup (`users` and `expenses` tables, `get_db()`, `CATEGORIES`)
- Step 02 — Registration (`app.secret_key`, flashed messages)
- Step 03 — Login and Logout (`session["user_id"]`, `session["user_name"]`, signed-in nav)

## Routes

No new paths. Changes to existing routes:

- `GET /profile` — render the signed-in user's profile (replaces the stub) — logged-in
- `POST /login` — on success, redirect to `/profile` instead of `/` (Step 03 used `/` only because `/profile` was a stub) — public

### `GET /profile`

1. If there is no `session["user_id"]`, flash "Please sign in to view your profile." (category `error`) and `redirect(url_for("login"))`
2. Load the user with `get_user_by_id()`. If the row no longer exists, call `session.clear()` and redirect to `url_for("login")`
3. Load the all-time category totals and the 8 most recent expenses, using only the id from the session, never one from the URL or form
4. Render `profile.html`

## Database changes

No database changes. `users` already has `name`, `email` and `created_at`; `expenses` already has `user_id`, `amount`, `category`, `date`, `description` and `created_at`.

New helpers in `database/db.py`. Each opens a connection with `get_db()` and closes it (`try` / `finally`):

- `get_user_by_id(user_id)` — returns `id`, `name`, `email`, `created_at` (not `password_hash`), or `None`
- `get_category_totals(user_id)` — all-time rows of `category`, `total` (`SUM(amount)`) and `count`, largest total first
- `get_recent_expenses(user_id, limit=5)` — `id`, `amount`, `category`, `date`, `description`, ordered by `date DESC, id DESC`

## Page content

In this order on a phone:

1. Account card: initials avatar, name, email and "Member since <Month YYYY>"
2. Three stat cards: total spent, number of transactions and top category (all time)
3. Recent Transactions: a table of up to 8, newest first, with date, description, category and amount
4. By Category: each category with its amount and a bar sized against the largest

On phones each transaction is stacked so the amount is always visible without sideways scrolling.

On wide screens the stat cards sit in a row and items 3 and 4 sit side by side.

States:

- **No expenses at all:** one empty-state block in place of items 2–4, with no cards of zeros
- **Missing description:** show the category, never the text "None"

There is no "Add expense" button yet, because `/expenses/add` is still a stub. Step 7 adds it.

## Templates

- **Create:** `templates/profile.html`
- **Modify:**
    - `templates/base.html` — add a "Profile" link to the signed-in nav; add the font and `tokens.css` links and a `{% block styles %}`; set `class="brand-mark"` on the logo and use `currentColor` in place of its hex values
    - `templates/landing.html` and any other template with inline or hardcoded colours — convert to tokens or classes

## Design foundation

The page uses the variables in `static/css/tokens.css`, installed following "Installing the foundation" in `.claude/skills/frontend-design/SKILL.md`. This restyles the existing pages too, so they must be checked afterwards. For layout and markup, follow `references/pages.md` ("Profile / dashboard") and `references/design-system.md` in the same skill, for the shared styles. The page layout is the one under "Page content", not the skill's profile recipe.

## Files to change

- `app.py` — implement `/profile` and move it out of the placeholder section; add the `inr` template filter; change the post-login redirect; import the new helpers
- `database/db.py` — add the three helpers
- `templates/base.html`
- `templates/landing.html`
- `templates/login.html`, `templates/register.html`, `templates/terms.html`, `templates/privacy.html` — only where the foundation needs it
- `static/css/style.css` — merge the shared components and convert colours to tokens
- `CLAUDE.md` — mark `GET /profile` implemented; update the `POST /login` redirect; add `tokens.css` to the architecture tree

## Files to create

- `templates/profile.html`
- `static/css/tokens.css` — copied from the skill's `assets/`
- `static/css/profile.css` — only if the page needs styles that the shared components lack

## New dependencies

No new dependencies. The design foundation loads the Anek Latin font from Google Fonts, so visitors' browsers contact Google.

## Rules for implementation

- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug; never pass `password_hash` to the profile page
- Use CSS variables — never hardcode hex values; colour values live only in `tokens.css`
- All templates extend `base.html`
- DB logic lives in `database/db.py` only; routes live in `app.py` only
- Use `url_for()` for every internal link and redirect
- Format money with the `inr` filter (₹, Indian digit grouping)
- No `<style>` tags or `style=""` attributes, except to pass a data value as a CSS property (category bar width)
- Vanilla JS only, and the page must work without JavaScript
- Do not implement the expense routes
- Keep the app on port 5001

## Definition of done

- [ ] Signed out, `/profile` redirects to `/login` and shows "Please sign in to view your profile."
- [ ] Signing in as `demo@spendly.com` / `demo123` lands on `/profile`
- [ ] The nav shows a "Profile" link only when signed in
- [ ] The page shows the user's name, email and member-since month
- [ ] The total, transaction count, top category and category amounts cover all of the user's expenses and match the database
- [ ] At most 8 recent transactions show, newest first
- [ ] A newly registered account sees the empty state, with no zero totals
- [ ] One user never sees another user's expenses
- [ ] A session for a deleted user redirects to `/login` without a 500
- [ ] `124500` displays as `₹1,24,500`
- [ ] At 390px wide nothing scrolls sideways, and the page is readable in light and dark mode
- [ ] `/`, `/login`, `/register`, `/terms` and `/privacy` still work and look right after the restyle
- [ ] The app starts without errors on port 5001
