"""Preview Spendly pages at desktop and phone widths, in light and dark.

Runs the real Flask app against a throwaway database, so your spendly.db is never
touched. Needs Flask (already in requirements.txt).

Writes <out>/preview.html, one sheet showing every page in all four variants, which
opens in any browser and flags sideways overflow. It also saves PNG screenshots if a
headless Chrome, Edge or Brave works on this machine.

    python preview.py --repo . --out /tmp/shots --route /login --route /register
    python preview.py --repo . --out /tmp/shots --login --route /
    python preview.py --repo . --out /tmp/shots --post "/login?email=a@b.co&password=nope"
    python preview.py --repo . --out /tmp/shots --template profile.html --context ctx.json
"""

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

VIEWPORTS = {"desktop": 1280, "mobile": 390}
THEMES = {"light": "not all", "dark": "all"}


def find_browser():
    """Return a Chromium executable, or None."""
    env = os.environ.get("SPENDLY_BROWSER")
    if env:
        return env
    for name in ("chrome", "google-chrome", "chromium", "msedge", "brave", "brave-browser"):
        found = shutil.which(name)
        if found:
            return found
    roots = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    roots += ["C:/Softwares"]
    tails = [
        "Google/Chrome/Application/chrome.exe",
        "Microsoft/Edge/Application/msedge.exe",
        "BraveSoftware/Brave-Browser/Application/brave.exe",
        "Brave/Application/Application/brave.exe",
    ]
    candidates = [Path(r) / t for r in roots if r for t in tails]
    candidates.append(Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))
    for path in candidates:
        if path.is_file():
            return str(path)
    return None


def url_path(value):
    """Undo Git Bash turning "/login" into "C:/Program Files/Git/login"."""
    return "/" + re.sub(r"^[A-Za-z]:/.*?Git/", "", value).lstrip("/")


def load_app(repo, tmp):
    sys.path.insert(0, str(repo))
    sys.dont_write_bytecode = True
    import database.db as db

    db.DB_PATH = str(Path(tmp) / "preview.db")  # must happen before app is imported
    import app as spendly

    spendly.app.config["TESTING"] = True
    spendly.app.config["CSRF_ENABLED"] = False  # so --post works without a token
    return spendly.app


def inline_assets(page, repo):
    """Replace links to /static files with their contents so the page stands alone."""

    def read(url):
        path = repo / urlsplit(url).path.lstrip("/")
        if not path.is_file():
            print(f"  MISSING asset: {url}")
            return ""
        return path.read_text(encoding="utf-8")

    page = re.sub(
        r'<link[^>]*href="(/static/[^"]+\.css[^"]*)"[^>]*>',
        lambda m: f"<style>\n{read(m.group(1))}\n</style>",
        page,
    )
    return re.sub(
        r'<script[^>]*src="(/static/[^"]+\.js[^"]*)"[^>]*></script>',
        lambda m: f"<script>\n{read(m.group(1))}\n</script>",
        page,
    )


def run_browser(browser, profile, args):
    cmd = [
        browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
        "--force-device-scale-factor=1", "--virtual-time-budget=6000", *args,
    ]
    return subprocess.run(cmd, capture_output=True, timeout=45).stdout.decode("utf-8", "replace")


def shoot(browser, tmp, page, width, target):
    """Measure the page inside an iframe of the given width, then screenshot it."""
    profile = Path(tmp) / "profile"
    wrapper = Path(tmp) / "wrapper.html"
    probe = (
        "<script>onload=()=>setTimeout(()=>{const d=document.querySelector('iframe')"
        ".contentDocument.documentElement;document.title='M'+d.scrollHeight+'x'+d.scrollWidth+'E'},300)</script>"
    )

    def write(height, script=""):
        wrapper.write_text(
            "<!doctype html><meta charset=utf-8><body style='margin:0;background:#888'>"
            f"<iframe style='display:block;border:0;width:{width}px;height:{height}px' "
            f"srcdoc=\"{html.escape(page, quote=True)}\"></iframe>{script}",
            encoding="utf-8",
        )

    write(800, probe)
    dom = run_browser(browser, profile, [f"--window-size={max(width, 500)},900", "--dump-dom", wrapper.as_uri()])
    match = re.search(r"<title>M(\d+)x(\d+)E</title>", dom)
    height, scroll_width = (int(match[1]), int(match[2])) if match else (1600, width)
    if scroll_width > width:
        print(f"  OVERFLOW: page is {scroll_width}px wide in a {width}px viewport")

    write(height)
    run_browser(browser, profile, [f"--window-size={max(width, 500)},{height}", f"--screenshot={target}", wrapper.as_uri()])
    if not target.is_file():
        raise OSError("the browser produced no image")


