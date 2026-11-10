"""The index run and the status report.

Both return plain dictionaries. The commands print them. The MCP index tool
passes a finished or stopped report through `present_report` before it returns it.
"""

import contextlib
import json
import os
import shlex
import sqlite3
import stat
import time
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from converse_map import MapError, chunk, embed, exact, store, walk

MISSING = "no index yet: run `conv-map index` (it uploads the code to OpenRouter and costs money)"
INDEXING = "an index run is in progress; wait for it to finish"
PAID_INCOMPLETE = (
    "an index run stopped before any run finished; a rebuild would delete chunks already paid for; "
    "resume it instead: run `conv-map index`, or call the index tool without rebuild"
)
# Status adds this when there is no index. It is a size, not a bill: OpenRouter's price is not pinned here.
ESTIMATE_NOTE = (
    "files and bytes come from git's listing, before the deny list and the skip rules. "
    "tokens and cost stay unknown until an index run, because conv-map does not guess a price. "
    "Ask the person before you call the index tool to build. Its result reports tokens and cost in USD, or unknown when OpenRouter does not."
)


def incomplete(cause: str | None, log: Path | None) -> str:
    """The `incomplete` reason, with the cause the stopped run recorded, and the latest run log, when there are ones.

    The log is the latest run's, which is not always the run whose cause is shown: a later run can stop before
    it clears that cause. The log's first line says which run it is.
    """
    detail = f" ({cause})" if cause else ""
    reason = f"an index run stopped early{detail}; run `conv-map index` to finish it"
    return f"{reason}; the latest run log is at {log}" if log else reason


INCOMPLETE = incomplete(None, None)


def chunk_rules(conn: sqlite3.Connection) -> str:
    return f"the chunk rules or caps changed since this index was built; {store.rebuild_advice(conn)}"


def rebuild_reason(conn: sqlite3.Connection) -> str | None:
    """Why a written index needs `--rebuild`, or None.

    A run records the cause when the model starts to return vectors of another length. Otherwise
    the cause is changed chunk rules or caps; `created_at` marks the rules as written.
    """
    cause = store.get_meta(conn, "rebuild_cause")
    if cause:
        return f"the last index run found that {cause}"
    if store.get_meta(conn, "created_at") is not None and store.get_meta(conn, "chunker") != chunk.fingerprint():
        return chunk_rules(conn)
    return None


def committed(name: str) -> str:
    """Why an index that git tracks cannot be trusted. `name` is the folder as git tracks it."""
    alias = "" if name == store.FOLDER else f", a name that can reach {store.FOLDER}/"
    return (
        f"git tracks files under {name}/{alias}, so the index there may not be one conv-map built; "
        f"run `git rm -r --cached -- {shlex.quote(name)}`, then `conv-map index --rebuild`"
    )


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def summary_cost(value: float | None) -> str:
    """The cost figure in the CLI summary, in USD. "unknown" when the API omitted it, never zero."""
    return "unknown" if value is None else f"${value:.6f}"


def present_report(report: dict) -> dict:
    """The index report an agent reads. The numbers match the CLI summary.

    `tokens` and `cost_usd` keep their numbers when OpenRouter reported them, and are the string
    "unknown" when it did not. `cost` is the summary's cost figure, such as "$0.000001".
    """
    shown = dict(report)
    tokens, cost = report["tokens"], report["cost_usd"]
    shown["tokens"] = "unknown" if tokens is None else tokens
    shown["cost_usd"] = "unknown" if cost is None else cost
    shown["cost"] = summary_cost(cost)
    return shown


def rough_size(repo: str) -> dict:
    """How big a first build looks, from git's file list and each file's size. No file is read.

    Cheap enough to put on `status` when the index is missing. It is not a price.
    """
    root = walk.repo_root(repo)
    paths = walk.list_files(root)
    total = 0
    unreadable = 0
    for path in paths:
        parts = path.split("/")
        # The same boundary as walk.read_file: a link, or a path that leaves the repo, is not sized.
        if ".." in parts or "" in parts or path.startswith("/"):
            unreadable += 1
            continue
        try:
            info = (root / path).lstat()
        except OSError:
            unreadable += 1
            continue
        if not stat.S_ISREG(info.st_mode):
            unreadable += 1
            continue
        total += info.st_size
    return {
        "files": len(paths),
        "bytes": total,
        "unreadable": unreadable,
        "tokens": "unknown",
        "cost": "unknown",
        "note": ESTIMATE_NOTE,
    }


def unfinished_paid_run(root: Path) -> bool:
    """True when a rebuild would delete chunks from a run that never finished.

    Checked again under the run lock. A status read from before that lock can be stale.
    """
    try:
        conn = store.open_readonly(root)
    except store.NeedsRebuild:
        return False  # the file cannot be used; a rebuild is allowed to delete it
    if conn is None:
        return False
    try:
        if store.get_meta(conn, "last_indexed_at"):
            return False
        if rebuild_reason(conn):
            return False
        return store.chunk_count(conn) > 0
    finally:
        conn.close()


