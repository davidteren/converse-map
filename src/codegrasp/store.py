"""The SQLite index under `.codegrasp/`: open it, lock it, and write one file at a time.

This module does the SQLite work and owns every file in `.codegrasp/`: the index, its
`.gitignore`, the run lock, and the run logs. `index.py` walks, reads, chunks, and calls it.
Schema 2 indexes remain readable. A write upgrades them to schema 3 without
discarding chunks, keyword rows, or paid embeddings.
"""

import fcntl
import os
import sqlite3
import stat
import struct
import time
from collections.abc import Iterable, Iterator, Sequence
from contextlib import closing, contextmanager, suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import IO

from codegrasp import CodegraspError
from codegrasp.chunk import Chunk
from codegrasp.embed import MODEL

SCHEMA_VERSION = 3
READABLE_VERSIONS = (2, SCHEMA_VERSION)
FOLDER = ".codegrasp"
DB_NAME = "index.sqlite"
LOCK_NAME = "index.lock"
LOGS = "logs"  # one log for each index run that takes the lock, named by its UTC start time
LOG_NAME_FORMAT = "%Y-%m-%dT%H-%M-%SZ.log"  # fixed width, so name order is time order
KEEP_LOGS = 10  # a new log removes the oldest, so this many stay
REBUILD = "run `codegrasp index --rebuild`"
BUSY = (
    "an index run is still going in this repo (it may be an earlier call that timed out); "
    "call status to see when it ends"
)

class NeedsRebuild(CodegraspError):
    """The index is from another schema version or embedding model, or it is not a readable index."""


_SCHEMA = f"""
BEGIN;
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE files (path TEXT PRIMARY KEY, sha256 TEXT, skip_reason TEXT);
CREATE TABLE chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT NOT NULL REFERENCES files(path) ON DELETE CASCADE,
    start_line INTEGER NOT NULL,
    end_line INTEGER NOT NULL,
    kind TEXT NOT NULL,
    symbol TEXT,
    heading TEXT,
    text TEXT NOT NULL,
    vector BLOB
);
CREATE INDEX chunks_by_path ON chunks(path);
CREATE VIRTUAL TABLE chunks_fts USING fts5(keyword_text, tokenize = 'porter unicode61');
-- A delete takes a row's words out of the keyword index at once. Without this, a marker only hides them.
INSERT INTO chunks_fts(chunks_fts, rank) VALUES ('secure-delete', 1);
INSERT INTO meta(key, value) VALUES ('model', '{MODEL}');
PRAGMA user_version = {SCHEMA_VERSION};
COMMIT;
"""
NO_FTS5 = (
    f"this Python's SQLite ({sqlite3.sqlite_version}) has no FTS5, which keyword search needs; "
    "use a Python whose SQLite has it"
)


def folder(root: Path) -> Path:
    return root / FOLDER


def logs_folder(root: Path) -> Path:
    return folder(root) / LOGS


def _open_logs(root: Path) -> int:
    """The logs folder, opened without following a link at it. Raises OSError, also when a link is there."""
    return os.open(logs_folder(root), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)


def _log_time(name: str) -> datetime | None:
    """The time in a run log's name, or None for a name that CodeGrasp does not make."""
    with suppress(ValueError):
        when = datetime.strptime(name, LOG_NAME_FORMAT).replace(tzinfo=UTC)
        if when.strftime(LOG_NAME_FORMAT) == name:  # the exact form: no short field, no non-ASCII digit
            return when
    return None


def _run_logs(names: Iterable[str]) -> list[str]:
    """The run log names among `names`, oldest first."""
    return sorted(name for name in names if _log_time(name))


