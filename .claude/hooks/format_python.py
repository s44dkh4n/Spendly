"""PostToolUse hook: run Black, then Ruff, on each edited Python file.

Exit code 2 sends stderr back to Claude, so it can fix a file Black cannot
parse. Exit code 1 only warns (for example, Black is not installed).
"""

import json
import os
import subprocess
import sys

from lint_python import lint


def find_python(root):
    """Prefer the project's virtualenv, which is where Black is installed."""
    for relative in (".venv/Scripts/python.exe", ".venv/bin/python"):
        candidate = os.path.join(root, relative)
        if os.path.exists(candidate):
            return candidate
    return sys.executable


def main():
    data = json.load(sys.stdin)
    path = data.get("tool_input", {}).get("file_path", "")
    if not path.endswith((".py", ".pyi")):
        return

    root = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or data["cwd"])
    path = os.path.realpath(os.path.join(data.get("cwd") or root, path))
    inside = os.path.normcase(path).startswith(os.path.join(os.path.normcase(root), ""))
    if not inside or not os.path.isfile(path):
        return

    # --force-exclude makes Black skip .venv and similar even when named directly.
    exclude = r"/(\.venv|venv|__pycache__|migrations)/"
    python = find_python(root)
    result = subprocess.run(
        [
            python,
            "-m",
            "black",
            "--quiet",
            "--force-exclude",
            exclude,
            path,
        ],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"Black could not format {path}:\n{result.stderr}", file=sys.stderr)
        sys.exit(1 if "No module named" in result.stderr else 2)

    lint(python, root, path)


if __name__ == "__main__":
    main()
