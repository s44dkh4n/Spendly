# Plan: Login and Logout (`.claude/specs/03-login-and-logout.md`)

## Two gaps in the spec, and how this plan fills them
- The home page's "Create free account" button would still show after sign-in and just redirect back. **Hide it for signed-in users** (`landing.html`, which the spec doesn't list).
- `POST /login` while signed in isn't specified. **Redirect it to `/`**, the same as GET.

## Steps
1. `database/db.py`: add `get_user_by_email(email)`, returning the row or `None`, and always closing the connection.
2. `app.py` imports: `session`, `check_password_hash`, `get_user_by_email`.
3. `/login` (GET and POST):
   - Signed in: redirect to `/`.
   - Trim and lowercase the email; leave the password as typed.
   - Blank field: "All fields are required." (400).
   - Unknown email or wrong password: "Invalid email or password." (401).
   - Success: clear the session, store `user_id` and `user_name`, redirect to `/`.
4. `/register`: redirect signed-in users to `/` before reading the form.
5. `/logout`: clear the session, **then** flash "You have been signed out.", redirect to `/login`. Move it out of the stub section.
6. `base.html`: show "Signed in as {name}" and "Sign out" when signed in, otherwise the current links.
7. `login.html`: keep the typed email after an error.
8. `landing.html`: hide "Create free account" when signed in.
9. `style.css`: add `.nav-user` with a color variable; check a long name on a narrow screen.
10. `CLAUDE.md`: add `POST /login` and mark `GET /logout` implemented.

## Verification (by a subagent)
- Run against a temporary database, so `spendly.db` is untouched.
- Cover every checklist item, both gaps above, and escaping of HTML in a user's name.
- Serve it on port 5001 to check the nav's appearance, then stop that server.

## Known limits, left for later
- Signing out is a plain link, so another site could trigger it. There is no CSRF protection.
- The nav trusts the cookie without checking the database. Step 4 should check the user still exists.
- The secret key is in the code, so it must be replaced before any deployment.
