"""Exact text search (F-17): ripgrep finds a literal, case-sensitive string. No index, no key.

It returns the INDEX result shape with one lens, `exact`. ripgrep never opens a file on the
walk module's deny list, and the lens drops any hit on that list as well.
"""

import base64
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from codegrasp import CodegraspError, walk

LIMIT, MAX_LIMIT = 20, 200  # exact hits are cheap, but a common string can match thousands of lines
# NOTE: one constant for the whole search; add a flag if a real repo needs more time.
TIMEOUT = 20  # seconds
SNIPPET_CHARS = 300  # a longer matched line is cut to a window around the first match
NO_RIPGREP = (
    "ripgrep (rg) is not on the PATH; exact search needs it: install it, "
    "for example with `brew install ripgrep` or `apt-get install ripgrep`"
)
# ripgrep's line for a file or folder it could not read, such as "rg: a.rb: Permission denied (os error 13)".
_READ_ERROR = re.compile(r"rg: (.+) \(os error \d+\)")
_GLOB_SPECIAL = re.compile(r"([\\*?\[\]{}! ])")


def ripgrep_status() -> dict:
    """The `exact` entry for `status`. It looks ripgrep up on the PATH and never runs it."""
    command = shutil.which("rg")
    if command is None:
        return {"name": "exact", "available": False, "reason": NO_RIPGREP}
    return {"name": "exact", "available": True, "command": command}


def search(repo: str, text: str, limit: int = LIMIT) -> dict:
    """The lines that hold `text`, sorted by path and line, cut to `limit`, in the INDEX result shape."""
    if not text:
        raise CodegraspError('the text is empty; give the exact string to find, such as `codegrasp exact "def total"`')
    if "\n" in text or "\r" in text:
        raise CodegraspError("the text holds a line break; exact search matches within one line, so search for one line")
    if "\0" in text:
        raise CodegraspError("the text holds a NUL byte, which exact search cannot match")
    if not 1 <= limit <= MAX_LIMIT:
        raise CodegraspError(f"--limit must be from 1 to {MAX_LIMIT}, not {limit}")
    root = walk.repo_root(repo)
    command = shutil.which("rg")
    if command is None:
        raise CodegraspError(NO_RIPGREP)
    deadline = time.monotonic() + TIMEOUT
    try:
        select, problem = _selection(command, root, deadline)
        if problem:
            return _result([], problem)
        # NOTE: reads all of ripgrep's output before it sorts and cuts. Each file stops at limit + 1 matches. If a large
        # repo makes this slow, stream the output and stop early.
        found = _run([*select, "--json", "--fixed-strings", "--max-count", str(limit + 1), "-e", text], root, deadline)
    except subprocess.TimeoutExpired:
        return _result([], {"name": "exact", "status": "timeout", "reason": f"ripgrep did not finish in {TIMEOUT:g} seconds"})
    try:
        hits = sorted(_hits(found.stdout), key=lambda hit: (hit["path"], hit["start_line"]))
    except (ValueError, LookupError, TypeError, AttributeError):  # not JSON, bad base64, or a missing field
        return _result([], _failed("ripgrep printed output that is not its JSON lines"))
    hits = [hit for hit in hits if walk.deny_match(hit["path"]) is None]  # never trust a glob alone
    problem = _problem(found)
    if problem:
        return _result(hits[:limit], problem)
    notes = []
    if len(hits) > limit:
        notes.append(f"showing the first {limit} matches; narrow the text or raise --limit")
    unread = _read_errors(found)
    if unread:
        notes.append(f"could not read {len(unread)} file{'s' if len(unread) > 1 else ''}; first: {unread[0]}")
    lens = {"name": "exact", "status": "answered"}
    if notes:
        lens["note"] = "; ".join(notes)
    return _result(hits[:limit], lens)


