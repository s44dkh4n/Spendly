---
description: Create a detailed spec file for a feature.
argument-hint: <spec_number> <feature_name>  e.g. 2 login_logout
allowed-tools: Read, Write, Glob
---

Create a detailed feature spec (`.md`) in `.claude/specs/`.

## 1. Arguments

The user invoked this command with: `$ARGUMENTS`

Exactly 2 arguments are required:

1. **spec_number**: positive integer (e.g. `2`).
2. **feature_name**: name of the feature (e.g. `login_logout` or `"login logout"`). Normalize to lowercase snake_case for the filename.

**If either argument is missing or unparseable, STOP. Do not create any file.** Ask the user to provide both arguments, with this example:

```
/create_spec 2 login_logout
```

Also stop and ask if `.claude/specs/<spec_number>_*.md` already exists, rather than overwriting it.

## 2. Read the context first (do not skip)

Read, in full:

1. Every existing file in `.claude/specs/`. The new spec must follow their exact structure, tone, and level of detail, and must not contradict them. Use them to fill the **Depends on** section.
2. `CLAUDE.md` (project conventions and rules).
3. `database/db.py` (existing schema, helpers, and functions).
4. `app.py` (existing routes, imports, and startup logic).

Then find and read **all files related to the feature**: matching/placeholder routes in `app.py`, templates in `templates/`, static JS/CSS in `static/`, and any other modules that the feature touches (use Glob and Grep with the feature name and related keywords). Do not guess about code you have not read.

## 3. Write the spec

Save to `.claude/specs/<spec_number>_<feature_name>.md`.

Mirror the section layout of the existing specs (e.g. `1_db_setup.md`). Use the same numbered `## N. Title` headings, `---` separators between sections, tables for schemas, and a checkbox list for the Definition of Done:

1. **Overview**: what the feature does and why it matters.
2. **Depends on**: previous spec(s) it builds on.
3. **Routes**: new routes (method, path, auth required, purpose) and existing routes that change. State "No new routes" if none.
4. **Database Schema**: new or changed tables/columns in the same table format, or "No schema changes".
5. **Functions to Implement**: each function with its file, behavior, inputs, and outputs.
6. **Changes to existing files** (e.g. `app.py`): imports, registrations, startup changes.
7. **Files to Change**: path → what changes.
8. **Files to Create**: path → purpose (templates, static files, modules), or "None".
9. **Dependencies**: new pip packages, or the stdlib/installed modules to use.
10. **Rules for Implementation**: carry over the rules from `CLAUDE.md` and earlier specs (e.g. parameterized queries only, no ORM, foreign keys on, `YYYY-MM-DD` dates), plus feature-specific rules.
11. **Expected Behavior**: concrete behavior for each route/function, including edge cases.
12. **Error Handling Expectations**: invalid input, missing auth, duplicate data, and so on.
13. **Definition of Done**: a `- [ ]` checklist of verifiable outcomes.

Add extra sections (e.g. a fixed list of values, UI/template notes) only when the feature needs them, numbered consistently.

Rules for writing the spec:
- Be specific and implementable: exact file paths, function names, route paths, column names, and messages.
- Only reference files, functions, and routes that exist, or that the spec explicitly says to create.
- Do not implement the feature. Only write the spec.

## 4. Report

Print the path of the created spec and a short summary (3-5 bullets) of what it covers, plus any assumptions or open questions you had to make.
