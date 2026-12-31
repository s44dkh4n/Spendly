"""Run with: python .claude/hooks/test_protect_files.py

Feeds fake tool calls to the hook against a throwaway project. Nothing is
executed or deleted; the hook only inspects the text.
"""

import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "protect_files.py")
FILES = [
    ".env", ".env.example", "spendly.db", "app.py", "database/db.py",
    "migrations/001.sql", "static/css/style.css", "__pycache__/app.pyc",
    "build/out.txt", ".claude/settings.json", ".git/HEAD",
]

BLOCK_COMMANDS = [
    "rm .env", "rm -f spendly.db", "rm -rf migrations/", "rm -rf .",
    "rm -rf *", "rm *.db", "cd database && rm db.py", "mv .env old.env",
    "echo x > .env", "cat a >> spendly.db", "sed -i s/a/b/ .env",
    "cp other.db spendly.db", "git clean -fdx", "git reset --hard",
    "git checkout -- .", "git rm app.py", "find . -name '*.db' -delete",
    "ls | xargs rm", "Remove-Item -Recurse -Force .\\migrations",
    "del spendly.db", "Set-Content -Path .env -Value x",
    "Remove-Item a.txt,spendly.db", "rm -rf .claude/hooks",
    "python -c \"import os; os.remove('spendly.db')\"",
    "sqlite3 spendly.db 'DROP TABLE expenses'", "rm -rf .git",
]
ALLOW_COMMANDS = [
    "ls -la", "pytest -q 2>&1", "python app.py", "git status", "git add .",
    "cat .env", "rm build/out.txt", "rm -rf build", "rm -rf __pycache__",
    "git clean -n", "git restore --staged app.py", "echo hi > notes.txt",
    "grep -rn 'db' . > /dev/null", "cp .env .env.example",
    "git commit -m 'remove unused code'",
]
EDITS = [
    (".env", 2), ("spendly.db", 2), ("migrations/001.sql", 2),
    (".claude/settings.json", 2), (".env.example", 0), ("app.py", 0),
    ("database/db.py", 0), ("migrations/002.sql", 0), ("new_page.html", 0),
]


def run(root, tool, tool_input):
    return subprocess.run(
        [sys.executable, HOOK],
        input=json.dumps({"tool_name": tool, "tool_input": tool_input, "cwd": root}),
        env={**os.environ, "CLAUDE_PROJECT_DIR": root},
        capture_output=True,
        text=True,
    ).returncode


def main():
    with tempfile.TemporaryDirectory() as root:
        for name in FILES:
            path = os.path.join(root, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w").close()

        cases = [("Bash", {"command": c}, 2) for c in BLOCK_COMMANDS]
        cases += [("Bash", {"command": c}, 0) for c in ALLOW_COMMANDS]
        cases += [
            ("Edit", {"file_path": os.path.join(root, p)}, code)
            for p, code in EDITS
        ]
        failures = [
            (tool, data, want)
            for tool, data, want in cases
            if run(root, tool, data) != want
        ]
        for tool, data, want in failures:
            print(f"FAIL {tool} {data} expected exit {want}")
        print(f"{len(cases) - len(failures)}/{len(cases)} passed")
        sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