@contextmanager
def new_log(root: Path, begun: datetime) -> Iterator[tuple[IO[str], Path] | tuple[None, None]]:
    """This index run's own log and its path, or None twice when it cannot be made. Call it under the lock.

    The name is the UTC start time `begun`, or one second after the newest log when that is not earlier, so names
    sort in run order even for two runs in one second or after the clock moves back. Once the log is made, the
    oldest logs go, so `KEEP_LOGS` stay.

    No link is followed. A link or a file at the logs folder is removed, and the folder is opened with no-follow.
    The log is created at a new name, so no old file is opened. Pruning removes a link, never its target.
    """
    logs = logs_folder(root)
    log = path = None
    with suppress(OSError, OverflowError):  # OverflowError: a newest log named in the year 9999
        with suppress(FileNotFoundError):
            if not stat.S_ISDIR(logs.lstat().st_mode):
                logs.unlink()
        logs.mkdir(exist_ok=True)
        folder_fd = _open_logs(root)
        try:
            old = _run_logs(os.listdir(folder_fd))
            when = max(begun, _log_time(old[-1]) + timedelta(seconds=1)) if old else begun
            name = when.strftime(LOG_NAME_FORMAT)
            # O_CREAT | O_EXCL, in the folder opened above: a link that appears at the name fails the create.
            log = open(
                name, "x", encoding="utf-8", errors="backslashreplace", buffering=1,
                opener=lambda name, flags: os.open(name, flags, 0o666, dir_fd=folder_fd),
            )
            path = logs / name
            for stale in old[: -(KEEP_LOGS - 1)]:  # all but the newest 9, so 10 stay with this one
                with suppress(OSError):  # a folder with a log's name stays
                    os.unlink(stale, dir_fd=folder_fd)
        finally:
            os.close(folder_fd)
    try:
        yield log, path
    finally:
        if log is not None:
            with suppress(OSError):
                log.close()


def latest_log(root: Path) -> Path | None:
    """The newest run log that is a file, or None. It only looks: it makes no folder and follows no link."""
    with suppress(OSError):
        folder_fd = _open_logs(root)
        try:
            for name in reversed(_run_logs(os.listdir(folder_fd))):
                with suppress(OSError):  # gone since the listing: try the next one
                    if stat.S_ISREG(os.stat(name, dir_fd=folder_fd, follow_symlinks=False).st_mode):
                        return logs_folder(root) / name
        finally:
            os.close(folder_fd)
    return None


def names_log(log: IO[str] | None, path: Path | None) -> bool:
    """True while `path` still holds this open log, so a message may name it. After a move or a replace during
    the run, the path no longer shows this run's lines."""
    if log is None or path is None:
        return False
    with suppress(OSError):
        return os.path.samestat(os.fstat(log.fileno()), os.lstat(path))
    return False


def write_log(log: IO[str] | None, text: str) -> bool:
    """Write to the run log, and say whether it worked. Best effort: a log never changes how a run ends."""
    if log is None:
        return False
    with suppress(OSError):
        log.write(text)
        return True
    return False


def db_path(root: Path) -> Path:
    return root / FOLDER / DB_NAME


