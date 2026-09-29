"""The index run and the status report.

Both return plain dictionaries. The command prints them now, and EP-05's MCP
tools will return them as they are.
"""

import shlex
import sqlite3
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from codegrasp import CodegraspError, chunk, embed, store, walk

MISSING = "no index yet: a person builds the first index in a terminal with `codegrasp index`"
INDEXING = "an index run is in progress; wait for it to finish"
INCOMPLETE = "the last index run stopped early; run `codegrasp index` to finish it"
CHUNK_RULES = f"the chunk rules or caps changed since this index was built; {store.REBUILD}"
def committed(name: str) -> str:
    """Why an index that git tracks cannot be trusted. `name` is the folder as git tracks it."""
    alias = "" if name == store.FOLDER else f", a name that can reach {store.FOLDER}/"
    return (
        f"git tracks files under {name}/{alias}, so the index there may not be one CodeGrasp built; "
        f"run `git rm -r --cached -- {shlex.quote(name)}`, then `codegrasp index --rebuild`"
    )


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def run(repo: str, rebuild: bool = False) -> dict:
    """Walk the repo, chunk new and changed files, and store them. Returns the report."""
    started = time.perf_counter()
    root = walk.repo_root(repo)
    walk.list_files(root)  # a run whose files git cannot list stops before it creates anything
    store.check_folder(root)  # a linked `.codegrasp` gets the link message, as in status
    name = walk.tracked_name(root, store.FOLDER)
    if name:
        raise CodegraspError(committed(name))
    # The key check, before `.codegrasp/` exists and before --rebuild deletes anything,
    # so a run that cannot start leaves nothing behind and never destroys an index.
    client = embed.Client()
    store.ensure_folder(root)
    with store.run_lock(root):
        # List again under the lock: a run that held it first may have indexed new files.
        paths = walk.list_files(root)
        if rebuild:
            store.delete_index(root)
        conn = store.connect(root)
        try:
            return _run(conn, root, paths, started, client)
        finally:
            conn.close()


def _run(conn: sqlite3.Connection, root: Path, paths: list[str], started: float, client: embed.Client) -> dict:
    files = dict.fromkeys(("seen", "indexed", "new", "changed", "unchanged", "removed"), 0)
    skipped: Counter = Counter()
    denied: Counter = Counter()
    written = 0

    def report(stopped_early: str | None) -> dict:
        try:
            total = store.chunk_count(conn)
        except sqlite3.Error:
            total = None  # the database is failing too; the reason says why
        return {
            "repo": str(root),
            "index": str(store.db_path(root)),
            "files": files,
            "skipped": dict(sorted(skipped.items())),
            "denied": dict(sorted(denied.items())),
            "chunks": {"total": total, "written": written},
            "seconds": round(time.perf_counter() - started, 2),
            "stopped_early": stopped_early,
        }

    present: set[str] = set()
    done = 0
    try:
        created = store.get_meta(conn, "created_at")
        if created is not None and store.get_meta(conn, "chunker") != chunk.fingerprint():
            raise store.NeedsRebuild(CHUNK_RULES)
        store.set_meta(conn, "run_state", "running")  # the first write: if it fails, nothing ran
    except sqlite3.Error as error:
        raise store.index_error(store.db_path(root), error) from None
    try:
        if created is None:
            # The fingerprint first: `created_at` marks the pair as written, so a run
            # that stops between the two writes writes both again next time.
            store.set_meta(conn, "chunker", chunk.fingerprint())
            store.set_meta(conn, "created_at", _now())
        stored = store.stored_files(conn)
        for entry in walk.scan(root, paths):
            files["seen"] += 1
            if entry.category:
                denied[entry.category] += 1
            elif entry.vanished:
                pass  # gone since the listing: removed below
            elif entry.skip_reason:
                present.add(entry.path)
                skipped[entry.skip_reason] += 1
                # SQLite cannot store a name that is not UTF-8, so that file is only counted.
                storable = entry.skip_reason != walk.NAME_NOT_UTF8
                if storable and stored.get(entry.path) != (entry.sha256, entry.skip_reason):
                    store.replace_file(conn, entry.path, entry.sha256, entry.skip_reason, [])
            else:
                present.add(entry.path)
                previous = stored.get(entry.path)
                if previous == (entry.sha256, None):
                    files["unchanged"] += 1
                else:
                    chunks = chunk.chunk_file(entry.path, entry.text)
                    vectors = client.documents([chunk.situated_text(c) for c in chunks]).vectors
                    rows = zip(chunks, vectors, map(chunk.keyword_text, chunks), strict=True)
                    written += store.replace_file(conn, entry.path, entry.sha256, None, rows)
                    files["new" if previous is None else "changed"] += 1
                files["indexed"] += 1
            done += 1
        for path in sorted(stored.keys() - present):
            store.remove_file(conn, path)
            files["removed"] += 1
        store.set_meta(conn, "last_indexed_at", _now())
        store.set_meta(conn, "run_state", "complete")
    except (OSError, sqlite3.Error) as error:
        if isinstance(error, sqlite3.Error) and store.damaged(error):
            raise store.index_error(store.db_path(root), error) from None  # a new run fails the same way
        reason = f"{type(error).__name__}: {error}"
        raise CodegraspError(
            f"index stopped: {reason}; {done} of {len(paths)} files done; "
            "run `codegrasp index` again to resume",
            exit_code=1,
            report=report(reason),
        ) from error
    return report(None)