def run(
    repo: str, rebuild: bool = False, progress: Callable[[str], None] | None = None
) -> dict:
    """Walk the repo, chunk and embed new and changed files, and store them. Returns the report.

    A first build and a resume both start here. `rebuild` deletes the index after one small key
    check, then builds it again.

    `progress` gets one line before the first embedding request and one after each request.
    """
    started = time.perf_counter()
    progress = progress or (lambda line: None)
    store.check_sqlite()  # before the paid key check, and before --rebuild deletes anything
    root = walk.repo_root(repo)
    walk.list_files(root)  # a run whose files git cannot list stops before it creates anything
    store.check_folder(root)  # a linked `.conv-map` gets the link message, as in status
    name = walk.tracked_name(root, store.FOLDER)
    if name:
        raise MapError(committed(name))
    # The key check, before `.conv-map/` exists, so a run with no usable key leaves nothing behind.
    client = embed.Client()
    if rebuild and unfinished_paid_run(root):  # before the paid key check; the check under the lock stays as the race guard
        raise MapError(PAID_INCOMPLETE)
    if rebuild:  # one tiny paid request, so a bad key, no credits, or no network deletes nothing
        progress("checking the key with one small request before the rebuild")
        try:
            client.query("conv-map")
        except (embed.KeyRejected, embed.CallFailed, embed.TimedOut) as error:
            raise MapError(f"the rebuild stopped before it deleted anything: {error.message}") from None
    store.ensure_folder(root)
    begun = datetime.now(UTC)  # names this run's log
    # The log is made only under the lock, so a run that finds another run going makes none. Making it removes the
    # oldest logs, so 10 stay.
    with store.run_lock(root), store.new_log(root, begun) as (log_file, log_path):
        command = f"conv-map index{' --rebuild' if rebuild else ''} --repo {shlex.quote(str(root))}"
        store.write_log(log_file, f"{begun.isoformat(timespec='seconds')} {command}\n")

        def logged(line: str) -> None:
            progress(line)
            store.write_log(log_file, f"{_now()} {line}\n")

        try:
            # List again under the lock: a run that held it first may have indexed new files.
            paths = walk.list_files(root)
            if rebuild and unfinished_paid_run(root):
                raise MapError(PAID_INCOMPLETE)
            if rebuild:
                store.delete_index(root)
            conn = store.connect(root)
            try:
                report = _Run(conn, root, client, logged, started).run(paths)
            finally:
                conn.close()
        except MapError as error:
            ended = store.write_log(log_file, _ending(f"stopped with exit {error.exit_code}: {error.message}", error.report))
            # The run did work, its log says how it ended, and the path still shows that log.
            if error.report is not None and ended and store.names_log(log_file, log_path):
                # Changed in place: a new error of the same type does not fit `KeyRejected`, which takes no exit code.
                error.message = f"{error.message}; the log of this run is at {log_path}"
                error.args = (error.message,)
            raise
        except BaseException as error:  # Ctrl-C or a bug: the type only, since the text could hold anything
            store.write_log(log_file, _ending(f"stopped: {type(error).__name__}", None))
            raise
        store.write_log(log_file, _ending("finished", report))
        return report


def _ending(outcome: str, report: dict | None) -> str:
    """How the run ended, then its report."""
    return f"{_now()} {outcome}\n" + ("" if report is None else json.dumps(report, indent=2) + "\n")