def _linked(path: Path) -> bool:
    """True for a symlink, or a file with a second hard link: a write there reaches another file."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or (stat.S_ISREG(info.st_mode) and info.st_nlink > 1)


def check_folder(root: Path) -> None:
    """Refuse a `.codegrasp` that is a link, holds a link, or is not a folder.

    A repo can commit such links. Following them would read and write outside the repo.
    """
    path = folder(root)
    # Not the logs folder: `new_log` removes a link or a file there, and never follows it.
    names = (".gitignore", LOCK_NAME, DB_NAME, f"{DB_NAME}-wal", f"{DB_NAME}-shm")
    if path.is_symlink() or (path.exists() and not path.is_dir()) or any(_linked(path / n) for n in names):
        raise CodegraspError(
            f"{path} is a link, holds a link, or is not a folder, and CodeGrasp works only inside the repo; "
            "delete it and run again"
        )


def ensure_folder(root: Path) -> Path:
    """Create `.codegrasp/` with a `.gitignore` of `*`, so git ignores the whole folder."""
    check_folder(root)
    path = folder(root)
    try:
        path.mkdir(exist_ok=True)
        ignore = path / ".gitignore"
        # CodeGrasp's own file: restore it when it is missing or changed. A `*` line with a
        # `!index.sqlite` line after it would let git see the index.
        if not ignore.exists() or ignore.read_bytes() != b"*\n":
            ignore.write_text("*\n")
    except OSError as error:
        raise CodegraspError(
            f"cannot create the index folder {path} ({error.strerror or error}); "
            "make the repo folder writable, then run the command again"
        ) from None
    return path


@contextmanager
def run_lock(root: Path) -> Iterator[None]:
    """Hold the exclusive run lock for one index run. Exit 2 when another run holds it.

    The operating system drops the lock when the process dies, so a crash leaves
    no stale lock behind.
    """
    with open(folder(root) / LOCK_NAME, "a") as handle:
        if not _locked(handle, fcntl.LOCK_EX):
            time.sleep(0.1)  # a status probe holds a shared lock for a moment
            if not _locked(handle, fcntl.LOCK_EX):
                raise CodegraspError(BUSY)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def lock_held(root: Path) -> bool:
    """True while an index run holds the lock. Never creates the lock file."""
    try:
        handle = open(folder(root) / LOCK_NAME, "rb")
    except FileNotFoundError:
        return False
    with handle:
        if not _locked(handle, fcntl.LOCK_SH):
            return True
        fcntl.flock(handle, fcntl.LOCK_UN)
        return False


def _locked(handle: IO, mode: int) -> bool:
    """Take a lock without waiting. False when another process holds a conflicting one."""
    try:
        fcntl.flock(handle, mode | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def _unreadable(path: Path, error: Exception) -> NeedsRebuild:
    return NeedsRebuild(f"{path} is not a readable index ({error}); {REBUILD}")


def _wrong_version(path: Path, version: int) -> NeedsRebuild:
    if version > SCHEMA_VERSION:
        return NeedsRebuild(
            f"the index at {path} has schema version {version}, from a newer CodeGrasp than this one "
            f"(version {SCHEMA_VERSION}); update CodeGrasp, or {REBUILD} to replace that index"
        )
    return NeedsRebuild(
        f"the index at {path} has schema version {version}, and this CodeGrasp reads "
        f"version {SCHEMA_VERSION}; {REBUILD}"
    )


def rebuild_advice(conn: sqlite3.Connection, pending: int = 0) -> str:
    """The rebuild command, with the size of the job when the index can say it.

    `pending` counts the chunks of files that a run found but did not store yet.
    """
    try:
        count = chunk_count(conn) + pending
    except sqlite3.Error:
        return REBUILD
    return f"{REBUILD} (re-embeds about {count} chunks; costs cents)"


def damaged(error: sqlite3.Error) -> bool:
    """True when SQLite finds the file corrupt, or not a database: only a rebuild helps."""
    return getattr(error, "sqlite_errorname", "").startswith(("SQLITE_CORRUPT", "SQLITE_NOTADB"))


FOREIGN = "it holds tables but no CodeGrasp schema version"
NO_TABLES = "it lacks CodeGrasp's tables"
TABLES = ("meta", "files", "chunks", "chunks_fts")
# One statement, so one snapshot: a first run that commits its schema meanwhile cannot
# show a version from before the commit next to the tables from after it.
_PROBE = (
    "SELECT user_version, (SELECT count(*) FROM sqlite_master), "
    f"(SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name IN {TABLES}) "
    "FROM pragma_user_version"
)


def _schema_version(path: Path, conn: sqlite3.Connection) -> int:
    """The index's schema version, or 0 for an empty file. NeedsRebuild for a file this CodeGrasp cannot use."""
    version, objects, tables = conn.execute(_PROBE).fetchone()
    if version not in (0, *READABLE_VERSIONS):
        raise _wrong_version(path, version)
    if version == 0 and objects:  # a SQLite file that CodeGrasp did not create
        raise _unreadable(path, FOREIGN)
    if version in READABLE_VERSIONS and tables < len(TABLES):
        raise _unreadable(path, NO_TABLES)
    if version in READABLE_VERSIONS:
        model = get_meta(conn, "model")
        if model != MODEL:  # one embedding model per index (AGENTS.md hard rule 6)
            raise NeedsRebuild(
                f"the index at {path} was built with the embedding model {model or 'none'}, "
                f"and this CodeGrasp embeds with {MODEL}; {rebuild_advice(conn)}"
            )
    return version


