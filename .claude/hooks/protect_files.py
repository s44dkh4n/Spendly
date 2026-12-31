"""PreToolUse hook: stop Claude Code from destroying important project files.

Exit code 2 blocks the tool call and shows the message on stderr to Claude.
Shell-command checking is best effort: it catches common delete/overwrite
commands, not every possible way a program can remove a file.
"""

import fnmatch
import glob
import json
import os
import re
import shlex
import sys

# Claude may not edit, overwrite, move or delete these.
LOCKED = [
    ".env", ".env.*", "*.db", "*.sqlite", "*.sqlite3",
    "*.db-journal", "*.db-wal", "*.db-shm",
    "*.pem", "*.key", "*.p12", "secrets.json", "credentials.json",
    ".git", "instance",
    ".claude/settings.json", ".claude/settings.local.json", ".claude/hooks",
]
# Existing files here are locked, but new ones may be created.
APPEND_ONLY = ["migrations"]
# Claude may edit these, but not delete or move them.
NO_DELETE = [
    "database", "app.py", "CLAUDE.md", "requirements.txt", ".gitignore",
    ".claude", "templates", "static", "tests",
]
ALLOWED = [".env.example"]

DELETE_VERBS = {
    "rm", "rmdir", "unlink", "shred", "del", "erase", "rd", "ri",
    "remove-item", "mv", "move", "move-item", "mi", "ren", "rni",
    "rename-item",
}
OVERWRITE_VERBS = {
    "truncate", "tee", "clear-content", "clc", "set-content", "sc",
    "add-content", "ac", "out-file", "dd",
}
COPY_VERBS = {"cp", "copy", "copy-item", "cpi", "install"}

SCRIPT_DELETE = re.compile(
    r"os\.(remove|unlink|rmdir|replace|rename)|rmtree|\.unlink\(|\.rmdir\("
    r"|rmSync|unlinkSync|\[(System\.)?IO\.(File|Directory)\]::Delete",
    re.IGNORECASE,
)
SQL_DESTROY = re.compile(
    r"\b(DROP\s+(TABLE|DATABASE|INDEX|VIEW)|DELETE\s+FROM|TRUNCATE\s+TABLE)\b",
    re.IGNORECASE,
)


def block(reason):
    print(
        f"BLOCKED by protect_files hook: {reason}. Do not work around this. "
        "Tell the user what you wanted to do so they can do it themselves.",
        file=sys.stderr,
    )
    sys.exit(2)


def normalise(path, cwd):
    path = os.path.expanduser(path.replace("\\", "/"))
    # Git Bash style /d/folder -> d:/folder
    if os.name == "nt":
        path = re.sub(r"^/([a-zA-Z])(/|$)", r"\1:/", path)
    return os.path.normcase(os.path.abspath(os.path.join(cwd, path)))


def relative(path, root):
    """Path inside the project with forward slashes, or None if outside."""
    try:
        rel = os.path.relpath(path, os.path.normcase(root))
    except ValueError:  # different drive
        return None
    rel = rel.replace("\\", "/").lower()
    return None if rel == ".." or rel.startswith("../") else rel


def matches(rel, patterns):
    """True if rel, or any folder above it, matches one of the patterns."""
    parts = rel.split("/")
    for i, name in enumerate(parts):
        prefix = "/".join(parts[: i + 1])
        for pattern in (p.lower() for p in patterns):
            target = prefix if "/" in pattern else name
            if fnmatch.fnmatchcase(target, pattern):
                return True
    return False


def is_allowed(rel):
    return rel.split("/")[-1] in ALLOWED


def check_edit(path, root, cwd):
    full = normalise(path, cwd)
    rel = relative(full, root)
    if rel is None or is_allowed(rel):
        return
    if matches(rel, LOCKED):
        block(f"'{rel}' is a protected file and may not be changed")
    if matches(rel, APPEND_ONLY) and os.path.exists(full):
        block(f"'{rel}' is an existing migration; add a new one instead")


