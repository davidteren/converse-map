"""Exact text search (F-17): ripgrep finds a literal, case-sensitive string. No index, no key.

It returns the INDEX result shape with one lens, `exact`. ripgrep never searches a file on the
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
    "ripgrep (rg) is not on the PATH of the process that started CodeGrasp, and exact search needs it; "
    "install it (for example with `brew install ripgrep` or `apt-get install ripgrep`) and run the command again, "
    "or put it on the PATH of the shell that starts the agent and restart the agent"
)
# ripgrep's line for a file or folder it could not read, such as "rg: a.rb: Permission denied (os error 13)".
_READ_ERROR = re.compile(r"rg: (?:\./)?(.+) \(os error \d+\)")
_GLOB_SPECIAL = re.compile(r"[\\*?\[\]{}!]|\s")


def _literal(path: str) -> str:
    """`path` as a glob that matches only itself. Whitespace goes in a class, because ripgrep trims it from the end."""
    return _GLOB_SPECIAL.sub(lambda char: f"[{char[0]}]" if char[0].isspace() else f"\\{char[0]}", path)


def _ripgrep() -> str | None:
    """The absolute path of ripgrep on the PATH, or None. A relative PATH entry would not hold in the repo folder."""
    command = shutil.which("rg")
    return None if command is None else os.path.abspath(command)


def ripgrep_status() -> dict:
    """The `exact` entry for `status`. It looks ripgrep up on the PATH and never runs it."""
    command = _ripgrep()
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
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:  # a lone surrogate, such as one an MCP client sent
        raise CodegraspError("the text holds a character that is not valid Unicode, which exact search cannot match") from None
    if not 1 <= limit <= MAX_LIMIT:
        raise CodegraspError(f"--limit must be from 1 to {MAX_LIMIT}, not {limit}")
    root = walk.repo_root(repo)
    command = _ripgrep()
    if command is None:
        raise CodegraspError(NO_RIPGREP)
    deadline = time.monotonic() + TIMEOUT
    select, ended = _selection(command, root, deadline)
    if ended:
        return _result([], ended)
    try:
        # NOTE: reads all of ripgrep's output before it sorts and cuts. Each file stops at limit + 1 matches. If a large
        # repo makes this slow, stream the output and stop early.
        found = _run([*select, "--json", "--fixed-strings", "--max-count", str(limit + 1), "-e", text], root, deadline)
    except subprocess.TimeoutExpired:
        reason = f"ripgrep did not finish in {TIMEOUT:g} seconds; narrow the text"
        return _result([], {"name": "exact", "status": "timeout", "reason": reason})
    problem = _problem(found)
    if problem and found.returncode != 2:  # killed, or an exit code ripgrep does not give: its output is not trusted
        return _result([], problem)
    try:
        hits = sorted(_hits(found.stdout), key=lambda hit: (hit["path"], hit["start_line"]))
    except (ValueError, LookupError, TypeError, AttributeError):  # not JSON, bad base64, or a missing field
        return _result([], _failed("ripgrep printed output that is not its JSON lines"))
    denied = {path for path in {hit["path"] for hit in hits} if walk.deny_match(path)}  # never trust a glob alone
    hits = [hit for hit in hits if hit["path"] not in denied]
    if problem:
        return _result(hits[:limit], problem)
    notes = []
    if len(hits) > limit:
        shown = "the first match" if limit == 1 else f"the first {limit} matches"
        notes.append(f"showing {shown}; narrow the text" + ("" if limit == MAX_LIMIT else " or raise --limit"))
    unread = _unread_note(found)
    if unread:
        notes.append(unread)
    lens = {"name": "exact", "status": "answered"}
    if notes:
        lens["note"] = "; ".join(notes)
    return _result(hits[:limit], lens)


def _selection(command: str, root: Path, deadline: float) -> tuple[list[str], dict | None]:
    """The ripgrep arguments that pick the files to search, and the lens entry when the search ends here: the listing
    failed or timed out, or it found no file to search.

    They pick the files git lists: hidden files too, but no `.git` (the folder, or the file of a worktree), nothing on
    the deny list, nothing git's excludes file ignores, nothing inside a nested repo or a submodule, and no `.ignore`,
    `.rgignore`, or ignore file above the repo, which git does not read either. Ignore rules match letter case the way
    git's core.ignoreCase says.
    `--no-ignore-messages` keeps a bad line in an ignore file, which can sit in a denied folder, out of every reason.
    """
    timeout = {
        "name": "exact",
        "status": "timeout",
        "reason": f"exact search could not list and check the repo's files in {TIMEOUT:g} seconds; "
        "narrowing the text will not help",
    }
    select = [
        command, "--no-config", "--hidden", "--no-ignore-dot", "--no-ignore-parent", "--no-ignore-messages",
        "--glob", "!.git",
    ]
    # ripgrep's own pick of a global ignore file can differ from git's, so it reads git's, and only that.
    select.append("--no-ignore-global")
    excludes = walk.excludes_file(root)
    if excludes:
        select += ["--ignore-file", str(excludes)]
    if walk.ignore_case(root):  # git's default on macOS: `Secrets/` falls under a `secrets/` rule
        select.append("--ignore-file-case-insensitive")
    for pattern, _ in walk.DENY:
        select += ["--iglob", f"!{pattern}"]
    # git lists a nested repo or a submodule as one entry, and the walk reads nothing in it. ripgrep would search it,
    # and without the outer repo's ignore rules.
    for path in walk.list_files(root):
        folder = path.rstrip("/")
        if (root / folder).is_dir() and not (root / folder).is_symlink():
            select += ["--glob", f"!/{_literal(folder)}/"]
    try:
        listed = _run([*select, "--files", "--null"], root, deadline)
    except subprocess.TimeoutExpired:
        return select, timeout
    problem = _problem(listed)
    if problem:
        return select, problem
    # `--iglob` folds letter case less than the walk does (`.htpaßwd`, `ſecrets.yml`), so each listed path that the
    # deny list still covers gets its own exclusion, and ripgrep never opens it.
    # NOTE: checks every listed path, about 8 seconds per 100,000 paths, inside the timeout. If a repo that large needs
    # it, check only the paths that are not ASCII, where --iglob and casefold can differ.
    searchable = False
    for raw in filter(None, listed.stdout.split(b"\0")):
        if time.monotonic() >= deadline:
            return select, timeout
        path = os.fsdecode(raw)
        if walk.deny_match(path):
            select += ["--glob", f"!/{_literal(path)}"]
        else:
            searchable = True
    if not searchable:  # ripgrep fails a search with no file to read, but nothing to search is an empty answer
        answered = {"name": "exact", "status": "answered"}
        unread = _unread_note(listed)  # an unreadable folder may have held the only files
        return select, {**answered, "note": unread} if unread else answered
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
    """Each file or folder ripgrep could not read, as "path: error", when every stderr line is a read error."""
    if done.returncode != 2:
        return []
    matches = [_READ_ERROR.fullmatch(line) for line in _stderr(done)]
    return [match[1] for match in matches] if matches and all(matches) else []


def _unread_note(done: subprocess.CompletedProcess) -> str | None:
    """The note that names what ripgrep could not read, or None."""
    unread = _read_errors(done)
    if not unread:
        return None
    what = "file or folder" if len(unread) == 1 else "files or folders"
    return f"could not read {len(unread)} {what}; first: {unread[0]}"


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
        if truncated:  # keep the first match, and some of the line before it when the match leaves room
            match = data["submatches"][0]
            first = len(raw[: match["start"]].decode("utf-8", "replace"))
            lead = min(100, max(0, SNIPPET_CHARS - len(raw[match["start"] : match["end"]].decode("utf-8", "replace"))))
            begin = max(0, min(first - lead, len(snippet) - SNIPPET_CHARS))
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
