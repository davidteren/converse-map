"""Bounded maps and source reads for an indexed Git collection.

Labels come from paths and indexed headings. They are observations, not inferred
topics. These operations never build an index or call an embedding service.
"""

import sqlite3
import stat
from collections import Counter
from contextlib import contextmanager

from codegrasp import CodegraspError, index, store, walk

MAP_LIMIT, MAX_MAP_LIMIT = 50, 100
READ_LINES, MAX_READ_LINES = 80, 200
READ_CHARS, MAX_READ_CHARS = 12000, 20000
MAX_HEADINGS, MAX_LABEL_CHARS = 5, 200


def relative_path(value: str, *, allow_empty: bool = False) -> str:
    """Accept one literal relative path, never a traversal or a glob."""
    if value.startswith("/"):
        raise CodegraspError("path must be relative to the Git root")
    value = value.rstrip("/")
    if not value and allow_empty:
        return ""
    if not value or value.startswith("/") or "\\" in value or any(
        part in ("", ".", "..") for part in value.split("/")
    ) or any(ord(c) < 32 for c in value):
        raise CodegraspError("path must be relative to the Git root, without dot segments or control characters")
    return value


def _inside(path: str, prefix: str) -> bool:
    return not prefix or path == prefix or path.startswith(prefix + "/")


def _regular(root, path: str) -> bool:
    """Check names without opening content. A map must not disclose a former link target."""
    current = root
    try:
        for part in path.split("/"):
            current = current / part
            mode = current.lstat().st_mode
            if stat.S_ISLNK(mode):
                return False
        return stat.S_ISREG(mode)
    except OSError:
        return False


@contextmanager
def _snapshot(repo):
    root = walk.repo_root(repo)
    store.check_folder(root)
    tracked = walk.tracked_name(root, store.FOLDER)
    if tracked:
        raise CodegraspError(index.committed(tracked))
    conn = store.open_readonly(root)
    if conn is None:
        raise CodegraspError(index.INDEXING if store.lock_held(root) else index.MISSING)
    try:
        store.begin_read(conn)
        reason = index.rebuild_reason(conn)
        if reason:
            raise store.NeedsRebuild(reason)
        yield root, conn
    except sqlite3.Error as error:
        raise store.index_error(store.db_path(root), error) from None
    finally:
        conn.close()


def map(repo: str, prefix: str = "", limit: int = MAP_LIMIT, offset: int = 0) -> dict:
    """List immediate children of a prefix, with coverage for all descendants.

Coverage compares the stored index with the current Git listing. Content freshness
is not checked here; read verifies the source hash before returning source text.
"""
    prefix = relative_path(prefix, allow_empty=True)
    if not 1 <= limit <= MAX_MAP_LIMIT or offset < 0:
        raise CodegraspError(f"limit must be 1 to {MAX_MAP_LIMIT} and offset must be zero or greater")
    with _snapshot(repo) as (root, conn):
        stored = store.stored_files(conn)
        paths = [p for p in walk.list_files(root) if _inside(p, prefix)]
        coverage = {"listed_files": len(paths), "indexed_files": 0, "skipped_files": 0,
                    "skipped": Counter(), "denied": Counter(), "unindexed_files": 0}
        children = {}
        for path in paths:
            denied = walk.deny_match(path)
            if denied:
                coverage["denied"][denied[1]] += 1
                continue
            reason = walk.name_skip(path)
            if not _regular(root, path):
                reason = "not a regular file"
            recorded = stored.get(path)
            if not reason and recorded:
                reason = recorded[1]
            indexed = recorded is not None and reason is None
            if reason:
                coverage["skipped_files"] += 1
                coverage["skipped"][reason] += 1
            elif indexed:
                coverage["indexed_files"] += 1
            else:
                coverage["unindexed_files"] += 1
            suffix = path[len(prefix) + 1:] if prefix and path != prefix else path
            child = prefix if path == prefix else "/".join(filter(None, (prefix, suffix.split("/", 1)[0])))
            kind = "file" if child == path else "directory"
            entry = children.setdefault(child, {
                "path": child, "kind": kind, "heading": None, "headings": [],
                "headings_total": 0, "headings_truncated": False, "count": 0,
                "sha256": recorded[0] if kind == "file" and recorded else None,
                "indexed_files": 0, "skipped_files": 0,
                "status": ("indexed" if indexed else "skipped" if reason else "unindexed") if kind == "file" else None,
                "skip_reason": reason if kind == "file" else None,
            })
            entry["count"] += 1
            entry["indexed_files"] += int(indexed)
            entry["skipped_files"] += int(reason is not None)
        ordered = sorted(children.values(), key=lambda e: (e["kind"] != "directory", e["path"]))
        page = ordered[offset:offset + limit]
        for entry in page:
            if entry["kind"] != "file" or entry["status"] != "indexed":
                continue
            rows = conn.execute(
                "SELECT heading, min(start_line), max(end_line) FROM chunks "
                "WHERE path = ? AND heading IS NOT NULL GROUP BY heading ORDER BY min(start_line)",
                (entry["path"],),
            ).fetchall()
            entry["headings_total"] = len(rows)
            entry["headings"] = [{"heading": heading[:MAX_LABEL_CHARS], "start_line": start, "end_line": end}
                                 for heading, start, end in rows[:MAX_HEADINGS]]
            entry["heading"] = entry["headings"][0]["heading"] if rows else None
            entry["headings_truncated"] = len(rows) > MAX_HEADINGS or any(
                len(heading) > MAX_LABEL_CHARS for heading, _, _ in rows[:MAX_HEADINGS])
        coverage["skipped"] = dict(sorted(coverage["skipped"].items()))
        coverage["denied"] = dict(sorted(coverage["denied"].items()))
        state = "indexing" if store.lock_held(root) else store.get_meta(conn, "run_state") or "incomplete"
        return {"repo": str(root), "prefix": prefix, "indexed_at": store.get_meta(conn, "last_indexed_at"),
                "state": state, "freshness": "index snapshot; read verifies each source hash",
                "entries": page, "coverage": coverage,
                "pagination": {"offset": offset, "limit": limit, "total": len(ordered),
                               "next_offset": offset + limit if offset + limit < len(ordered) else None}}


