---
name: frontend-design
description: Design and build frontend UI for Spendly, the Flask/Jinja expense tracker. Use this whenever a task touches anything a Spendly user sees, including new pages (profile, dashboard, add/edit/delete expense), restyling, layout, colours, typography, dark mode, mobile fixes, forms, lists, spending charts, and empty or error states. Use it even when the user only says "make this look better", "build the next page", or implements a roadmap step that includes a template.
---

# Spendly UI

Spendly is a personal expense tracker for people who think in rupees and mostly check it on a phone. Every screen should answer "how much have I spent, and where did it go?" faster than a notes app would.

The deliverable is working code in the repo (Jinja templates, CSS, a little vanilla JS), checked by looking at screenshots. Not a mockup or a description.

## The identity, in four ideas

1. **The amount is the hero.** The figure that matters on a page is set very large, wide and heavy. Everything else stays quiet around it.
2. **Category colours come from rupee banknotes.** Food is the orange of the 200, Transport the blue of the 50, and so on. They mean categories and nothing else.
3. **The spend strip is the signature.** A single segmented bar showing where the money went. It is the one decorative-looking thing in the app, and it is real data.
4. **Indigo ledger ink on cool paper.** One brand colour, flat surfaces, no gradients, glows or illustrations.

Read `references/design-system.md` before writing markup or CSS. Read `references/pages.md` for the page you are building.

## Workflow

### 1. Look before designing
Read `CLAUDE.md`, `templates/base.html`, `static/css/style.css`, the templates involved, their routes in `app.py`, and the matching spec in `.claude/specs/` if there is one. The code is the truth about which routes exist and what data they pass; do not design around fields the database lacks.

### 2. Make sure the foundation is in place
If `static/css/tokens.css` does not exist, install it first (once per repo). See "Installing the foundation" below. Dark mode cannot work while colours are hardcoded, so this comes before any page work, even if only one page was asked for. It visibly changes existing pages, so say so in your report.

### 3. Decide what the page is for
Before writing code, state in a few lines: the page's one job, the order of information on a phone, and the states it has (empty, typical, error, very long text, very large amount). Then build.

### 4. Build within the project's rules
`CLAUDE.md` wins over this skill if they disagree. The rules that shape UI work:
- Every page extends `base.html`. Internal links use `url_for()`.
- Vanilla JS and plain CSS. No frameworks, npm packages or new pip packages.
- Page-specific CSS goes in `static/css/<page>.css`, linked from `{% block styles %}`. No `<style>` tags and no `style=""` attributes, except to pass a data value as a CSS property (the spend strip's `flex-grow`, the headline amount's `--amount-chars`).
- Colour values live only in `tokens.css`. Everywhere else uses `var(--...)`.
- A UI request does not by itself permit implementing a stub route. If the task targets that roadmap step, wire the route. Otherwise build the template, preview it with sample data, and say it is not wired up.
- Pages must work without JavaScript. Use JS only to improve them.

### 5. Look at it
Run the bundled preview script. It renders the real app against a temporary database and writes `preview.html`, a sheet showing each page at phone and desktop width in both themes:

```bash
python .claude/skills/frontend-design/scripts/preview.py --repo . --out <temp-dir> --route /login
```

Add `--login` for signed-in views, `--post "/login?email=a@b.co&password=wrong"` for error states, and `--template x.html --context data.json` for a template with no route yet. If Flask is not installed, `uv run --no-project --with-requirements requirements.txt python ...` works.

Then actually look: read the PNG files if the script saved any, otherwise open `preview.html` in a browser tool and screenshot it (headless screenshots fail on some machines). Seeing the page catches what reading CSS cannot: a wrapped button, an amount that collides with its label, text that vanishes in dark mode. Fix, rerun, and look again. Check these:

- [ ] At 390px nothing overflows sideways (the sheet or script shows `OVERFLOW` if it does)
- [ ] Dark mode has no white boxes, invisible text or unreadable borders
- [ ] The main figure is the first thing you notice
- [ ] Every input has a visible label; keyboard focus is visible
- [ ] Each category is named in text, not shown by colour alone
- [ ] Empty and error states were rendered, not assumed

If no browser is available, say the UI was not visually checked. Do not imply it was.

### 6. Report
Show the screenshots (desktop and phone, light and dark), then say briefly what changed, which parts use sample data or unwired routes, and anything you noticed but left alone. Keep screenshots out of the repo.

## Installing the foundation

1. Copy `assets/tokens.css` to `static/css/tokens.css`.
2. In `base.html` `<head>`, in this order:
   ```html
   <link rel="preconnect" href="https://fonts.googleapis.com">
   <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
   <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anek+Latin:wdth,wght@75..125,400..800&display=swap">
   <link rel="stylesheet" href="{{ url_for('static', filename='css/tokens.css') }}">
   <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
   {% block styles %}{% endblock %}
   ```
3. Merge `assets/components.css` into `static/css/style.css`: replace rules that share a selector, add the rest. First scope the old `.card`, `.card h3` and `.card p` rules to `.features .card` (they style only the landing page's feature cards, 240px width included), or they squeeze every other card and override `.empty p`.
4. Convert every remaining colour in `style.css` and templates. Remove the old `--color-*` variables.

   | Old | New |
   |---|---|
   | `#2563eb` (buttons, links) | `--primary` |
   | `#1a9272` and the mint badge colours | `--primary`, `--primary-soft` |
   | `#111`, `#111827`, `#1f2937`, `#374151`, `.btn-dark` | `--text`, or a plain `.btn` |
   | `#4b5563`, `#6b7280` | `--text-muted` |
   | `#fff` surfaces / `#f9fafb`, `#f3f4f6` | `--surface` / `--bg`, `--surface-2` |
   | `#e5e7eb`, `#eceef1`, `#d1d5db` | `--line` (inputs: `--line-strong`) |
   | Inline bar colours on the landing mockup | `cat-*` classes |

5. In the navbar logo, set `class="brand-mark"` on the `<svg>` and use `currentColor` for its stroke and fill.
6. Add the `inr` filter (see the design system) if the page shows money.
7. Preview the existing pages (`/`, `/login`, `/register`, `/terms`) to confirm nothing broke.

The font loads from Google Fonts, which means visitors' browsers contact Google. If the user wants no third-party requests, self-host the files under `static/fonts/`.