def index_error(path: Path, error: sqlite3.Error) -> CodegraspError:
    """SQLite's error as a CodeGrasp error, exit 2.

    A damaged file needs a rebuild. A disk, permission, or lock problem does not,
    and a rebuild would delete a good index.
    """
    if damaged(error):
        return _unreadable(path, error)
    return CodegraspError(f"cannot use the index at {path}: {error}")


def connect(root: Path) -> sqlite3.Connection:
    """Open the index for writing. A new file gets the current schema version."""
    check_sqlite()
    path = db_path(root)
    try:
        conn = sqlite3.connect(path, isolation_level=None)
    except sqlite3.DatabaseError as error:
        raise index_error(path, error) from None
    try:
        version = _schema_version(path, conn)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        # SQLite zeroes deleted rows in the pages it writes. A removed file's text then leaves the
        # index files once SQLite checkpoints and resets the WAL, instead of staying in free pages.
        conn.execute("PRAGMA secure_delete=ON")
        if version == 0:
            _create(conn)
        elif version == 2:
            _migrate_vectors(conn)
    except sqlite3.DatabaseError as error:
        conn.close()
        raise index_error(path, error) from None
    except CodegraspError:
        conn.close()
        raise
    return conn


def _migrate_vectors(conn: sqlite3.Connection) -> None:
    """Allow missing vectors, preserving old ids, FTS rows, and the id high-water mark."""
    with _transaction(conn):
        sequence = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'chunks'").fetchone()
        conn.execute("""CREATE TABLE chunks_v3 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT NOT NULL REFERENCES files(path) ON DELETE CASCADE,
            start_line INTEGER NOT NULL, end_line INTEGER NOT NULL,
            kind TEXT NOT NULL, symbol TEXT, heading TEXT, text TEXT NOT NULL, vector BLOB
        )""")
        conn.execute("INSERT INTO chunks_v3 SELECT * FROM chunks")
        conn.execute("DROP TABLE chunks")
        conn.execute("ALTER TABLE chunks_v3 RENAME TO chunks")
        conn.execute("CREATE INDEX chunks_by_path ON chunks(path)")
        if sequence:
            conn.execute("UPDATE sqlite_sequence SET seq = max(seq, ?) WHERE name = 'chunks'", sequence)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def check_sqlite() -> None:
    """Refuse a SQLite that cannot hold the index, before a run sends, deletes, or writes anything."""
    if sqlite3.sqlite_version_info < (3, 42):  # FTS5's secure-delete option
        raise CodegraspError(
            f"this Python's SQLite ({sqlite3.sqlite_version}) is older than 3.42, and its keyword index "
            "would keep the words of removed files; use a Python whose SQLite is 3.42 or newer"
        )
    with closing(sqlite3.connect(":memory:")) as probe:  # the real schema, so the probe cannot drift from it
        _create(probe)


def _create(conn: sqlite3.Connection) -> None:
    try:
        conn.executescript(_SCHEMA)
    except sqlite3.OperationalError as error:
        if "no such module: fts5" in str(error):
            raise CodegraspError(NO_FTS5) from None
        raise


def open_readonly(root: Path) -> sqlite3.Connection | None:
    """Open the index for reading, or None when there is none.

    It never changes the index. SQLite may still create its `-wal` and `-shm`
    files next to a WAL index.
    """
    path = db_path(root)
    if not path.exists():
        return None
    try:
        conn = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    except sqlite3.DatabaseError as error:
        raise index_error(path, error) from None
    try:
        version = _schema_version(path, conn)
    except sqlite3.DatabaseError as error:
        conn.close()
        raise index_error(path, error) from None
    except CodegraspError:
        conn.close()
        raise
    if version == 0:  # a first run stopped before it wrote the schema: no index yet
        conn.close()
        return None
    return conn