SHEET_SCRIPT = """
for (const f of document.querySelectorAll('iframe')) {
  f.addEventListener('load', () => setTimeout(() => {
    const d = f.contentDocument.documentElement, w = +f.dataset.width, k = +f.dataset.scale;
    const h = d.scrollHeight;
    f.style.height = h + 'px';
    f.parentElement.style.height = h * k + 'px';
    if (d.scrollWidth > w) f.closest('figure').querySelector('b').textContent =
      ' OVERFLOW: ' + d.scrollWidth + 'px in ' + w + 'px';
  }, 300));
  f.srcdoc = f.dataset.page;
}
"""


def write_sheet(out, rendered):
    """One self-contained page showing each render: phone and desktop, light and dark."""
    parts = [
        "<!doctype html><meta charset=utf-8><title>Spendly preview</title>",
        "<style>body{margin:0;padding:16px;background:#777;color:#fff;font:14px system-ui}"
        "section{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start;margin-bottom:32px}"
        "h2{margin:0 0 8px}figure{margin:0}b{color:#ff0}div{overflow:hidden}"
        "iframe{display:block;border:0;transform-origin:0 0;background:#fff}</style>",
    ]
    for name, themes in rendered:
        parts.append(f"<h2>{html.escape(name)}</h2><section>")
        for device, scale in (("mobile", 1), ("desktop", 0.5)):
            width = VIEWPORTS[device]
            for theme, body in themes.items():
                parts.append(
                    f"<figure><figcaption>{device}, {theme}<b></b></figcaption>"
                    f"<div style='width:{width * scale}px;height:{800 * scale}px'>"
                    f"<iframe data-width='{width}' data-scale='{scale}' "
                    f"style='width:{width}px;height:800px;transform:scale({scale})' "
                    f"data-page=\"{html.escape(body, quote=True)}\"></iframe></div></figure>"
                )
        parts.append("</section>")
    parts.append(f"<script>{SHEET_SCRIPT}</script>")
    target = out / "preview.html"
    target.write_text("".join(parts), encoding="utf-8")
    return target


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--out", required=True)
    ap.add_argument("--route", action="append", default=[], help="GET this path")
    ap.add_argument("--post", action="append", default=[], help="POST /path?field=value to see error states")
    ap.add_argument("--template", help="render a template that no route serves yet")
    ap.add_argument("--context", help="JSON file of variables for --template")
    ap.add_argument("--login", action="store_true", help="view as the seeded demo user")
    ap.add_argument("--no-screenshots", action="store_true", help="only write the HTML previews")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    browser = None if args.no_screenshots else find_browser()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        app = load_app(repo, tmp)
        demo = {"user_id": 1, "user_name": "Demo User"}
        pages = []

        def client():
            c = app.test_client()
            if args.login:
                with c.session_transaction() as s:
                    s.update(demo)
            return c

        for route in map(url_path, args.route):
            r = client().get(route)
            pages.append((route, r.status_code, r.get_data(as_text=True), r.location))
        for spec in map(url_path, args.post):
            parts = urlsplit(spec)
            r = client().post(parts.path, data=dict(parse_qsl(parts.query, keep_blank_values=True)))
            pages.append(("post" + parts.path, r.status_code, r.get_data(as_text=True), r.location))
        if args.template:
            from flask import render_template, session

            ctx = json.loads(Path(args.context).read_text(encoding="utf-8")) if args.context else {}
            with app.test_request_context("/"):
                if args.login:
                    session.update(demo)
                pages.append((Path(args.template).stem, 200, render_template(args.template, **ctx), None))

        rendered = []
        for name, status, body, location in pages:
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "home"
            print(f"{name} -> HTTP {status}")
            if location:
                print(f"  redirects to {location}; add or drop --login. Skipped.")
                continue
            body = inline_assets(body, repo)
            if "<" not in body:  # stub routes return plain text
                body = f"<pre>{html.escape(body)}</pre>"
            themes = {}
            for theme, query in THEMES.items():
                themes[theme] = body.replace("(prefers-color-scheme: dark)", query)
                (out / f"{slug}-{theme}.html").write_text(themes[theme], encoding="utf-8")
            rendered.append((f"{name} (HTTP {status})", themes))

            for theme, themed in themes.items():
                for device, width in VIEWPORTS.items():
                    if not browser:
                        break
                    target = out / f"{slug}-{device}-{theme}.png"
                    try:
                        shoot(browser, tmp, themed, width, target)
                        print(f"  {target}")
                    except (OSError, subprocess.TimeoutExpired) as error:
                        print(f"  Screenshots unavailable ({type(error).__name__}); use preview.html")
                        browser = None

        if rendered:
            print(f"Preview sheet: {write_sheet(out, rendered)}")


if __name__ == "__main__":
    main()