def status(repo: str) -> dict:
    """The state of the index. It starts nothing and never changes the index."""
    root = walk.repo_root(repo)
    result = {
        "repo": str(root),
        "index": str(store.db_path(root)),
        "state": "ready",
        "reason": None,
        "schema_version": None,
        "last_indexed_at": None,
        "files_indexed": None,
        "chunks": None,
        "skipped": {},
        "lenses": [],
    }
    store.check_folder(root)
    name = walk.tracked_name(root, store.FOLDER)
    if name:
        result.update(state="needs_rebuild", reason=committed(name))
        return result
    indexing = store.lock_held(root)
    if indexing:
        result.update(state="indexing", reason=INDEXING)
    try:
        conn = store.open_readonly(root)
    except store.NeedsRebuild as error:
        if not indexing:
            result.update(state="needs_rebuild", reason=error.message)
        return result
    if conn is None:
        if not indexing:
            result.update(state="missing", reason=MISSING)
        return result
    try:
        store.begin_read(conn)
        last_indexed_at = store.get_meta(conn, "last_indexed_at")
        files_indexed, skipped = store.file_counts(conn)
        chunks = store.chunk_count(conn)
        # Only after every read works, so a damaged index shows no half-read values.
        result.update(
            schema_version=store.SCHEMA_VERSION,  # open_readonly refuses any other version
            last_indexed_at=last_indexed_at,
            files_indexed=files_indexed,
            skipped=skipped,
            chunks=chunks,
        )
        created = store.get_meta(conn, "created_at")
        if not indexing and created is not None and store.get_meta(conn, "chunker") != chunk.fingerprint():
            result.update(state="needs_rebuild", reason=CHUNK_RULES)
        # `ready` needs a run that finished. A run that died before its first write left no state.
        elif not indexing and store.get_meta(conn, "run_state") != "complete":
            if store.lock_held(root):  # a run started after the first probe
                result.update(state="indexing", reason=INDEXING)
            else:
                result.update(state="incomplete", reason=INCOMPLETE)
    except sqlite3.Error as error:
        problem = store.index_error(store.db_path(root), error)
        if not isinstance(problem, store.NeedsRebuild):
            raise problem from None
        if not indexing:
            result.update(state="needs_rebuild", reason=problem.message)
    finally:
        conn.close()
    return result