def begin_read(conn: sqlite3.Connection) -> None:
    """Start a read transaction: every later read comes from one snapshot, even while a run writes."""
    conn.execute("BEGIN")


def delete_index(root: Path) -> None:
    """Delete the index file and SQLite's side files. Call it under the run lock."""
    for suffix in ("", "-wal", "-shm"):
        (folder(root) / f"{DB_NAME}{suffix}").unlink(missing_ok=True)


def get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def stored_files(conn: sqlite3.Connection) -> dict[str, tuple[str | None, str | None]]:
    """Every stored file: its path, then (sha256, skip_reason)."""
    return {path: (sha, reason) for path, sha, reason in conn.execute("SELECT path, sha256, skip_reason FROM files")}


def chunk_count(conn: sqlite3.Connection, path_prefix: str | None = None) -> int:
    clause, params = _path_clause(path_prefix)
    return conn.execute(f"SELECT COUNT(*) FROM chunks WHERE 1 = 1{clause}", params).fetchone()[0]


def vector_count(conn: sqlite3.Connection, path_prefix: str | None = None) -> int:
    clause, params = _path_clause(path_prefix)
    return conn.execute(f"SELECT COUNT(*) FROM chunks WHERE vector IS NOT NULL{clause}", params).fetchone()[0]


def files_without_vectors(conn: sqlite3.Connection) -> set[str]:
    """Files that need embedding even when their content hash has not changed."""
    return {path for path, in conn.execute("SELECT DISTINCT path FROM chunks WHERE vector IS NULL")}


def file_counts(conn: sqlite3.Connection) -> tuple[int, dict[str, int]]:
    """The number of indexed files, and the skipped files by reason."""
    indexed = conn.execute("SELECT COUNT(*) FROM files WHERE skip_reason IS NULL").fetchone()[0]
    skipped = conn.execute(
        "SELECT skip_reason, COUNT(*) FROM files WHERE skip_reason IS NOT NULL GROUP BY skip_reason ORDER BY skip_reason"
    ).fetchall()
    return indexed, dict(skipped)


def pack(vector: Sequence[float]) -> bytes:
    """A vector as the index stores it: little-endian float32."""
    return struct.pack(f"<{len(vector)}f", *vector)


def unpack(blob: bytes) -> tuple[float, ...]:
    return struct.unpack(f"<{len(blob) // 4}f", blob)


@contextmanager
def _transaction(conn: sqlite3.Connection) -> Iterator[None]:
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        if conn.in_transaction:  # SQLite may have rolled back already, as on a full disk
            conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def replace_file(
    conn: sqlite3.Connection,
    path: str,
    sha256: str | None,
    skip_reason: str | None,
    rows: Iterable[tuple[Chunk, Sequence[float] | None, str]],
) -> int:
    """Write one file's row, and its chunks with their vectors and keyword rows, in one transaction.

    Each row is (chunk, vector or None, keyword text). None means no embedding exists.
    Returns the chunk count. The upsert never
    uses INSERT OR REPLACE: that deletes the row first, and the cascade would then delete
    the chunks this call writes.
    """
    rows = list(rows)
    chunks = [(c.path, c.start_line, c.end_line, c.kind, c.symbol, c.heading, c.text,
               pack(v) if v is not None else None) for c, v, _ in rows]
    with _transaction(conn):
        conn.execute(
            "INSERT INTO files(path, sha256, skip_reason) VALUES (?, ?, ?) "
            "ON CONFLICT(path) DO UPDATE SET sha256 = excluded.sha256, skip_reason = excluded.skip_reason",
            (path, sha256, skip_reason),
        )
        lengths = {len(vector) for _, vector, _ in rows if vector is not None}
        if lengths:  # check the length before the old chunks go; absent vectors have no dimension
            _check_dimensions(conn, lengths)
        _delete_chunks(conn, path)
        conn.executemany(
            "INSERT INTO chunks(path, start_line, end_line, kind, symbol, heading, text, vector) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            chunks,
        )
        ids = [row[0] for row in conn.execute("SELECT id FROM chunks WHERE path = ? ORDER BY id", (path,))]
        conn.executemany(
            "INSERT INTO chunks_fts(rowid, keyword_text) VALUES (?, ?)",
            zip(ids, (keywords for _, _, keywords in rows), strict=True),
        )
    return len(rows)