def read(repo: str, path: str, start_line: int = 1, end_line: int | None = None,
         max_chars: int = READ_CHARS) -> dict:
    """Read a bounded line range only when its bytes still match the indexed hash."""
    path = relative_path(path)
    if start_line < 1 or (end_line is not None and end_line < start_line):
        raise CodegraspError("start_line must be positive and end_line must not precede it")
    if not 1 <= max_chars <= MAX_READ_CHARS:
        raise CodegraspError(f"max_chars must be 1 to {MAX_READ_CHARS}")
    if walk.deny_match(path) or walk.name_skip(path):
        raise CodegraspError("this path is excluded by the index rules")
    with _snapshot(repo) as (root, conn):
        row = conn.execute("SELECT sha256, skip_reason FROM files WHERE path = ?", (path,)).fetchone()
        if row is None or row[1] is not None or not row[0]:
            raise CodegraspError("this file has no indexed source; run an explicit index command first")
        if path not in walk.list_files(root):
            raise CodegraspError("this file is no longer in the Git file listing; refresh the index explicitly")
        source = walk.read_file(root, path)
        if source.vanished or source.skip_reason or source.text is None:
            raise CodegraspError(f"cannot read indexed source: {source.skip_reason or 'file is gone'}")
        if source.sha256 != row[0]:
            raise CodegraspError("source changed since indexing; refresh the index explicitly before reading")
        # Match the chunker's newline convention without changing source bytes.
        lines = source.text.split("\n")
        if lines[-1] == "":
            lines.pop()
        if start_line > len(lines) and not (start_line == 1 and not lines):
            raise CodegraspError(f"start_line is past the end of this file ({len(lines)} lines)")
        wanted_end = min(end_line if end_line is not None else len(lines), len(lines))
        line_cap = READ_LINES if end_line is None else MAX_READ_LINES
        capped_end = min(wanted_end, start_line + line_cap - 1)
        selected = "\n".join(lines[start_line - 1:capped_end])
        if capped_end >= start_line and (capped_end < len(lines) or source.text.endswith("\n")):
            selected += "\n"
        content = selected[:max_chars]
        count = content.count("\n") + int(bool(content) and not content.endswith("\n"))
        actual_end = start_line + count - 1 if count else start_line - 1
        truncated = len(content) < len(selected) or capped_end < wanted_end
        # A character cut inside a line repeats that line on the next request.
        partial_line = len(content) < len(selected) and not content.endswith("\n")
        next_line = actual_end if partial_line else actual_end + 1
        return {"repo": str(root), "path": path, "start_line": start_line, "end_line": actual_end,
                "content": content, "sha256": source.sha256, "truncated": truncated,
                "total_lines": len(lines), "next_start_line": next_line if next_line <= len(lines) else None}