def check_target(token, root, cwd):
    """Block if deleting or overwriting `token` would hit a protected file."""
    full = normalise(token, cwd)
    hits = glob.glob(full, recursive=True) if glob.has_magic(full) else [full]
    # Shell globs such as * can also pick up dotfiles (e.g. with dotglob).
    if os.path.basename(full).startswith("*"):
        hits += glob.glob(os.path.join(os.path.dirname(full), ".*"))
    project = os.path.normcase(root)
    for hit in hits or [full]:
        if project == hit or project.startswith(os.path.join(hit, "")):
            block(f"'{token}' contains the whole project")
        rel = relative(hit, root)
        if rel is None or is_allowed(rel):
            continue
        if matches(rel, LOCKED + APPEND_ONLY + NO_DELETE) and not (
            # Cache files inside protected folders are safe to remove.
            "__pycache__" in rel or rel.endswith(".pyc")
        ):
            block(f"'{rel}' is protected from deletion and overwriting")
        if os.path.isdir(hit):
            for folder, dirs, files in os.walk(hit):
                dirs[:] = [d for d in dirs if d not in (".venv", "venv")]
                for name in dirs + files:
                    child = relative(os.path.join(folder, name), root)
                    if not is_allowed(child) and matches(
                        child, LOCKED + APPEND_ONLY
                    ):
                        block(f"'{token}' contains protected '{child}'")


def tokenise(segment):
    try:
        tokens = shlex.split(segment)
    except ValueError:
        tokens = segment.split()
    return [part for t in tokens for part in t.split(",") if part]


def check_command(command, root, cwd):
    if SQL_DESTROY.search(command):
        block("the command runs destructive SQL (DROP / DELETE FROM)")

    text = command.replace("\\\n", " ").replace("\\", "/")

    if SCRIPT_DELETE.search(command):
        # Match each quote style separately so nested quotes are both seen.
        literals = re.findall(r"'([^'\n]+)'", text)
        literals += re.findall(r'"([^"\n]+)"', text)
        for literal in literals:
            if not any(c in literal for c in " ();="):
                check_target(literal, root, cwd)
        if re.search(r"rmtree|rmSync|DB_PATH", command):
            block("the command deletes files from inside a script")

    # Output redirection overwrites its target.
    for target in re.findall(r"(?<![-=<])>{1,2}(?!&)\s*['\"]?([^\s'\";|&()]+)", text):
        if target.lower() not in ("/dev/null", "$null", "nul"):
            check_edit(target, root, cwd)

    for segment in re.split(r"&&|\|\||[;|\n&(){}`]", text):
        tokens = tokenise(segment)
        if not tokens:
            continue
        lower = [t.lower() for t in tokens]
        names = [t.rsplit("/", 1)[-1].removesuffix(".exe") for t in lower]

        if names[0] in ("cd", "set-location", "pushd") and len(tokens) > 1:
            cwd = normalise(tokens[-1], cwd)
            continue

        if "git" in names:
            args = lower[names.index("git") + 1 :]
            if "clean" in args and not {"-n", "--dry-run"} & set(args):
                block("git clean deletes untracked and ignored files")
            if "reset" in args and "--hard" in args:
                block("git reset --hard discards uncommitted work")
            if "restore" in args and "--staged" not in args:
                block("git restore discards uncommitted work")
            if "checkout" in args and {"--", ".", "-f", "--force"} & set(args):
                block("git checkout would discard uncommitted work")

        for i, name in enumerate(names):
            args = [
                t for t in tokens[i + 1 :]
                if not t.startswith("-") and not re.fullmatch(r"/[a-zA-Z]", t)
                and ">" not in t
            ]
            if name in DELETE_VERBS or name in OVERWRITE_VERBS:
                for arg in args:
                    check_target(arg.removeprefix("of="), root, cwd)
                # `something | xargs rm` or `... | Remove-Item`: no visible target
                if name in DELETE_VERBS and not args:
                    block(f"'{name}' has no visible target, so it cannot be checked")
            elif name in COPY_VERBS and args:
                check_edit(args[-1], root, cwd)

        sed_in_place = "sed" in names and any(
            t.startswith(("-i", "--in-place")) for t in lower
        )
        if sed_in_place or ("find" in names and "-delete" in lower):
            for arg in tokens[names.index("sed" if sed_in_place else "find") + 1 :]:
                if not arg.startswith("-"):
                    check_target(arg, root, cwd)


def main():
    data = json.load(sys.stdin)
    tool = data.get("tool_name", "")
    inputs = data.get("tool_input", {})
    cwd = data.get("cwd") or os.getcwd()
    root = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)

    if tool in ("Bash", "PowerShell"):
        check_command(inputs.get("command", ""), root, cwd)
    else:
        path = inputs.get("file_path") or inputs.get("notebook_path")
        if path:
            check_edit(path, root, cwd)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # fail closed: a broken check must not allow
        block(f"the hook itself failed ({error!r})")
