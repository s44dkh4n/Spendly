"""Lint one Python file with Ruff. Called by format_python.py after Black.

Reports problems without fixing them: auto-fix would delete an import that
Claude has just added and is about to use. Rules live in ruff.toml.
"""

import subprocess
import sys


def lint(python, root, path):
    result = subprocess.run(
        [
            python,
            "-m",
            "ruff",
            "check",
            "--force-exclude",
            "--no-fix",
            "--quiet",
            "--output-format",
            "concise",
            path,
        ],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return
    if "No module named" in result.stderr:
        print("Ruff is not installed; linting skipped.", file=sys.stderr)
        sys.exit(1)
    # Exit 2 sends the findings back to Claude so it fixes them.
    print(
        f"Ruff found problems:\n{result.stdout}{result.stderr}",
        file=sys.stderr,
    )
    sys.exit(2)