class _Run:
    """One index run: walk, remove, then embed changed files in shared requests and commit each file whole."""

    def __init__(self, conn: sqlite3.Connection, root: Path, client: embed.Client, progress, started: float):
        self.conn, self.root, self.client, self.progress, self.started = conn, root, client, progress, started
        self.files = dict.fromkeys(("seen", "indexed", "new", "changed", "unchanged", "removed"), 0)
        self.skipped: Counter = Counter()
        self.denied: Counter = Counter()
        self.written = 0
        self.committed = 0  # changed files committed so far, in walk order
        self.embedded = 0
        self.tokens: int | None = 0
        self.cost: float | None = 0.0

    def report(self, stopped_early: str | None) -> dict:
        try:
            total = store.chunk_count(self.conn)
        except sqlite3.Error:
            total = None  # the database is failing too; the reason says why
        files = dict(self.files)
        files["indexed"] = files["unchanged"] + files["new"] + files["changed"]
        return {
            "repo": str(self.root),
            "index": str(store.db_path(self.root)),
            "files": files,
            "skipped": dict(sorted(self.skipped.items())),
            "denied": dict(sorted(self.denied.items())),
            "chunks": {"total": total, "written": self.written},
            "chunks_embedded": self.embedded,
            "tokens": self.tokens,
            "cost_usd": self.cost,
            "seconds": round(time.perf_counter() - self.started, 2),
            "stopped_early": stopped_early,
        }

    def run(self, paths: list[str]) -> dict:
        conn = self.conn
        try:
            created = store.get_meta(conn, "created_at")
            reason = rebuild_reason(conn)
            if reason:
                raise store.NeedsRebuild(reason)
            store.set_meta(conn, "run_state", "running")  # the first write: if it fails, nothing ran
            store.set_meta(conn, "stop_cause", "")  # a cause from an earlier run no longer applies
        except sqlite3.Error as error:
            raise store.index_error(store.db_path(self.root), error) from None
        done = 0
        changed: list[tuple[walk.Entry, bool, list[chunk.Chunk]]] = []  # (entry, is new, chunks), in walk order
        try:
            if created is None:
                # The fingerprint first: `created_at` marks the pair as written, so a run
                # that stops between the two writes writes both again next time.
                store.set_meta(conn, "chunker", chunk.fingerprint())
                store.set_meta(conn, "created_at", _now())
            stored = store.stored_files(conn)
            present: set[str] = set()
            for entry in walk.scan(self.root, paths):
                self.files["seen"] += 1
                if entry.category:
                    self.denied[entry.category] += 1
                elif entry.vanished:
                    pass  # gone since the listing: removed below
                elif entry.skip_reason:
                    present.add(entry.path)
                    self.skipped[entry.skip_reason] += 1
                    # SQLite cannot store a name that is not UTF-8, so that file is only counted.
                    storable = entry.skip_reason != walk.NAME_NOT_UTF8
                    if storable and stored.get(entry.path) != (entry.sha256, entry.skip_reason):
                        store.replace_file(conn, entry.path, entry.sha256, entry.skip_reason, [])
                else:
                    present.add(entry.path)
                    previous = stored.get(entry.path)
                    if previous == (entry.sha256, None):
                        self.files["unchanged"] += 1
                    else:
                        changed.append((entry, previous is None, chunk.chunk_file(entry.path, entry.text)))
                done += 1
            for path in sorted(stored.keys() - present):
                store.remove_file(conn, path)
                self.files["removed"] += 1
        except (OSError, sqlite3.Error) as error:
            reason = self.reason(error)
            self.record("stop_cause", reason)
            raise MapError(
                f"index stopped: {reason}; {done} of {len(paths)} files checked, and no file was embedded yet; "
                "run `conv-map index` again to resume",
                exit_code=1,
                report=self.report(reason),
            ) from error
        try:
            self.embed(changed)
            store.set_meta(conn, "last_indexed_at", _now())
            store.set_meta(conn, "run_state", "complete")
        except store.NeedsRebuild as error:  # the model now returns vectors of another length; only a rebuild helps
            # A new file that is not stored yet is still part of the rebuild; a changed one has its old rows.
            pending = sum(len(chunks) for _, new, chunks in changed[self.committed :] if new)
            cause = f"{error.message}; {store.rebuild_advice(conn, pending)}"
            self.record("rebuild_cause", cause)
            detail = self.partway(len(changed), cause)
            raise store.NeedsRebuild(detail, report=self.report(detail)) from error
        except embed.KeyRejected as error:  # the setup is wrong, so exit 2, but say how far the run got
            self.record("stop_cause", error.message)
            detail = self.partway(len(changed), error.message)
            raise embed.KeyRejected(
                f"{detail}; then run `conv-map index` again to resume", report=self.report(detail)
            ) from error
        except (embed.CallFailed, embed.TimedOut, OSError, sqlite3.Error) as error:
            cause = self.reason(error)
            self.record("stop_cause", cause)
            reason = f"stopped after {self.committed} of {len(changed)} changed files: {cause}"
            raise MapError(
                f"{reason}; run `conv-map index` again to resume", exit_code=1, report=self.report(reason)
            ) from error
        return self.report(None)

    def partway(self, changed_count: int, detail: str) -> str:
        """What a run spent before an exit-2 stop, then the cause."""
        tokens = "unknown" if self.tokens is None else format(self.tokens, "g")
        cost = summary_cost(self.cost)
        return (
            f"the run stopped partway, after {self.committed} of {changed_count} changed files, "
            f"with {self.embedded} chunks embedded, {tokens} tokens, and a cost of {cost}: {detail}"
        )

    def record(self, key: str, cause: str) -> None:
        """Record why the run stopped, so a later status can say it. Best effort: the index may be failing too."""
        with contextlib.suppress(sqlite3.Error):
            store.set_meta(self.conn, key, cause)

    def reason(self, error: Exception) -> str:
        """Why the run stopped. A damaged index file is bad setup instead: a new run fails the same way."""
        if isinstance(error, sqlite3.Error) and store.damaged(error):
            raise store.index_error(store.db_path(self.root), error) from None
        return error.message if isinstance(error, MapError) else f"{type(error).__name__}: {error}"

    def embed(self, changed: list[tuple[walk.Entry, bool, list[chunk.Chunk]]]) -> None:
        """Embed the changed files' chunks in the requests that `embed.batches` makes, across files.

        A file commits in its own transaction as soon as its last chunk has a vector. When a
        request fails, every file not yet committed keeps its old rows, and the next run resumes.
        """
        texts = [(n, chunk.situated_text(c)) for n, (_, _, chunks) in enumerate(changed) for c in chunks]
        vectors: list[list[list[float]]] = [[] for _ in changed]
        if texts:
            self.progress(f"embedding {len(texts)} chunks from {len(changed)} files")
        self.commit_ready(changed, vectors)  # a changed file with no chunks needs no request
        for batch in embed.batches(texts, text=lambda item: item[1]):
            result = self.client.documents([text for _, text in batch])
            for (n, _), vector in zip(batch, result.vectors, strict=True):
                vectors[n].append(vector)
            self.embedded += len(batch)
            self.tokens, self.cost = embed.add_known(self.tokens, result.tokens), embed.add_known(self.cost, result.cost)
            self.commit_ready(changed, vectors)
            self.progress(f"embedded {self.embedded} of {len(texts)} chunks")

    def commit_ready(self, changed: list[tuple[walk.Entry, bool, list[chunk.Chunk]]], vectors: list) -> None:
        """Commit, in walk order, every file whose chunks all have vectors now."""
        while self.committed < len(changed):
            entry, new, chunks = changed[self.committed]
            if len(vectors[self.committed]) < len(chunks):
                return
            rows = zip(chunks, vectors[self.committed], map(chunk.keyword_text, chunks), strict=True)
            self.written += store.replace_file(self.conn, entry.path, entry.sha256, None, rows)
            self.files["new" if new else "changed"] += 1
            vectors[self.committed] = []  # the vectors are stored now
            self.committed += 1


