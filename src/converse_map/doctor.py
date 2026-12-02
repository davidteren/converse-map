"""The machine check (F-23): what this machine has, and what it lacks, before a first index.

It reuses the checks that the commands make, so `doctor` and `status` cannot give two answers.
It never prints the key, never changes the index, and calls no network.
"""

import os
import platform
import shutil
import sqlite3
import subprocess
from importlib.metadata import version
from pathlib import Path

from converse_map import MapError, embed, exact, index, store, walk

# The parts the server needs to answer. One of them `missing` or `unusable` gives exit 1.
REQUIRED = ("sqlite", "git", "ripgrep", "key")
# The clients `setup` knows, by name and program. clients.py holds the rest of each client.
CLIENT_PROGRAMS = {"claude": "claude", "codex": "codex", "grok": "grok", "cursor": "cursor", "vscode": "code"}
LABELS = {"excludes": "global git excludes"}


def _check(name: str, state: str, detail: str, nxt: str | None = None) -> dict:
    return {"name": name, "state": state, "detail": detail, "next": nxt}


def _sqlite() -> dict:
    try:
        store.check_sqlite()
    except (MapError, sqlite3.Error) as error:
        message = error.message if isinstance(error, MapError) else str(error)
        return _check("sqlite", "unusable", message, "install Map with a Python whose SQLite is 3.42 or newer")
    return _check("sqlite", "ok", f"{sqlite3.sqlite_version} with FTS5")


def _git() -> dict:
    program = shutil.which("git")
    if program is None:
        return _check("git", "missing", "git is not on the PATH", "install git, for example with `brew install git` or `apt-get install git`")
    try:
        result = subprocess.run(
            [program, "--version"], env=walk.child_env(), capture_output=True, text=True, timeout=walk.GIT_TIMEOUT
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return _check("git", "unusable", f"{program} did not run: {type(error).__name__}", "install git again")
    if result.returncode != 0:
        return _check("git", "unusable", f"{program} --version exited {result.returncode}", "install git again")
    return _check("git", "ok", result.stdout.strip())


def _ripgrep() -> dict:
    entry = exact.ripgrep_status()
    if entry["available"]:
        return _check("ripgrep", "ok", entry["command"])
    return _check("ripgrep", "missing", entry["reason"], "install ripgrep: `brew install ripgrep` or `apt-get install ripgrep`")


def _key() -> dict:
    """Only whether the key is set and usable. Never its value, and never its length."""
    key = os.environ.get(embed.KEY)
    if not key:
        return _check("key", "missing", f"{embed.KEY} is not set", embed.NO_KEY)
    if not embed.header_safe(key):
        return _check("key", "unusable", f"{embed.KEY} is set, and a request header cannot carry it", embed.BAD_KEY)
    return _check("key", "ok", f"{embed.KEY} is set")


def _index(root: Path | None, problem: str | None) -> dict:
    if root is None:
        return _check("index", "not checked", problem or "no repo")
    try:
        result = index.status(str(root))
    except MapError as error:
        return _check("index", "not checked", error.message)
    except OSError as error:  # for example, an unreadable .conv-map folder: the report still prints
        return _check("index", "not checked", f"cannot read the index: {error.strerror or error}")
    # status owns the index state, and its reason already names the next step.
    detail = result["reason"] or f"{result['files_indexed']} files, {result['chunks']} chunks"
    return _check("index", result["state"], detail)


def _command() -> dict:
    found = shutil.which("conv-map")
    if found:
        return _check("command", "found", found)
    return _check("command", "not found", "conv-map is not on this PATH", "run `uv tool update-shell` and open a new terminal")


def _excludes(root: Path | None) -> dict:
    if root is None:
        return _check("excludes", "not checked", "no repo to ask git in")
    try:
        path = walk.excludes_file(root)
    except MapError as error:
        return _check("excludes", "not checked", error.message)
    if path is None:
        return _check("excludes", "not found", "git reads no global excludes file here")
    return _check("excludes", "found", str(path))


def _clients() -> list[dict]:
    checks = []
    for name, program in CLIENT_PROGRAMS.items():
        found = shutil.which(program)
        if found:
            checks.append(_check(f"client {name}", "found", found))
        else:
            checks.append(_check(f"client {name}", "not found", f"{program} is not on the PATH"))
    return checks


def resolve(repo: str | None) -> tuple[Path | None, str | None]:
    """The repo root, or None and why. With `repo`, a bad folder is bad use and raises (exit 2).
    Without git no folder can be checked, so that is reported (exit 1), not raised."""
    if shutil.which("git") is None:
        return None, "git is not on the PATH"
    if repo is not None:
        return walk.repo_root(repo), None
    try:
        return walk.repo_root("."), None
    except MapError as error:  # outside a repo is normal here, so it is reported, not raised
        return None, f"{error.message}; run doctor inside a repo, or pass --repo"
    except OSError as error:  # for example, the current folder was deleted
        return None, str(error)


def report(root: Path | None, problem: str | None = None) -> dict:
    """The whole report, as a plain dict. `root` comes from `resolve`."""
    checks = [_sqlite(), _git(), _ripgrep(), _key()]
    git_ok = checks[1]["state"] == "ok"
    checks += [
        _index(root if git_ok else None, problem if git_ok else "git is not on the PATH"),
        _command(),
        _excludes(root if git_ok else None),
        *_clients(),
    ]
    steps = [check["next"] for check in checks if check["next"] and check["state"] not in ("ok", "found")]
    found = [check["name"].removeprefix("client ") for check in checks if check["name"].startswith("client ") and check["state"] == "found"]
    steps.append(f"conv-map setup --client {found[0] if found else 'NAME'}")
    return {
        "version": version("converse-map"),
        "python": platform.python_version(),
        "repo": str(root) if root else None,
        "checks": checks,
        "next": steps,
    }


def exit_code(result: dict) -> int:
    """1 when a part the server needs is missing or unusable. The report prints either way."""
    return 1 if any(c["name"] in REQUIRED and c["state"] in ("missing", "unusable") for c in result["checks"]) else 0


def format_report(result: dict, with_next: bool = True) -> str:
    """The report as `label: value` lines. setup passes with_next=False, since it prints its own next steps."""
    lines = [f"conv-map: {result['version']}", f"python: {result['python']}", f"repo: {result['repo'] or 'not checked'}"]
    for check in result["checks"]:
        line = f"{LABELS.get(check['name'], check['name'])}: {check['state']}, {check['detail']}"
        if check["next"] and check["state"] not in ("ok", "found"):
            line += f"; next: {check['next']}"
        lines.append(line)
    if with_next:
        lines.append(f"next: {result['next'][-1]}")
    return "\n".join(lines)
