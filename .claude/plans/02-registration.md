# Plan: Registration (`.claude/specs/02-registration.md`)

## Spec conflicts, and how this plan settles them
- Success: the rules say flash and go to `/login`, the checklist says `/login?registered=1`. Use **flash**.
- Errors: flash them, re-render the form, and keep the checklist's status codes (400, or 409 for a duplicate email).
- `abort(405)`: leave it out. Flask already returns 405 for methods the route doesn't list.
- `login.html` is missing from "Files to change" but must show the success message, so change it.
- Not in the checklist: add a `confirm_password` field, with the message "Passwords do not match." (400).

## Steps
1. `database/db.py`: add `create_user(name, email, password)`.
   - Check `lower(email)`, hash, insert, commit, and always close the connection.
   - Return the new id, or `None` for a duplicate (including `IntegrityError`).
2. `app.py`: import `flash`, `redirect`, `request`, `url_for` and `create_user`.
   - Set a hardcoded dev `app.secret_key`, as the spec asks.
   - `/register` accepts GET and POST. Trim name and email, and lowercase the email.
3. Validate in this order, stopping at the first failure:
   - all four fields filled, valid email, password of 8+ characters, passwords match, email not taken.
4. On success, flash "Account created. Please sign in." and redirect with `url_for('login')`.
5. `register.html`: add the confirm field and message block, and refill name and email (never passwords).
6. `login.html`: add the same message block.
7. `style.css`: add `:root` color variables, `.form-error` and `.form-success`. Leave existing rules alone.
8. `CLAUDE.md`: add `POST /register` to the route table.

## Verification (by a subagent)
- Point `DB_PATH` at a temporary database before importing `app`, so `spendly.db` is untouched.
- Exercise every checklist case with Flask's test client, plus the password mismatch.
- Start the app on port 5001 and check the styling of both pages.

## Not included
- Login handling (`POST /login` still returns 405), automatic sign-in, CSRF protection and test files.