def _delete_chunks(conn: sqlite3.Connection, path: str) -> None:
    """A file's keyword rows, then its chunks. The keyword table has no cascade."""
    conn.execute("DELETE FROM chunks_fts WHERE rowid IN (SELECT id FROM chunks WHERE path = ?)", (path,))
    conn.execute("DELETE FROM chunks WHERE path = ?", (path,))


def _check_dimensions(conn: sqlite3.Connection, lengths: set[int]) -> None:
    """The first vector sets the index's vector length; every later one must match it."""
    stored = get_meta(conn, "dimensions")
    if stored is None and len(lengths) == 1:
        set_meta(conn, "dimensions", str(next(iter(lengths))))
    elif {int(stored or 0)} != lengths:
        held = f"this index holds vectors of length {stored}" if stored else "one index cannot hold two lengths"
        raise NeedsRebuild(  # the index run adds the rebuild advice: only it knows what is still to store
            f"the embedding model returned vectors of length {', '.join(map(str, sorted(lengths)))}, and {held}"
        )


def _path_clause(path_prefix: str | None) -> tuple[str, tuple]:
    """A file or directory boundary, with literal SQL parameters (no LIKE wildcards)."""
    if path_prefix is None:
        return "", ()
    return " AND (chunks.path = ? OR substr(chunks.path, 1, ?) = ?)", (
        path_prefix, len(path_prefix) + 1, path_prefix + "/"
    )


def keyword_matches(conn: sqlite3.Connection, query: str, path_prefix: str | None = None) -> Iterator[tuple[int, str]]:
    """The chunk id and path of each keyword row that matches an FTS5 query, best bm25 first."""
    clause, params = _path_clause(path_prefix)
    yield from conn.execute(
        "SELECT chunks_fts.rowid, chunks.path FROM chunks_fts JOIN chunks ON chunks.id = chunks_fts.rowid "
        f"WHERE chunks_fts MATCH ?{clause} ORDER BY bm25(chunks_fts)",
        (query, *params),
    )


def vectors(conn: sqlite3.Connection, path_prefix: str | None = None) -> Iterator[tuple[int, str, tuple[float, ...]]]:
    """Every chunk id with its path and its vector, one row at a time."""
    clause, params = _path_clause(path_prefix)
    for chunk_id, path, blob in conn.execute(f"SELECT id, path, vector FROM chunks WHERE vector IS NOT NULL{clause}", params):
        yield chunk_id, path, unpack(blob)


def source_hashes(conn: sqlite3.Connection, paths: Iterable[str]) -> dict[str, str | None]:
    paths = list(set(paths))
    if not paths:
        return {}
    marks = ", ".join("?" * len(paths))
    return dict(conn.execute(f"SELECT path, sha256 FROM files WHERE path IN ({marks})", paths))


def chunks_by_id(conn: sqlite3.Connection, ids: Iterable[int]) -> dict[int, Chunk]:
    ids = list(ids)
    if not ids:
        return {}
    marks = ", ".join("?" * len(ids))
    rows = conn.execute(
        f"SELECT id, path, start_line, end_line, kind, symbol, heading, text FROM chunks WHERE id IN ({marks})", ids
    )
    return {chunk_id: Chunk(*fields) for chunk_id, *fields in rows}


def remove_file(conn: sqlite3.Connection, path: str) -> None:
    """Delete one file's row, its keyword rows, and (by the cascade) its chunks."""
    with _transaction(conn):
        _delete_chunks(conn, path)
        conn.execute("DELETE FROM files WHERE path = ?", (path,))