def _selection(command: str, root: Path, deadline: float) -> tuple[list[str], dict | None]:
    """The ripgrep arguments that pick the files to search, and the failed lens entry when listing them failed.

    They pick the files git lists: hidden files too, but no `.git` (the folder, or the file of a worktree), nothing on
    the deny list, and no `.ignore`, `.rgignore`, or ignore file above the repo, which git does not read either.
    """
    select = [command, "--no-config", "--hidden", "--no-ignore-dot", "--no-ignore-parent", "--glob", "!.git"]
    for pattern, _ in walk.DENY:
        select += ["--iglob", f"!{pattern}"]
    listed = _run([*select, "--files", "--null"], root, deadline)
    problem = _problem(listed)
    if problem:
        return select, problem
    # `--iglob` folds letter case less than the walk does (`.htpaßwd`, `ſecrets.yml`), so each listed path that the
    # deny list still covers gets its own exclusion, and ripgrep never opens it.
    for raw in listed.stdout.split(b"\0"):
        path = os.fsdecode(raw)
        if raw and walk.deny_match(path):
            select += ["--glob", "!/" + _GLOB_SPECIAL.sub(r"\\\1", path)]
    return select, None


def _run(args: list[str], root: Path, deadline: float) -> subprocess.CompletedProcess:
    # stdin is closed: with no path, ripgrep searches a piped stdin, such as the MCP server's protocol channel.
    return subprocess.run(
        args,
        cwd=root,
        env=walk.child_env(),  # no OPENROUTER_API_KEY
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=max(deadline - time.monotonic(), 0.001),
    )


def _stderr(done: subprocess.CompletedProcess) -> list[str]:
    return sorted(line for line in done.stderr.decode("utf-8", "replace").splitlines() if line.strip())


def _read_errors(done: subprocess.CompletedProcess) -> list[str]:
    """Each file ripgrep could not read, as "path: error", when every stderr line is a read error."""
    if done.returncode != 2:
        return []
    matches = [_READ_ERROR.fullmatch(line) for line in _stderr(done)]
    return [match[1] for match in matches] if matches and all(matches) else []


def _problem(done: subprocess.CompletedProcess) -> dict | None:
    """The failed lens entry, or None when ripgrep ran: a match, no match, or only files it could not read."""
    if done.returncode in (0, 1) or _read_errors(done):
        return None
    lines = _stderr(done)
    other = next((line for line in lines if not _READ_ERROR.fullmatch(line)), None)
    if done.returncode == 2 and other:
        return _failed(other[:200])
    return _failed(f"ripgrep exited with code {done.returncode}" + (f": {lines[0][:200]}" if lines else ""))


def _failed(reason: str) -> dict:
    return {"name": "exact", "status": "failed", "reason": reason}


def _result(hits: list[dict], lens: dict) -> dict:
    return {"hits": hits, "lenses": [lens]}


def _raw(field: dict) -> bytes:
    """ripgrep sends `text`, or `bytes` in base64 when the path or line is not valid UTF-8."""
    return field["text"].encode() if "text" in field else base64.b64decode(field["bytes"], validate=True)


def _hits(stdout: bytes) -> list[dict]:
    hits = []
    for line in stdout.splitlines():
        message = json.loads(line)
        if message["type"] != "match":  # begin, end, and summary
            continue
        data = message["data"]
        raw = _raw(data["lines"]).removesuffix(b"\n").removesuffix(b"\r")
        snippet = raw.decode("utf-8", "replace")
        truncated = len(snippet) > SNIPPET_CHARS
        if truncated:  # keep the first match, with some of the line before it
            first = len(raw[: data["submatches"][0]["start"]].decode("utf-8", "replace"))
            begin = max(0, min(first - 100, len(snippet) - SNIPPET_CHARS))
            snippet = snippet[begin : begin + SNIPPET_CHARS]
        number = data["line_number"]
        hits.append(
            {
                "path": _raw(data["path"]).decode("utf-8", "replace"),
                "start_line": number,
                "end_line": number,
                "snippet": snippet,
                "found_by": ["exact"],
                "truncated": truncated,
            }
        )
    return hits
