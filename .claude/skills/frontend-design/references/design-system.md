# Spendly design system

## Contents
Colour · Type · Money and dates · Layout · Components · Spend strip · Writing

## Colour
Values are in `assets/tokens.css` (light and dark, contrast and colour-blind checked). Choose by job:

| Job | Token |
|---|---|
| Page background / cards / recessed areas | `--bg` / `--surface` / `--surface-2` |
| Body text / secondary text | `--text` / `--text-muted` |
| Actions, links, selection, focus | `--primary`, `--on-primary`, `--primary-soft` |
| The one headline block on a page | `--panel`, `--on-panel`, `--on-panel-muted` |
| Divider / input border | `--line` / `--line-strong` |
| Delete and errors / confirmation | `--danger` / `--success` |
| Categories only | `--cat-*` |

Text is never set in a category colour; a swatch beside it carries identity. More spending is not automatically bad, so do not paint increases red; state the change in words ("₹1,200 more than November").

If you add or change a colour, recheck text contrast (4.5:1), control borders (3:1) and both themes.

## Type
One family, Anek Latin, from an Indian foundry, with a width axis.
- Headline figures: `--text-amount`, weight 800, `font-stretch: 122%`
- Page titles and brand: weight 700 to 800, `font-stretch: 112%` to `118%`
- Everything else: normal width, 400 to 600
- Figures that line up or change: `font-variant-numeric: tabular-nums`
- Sentence case everywhere; no all-caps labels.

## Money and dates
Rupees use Indian digit grouping (₹1,24,500), which Python's `,` format does not do. Add this filter in `app.py` and use `{{ expense.amount | inr }}`:

```python
@app.template_filter("inr")
def format_inr(amount):
    """Format a number as rupees with Indian digit grouping."""
    sign = "-" if amount < 0 else ""
    whole, paise = f"{abs(amount):.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"\B(?=(\d\d)+$)", ",", head)
    grouped = f"{head},{tail}" if head else tail
    return f"{sign}₹{grouped}" + ("" if paise == "00" else f".{paise}")
```
It needs `import re`. Dates read "12 Dec 2026", never `2026-12-12`; convert in the route or a filter.

## Layout
- Design at 390px first, then let it widen. Content sits in `.page` (960px), or `.page .page-narrow` for forms.
- On phones, one column. From about 760px, a dashboard may split into two (summary left, list right) in its page CSS. Give grid tracks `minmax(0, 1fr)` so long content cannot push the page wide.
- One `.note-panel` per page at most. Do not put cards inside cards.
- Spacing and radii come from the `--space-*` and `--radius-*` tokens. Tap targets are at least 44px.
- Motion is optional and tiny; the app is used in ten-second visits.

## Components
Styles are in `assets/components.css`. Reuse before inventing; if a new component is needed, add it to `style.css` if two pages could use it, otherwise to the page's CSS.

Headline panel with spend strip and legend:
```html
<section class="note-panel">
  <p class="note-label">Spent in December</p>
  <p class="note-amount" style="--amount-chars: {{ (total | inr) | length }}">{{ total | inr }}</p>
  <p class="note-meta">{{ count }} expenses</p>
  <div class="spend-strip" aria-hidden="true">
    {% for c in categories if c.total > 0 %}
    <span class="cat-{{ c.name | lower }}" style="flex: {{ c.total }}"></span>
    {% endfor %}
  </div>
</section>
<ul class="legend">
  {% for c in categories if c.total > 0 %}
  <li><span class="swatch cat-{{ c.name | lower }}"></span><span>{{ c.name }}</span>
      <span class="amount">{{ c.total | inr }}</span><span class="share">{{ (c.total / total * 100) | round | int }}%</span></li>
  {% endfor %}
</ul>
```

Expense list:
```html
<ul class="ledger">
  <li>
    <span class="swatch cat-food"></span>
    <span class="ledger-title">Lunch at cafe</span>
    <span class="ledger-meta">Food, 1 Dec 2026</span>
    <span class="amount">₹12.50</span>
  </li>
</ul>
```
Add `<span class="ledger-actions">` with Edit and Delete links only when those routes work.

Form field: `<div class="field"><label for="x">Label</label><input id="x" name="x"></div>` inside `<form class="form">`.

Category picker (radio chips, works without JS):
```html
<fieldset class="chips">
  <legend>Category</legend>
  {% for name in categories %}
  <label class="chip cat-{{ name | lower }}"><input type="radio" name="category" value="{{ name }}" required
    {% if name == category %}checked{% endif %}><span>{{ name }}</span></label>
  {% endfor %}
</fieldset>
```

Buttons: `.btn` (one primary action per view), `.btn .btn-outline` (secondary), `.btn .btn-danger` (only on a delete confirmation). Messages: the existing flashed `.form-error` / `.form-success`.

## Spend strip
- Segments are proportional to amounts and keep the order of `CATEGORIES` in `database/db.py`, so a category is always in the same relative place.
- It never stands alone: the legend below carries names and figures, which is also the accessible version.
- No spend means no strip; show the empty state.
- No chart libraries. Other charts should be equally plain HTML and CSS.

## Writing
Plain, short, specific. Buttons say what happens ("Save expense", not "Submit"), and the confirmation uses the same words ("Expense saved."). Errors say what to fix. Empty states invite the next action ("No expenses in December yet." + "Add expense"). Do not invent features, figures or claims in the UI; budgets, for example, do not exist in the database yet.