def status(repo: str) -> dict:
    """The state of the index, and whether each lens can be asked. It starts nothing, calls no
    network, and never changes the index."""
    result = _status(walk.repo_root(repo))
    # `schema_version` is set only when status read the index. A run may not have made one yet.
    lenses = _index_lenses(result["state"], result["reason"], readable=result["schema_version"] is not None)
    result["lenses"] = [*lenses, exact.ripgrep_status()]  # exact search needs no index
    return result


def _index_lenses(state: str, reason: str | None, readable: bool) -> list[dict]:
    """`available` means the lens can be asked. Status only reads the environment to find out."""
    if state in ("missing", "needs_rebuild") or not readable:
        return [{"name": name, "available": False, "reason": reason} for name in ("keyword", "vector")]
    vector = {"name": "vector", "available": True}
    key = os.environ.get(embed.KEY)
    if not key:
        vector = {"name": "vector", "available": False, "reason": embed.NO_KEY}
    elif not embed.header_safe(key):
        vector = {"name": "vector", "available": False, "reason": embed.BAD_KEY}
    return [{"name": "keyword", "available": True}, vector]


def _status(root: Path) -> dict:
    result = {
        "repo": str(root),
        "index": str(store.db_path(root)),
        "state": "ready",
        "reason": None,
        "schema_version": None,
        "model": None,
        "dimensions": None,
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
        dimensions = store.get_meta(conn, "dimensions")  # absent until the first vector is stored
        # Only after every read works, so a damaged index shows no half-read values.
        result.update(
            schema_version=store.SCHEMA_VERSION,  # open_readonly refuses any other version
            model=embed.MODEL,  # open_readonly refuses any other model
            dimensions=int(dimensions) if dimensions else None,
            last_indexed_at=last_indexed_at,
            files_indexed=files_indexed,
            skipped=skipped,
            chunks=chunks,
        )
        needs = None if indexing else rebuild_reason(conn)
        if needs:
            result.update(state="needs_rebuild", reason=needs)
        # `ready` needs a run that finished. A run that died before its first write left no state.
        elif not indexing and store.get_meta(conn, "run_state") != "complete":
            if store.lock_held(root):  # a run started after the first probe
                result.update(state="indexing", reason=INDEXING)
            else:
                log = store.latest_log(root)  # it only looks: status never writes a log
                result.update(state="incomplete", reason=incomplete(store.get_meta(conn, "stop_cause"), log))
    except sqlite3.Error as error:
        problem = store.index_error(store.db_path(root), error)
        if not isinstance(problem, store.NeedsRebuild):
            raise problem from None
        if not indexing:
            result.update(state="needs_rebuild", reason=problem.message)
    finally:
        conn.close()
    return result
