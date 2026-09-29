"""The SQLite index under `.codegrasp/`: open it, lock it, and write one file at a time.

This module does SQLite work only. `index.py` walks, reads, chunks, and calls it.
The index is a cache: a schema change needs `codegrasp index --rebuild`, and
there are no migrations.
"""

import fcntl
import sqlite3
import stat
import time
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO

from codegrasp import CodegraspError
from codegrasp.chunk import Chunk

SCHEMA_VERSION = 1
FOLDER = ".codegrasp"
DB_NAME = "index.sqlite"
LOCK_NAME = "index.lock"
REBUILD = "run `codegrasp index --rebuild`"
BUSY = (
    "an index run is still going in this repo (it may be an earlier call that timed out); "
    "call status to see when it ends"
)

class NeedsRebuild(CodegraspError):
    """The index file is from another schema version, or it is not a readable index."""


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
    text TEXT NOT NULL
);
CREATE INDEX chunks_by_path ON chunks(path);
PRAGMA user_version = {SCHEMA_VERSION};
COMMIT;
"""


def folder(root: Path) -> Path:
    return root / FOLDER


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


def damaged(error: sqlite3.Error) -> bool:
    """True when SQLite finds the file corrupt, or not a database: only a rebuild helps."""
    return getattr(error, "sqlite_errorname", "").startswith(("SQLITE_CORRUPT", "SQLITE_NOTADB"))


FOREIGN = "it holds tables but no CodeGrasp schema version"
NO_TABLES = "it lacks CodeGrasp's tables"
# One statement, so one snapshot: a first run that commits its schema meanwhile cannot
# show a version from before the commit next to the tables from after it.
_PROBE = (
    "SELECT user_version, (SELECT count(*) FROM sqlite_master), "
    "(SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name IN ('meta', 'files', 'chunks')) "
    "FROM pragma_user_version"
)


def _schema_version(path: Path, conn: sqlite3.Connection) -> int:
    """The index's schema version, or 0 for an empty file. NeedsRebuild for a file this CodeGrasp cannot use."""
    version, objects, tables = conn.execute(_PROBE).fetchone()
    if version not in (0, SCHEMA_VERSION):
        raise _wrong_version(path, version)
    if version == 0 and objects:  # a SQLite file that CodeGrasp did not create
        raise _unreadable(path, FOREIGN)
    if version == SCHEMA_VERSION and tables < 3:  # meta, files, and chunks
        raise _unreadable(path, NO_TABLES)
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
    """Open the index for writing. A new file gets schema version 1."""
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
            conn.executescript(_SCHEMA)
    except sqlite3.DatabaseError as error:
        conn.close()
        raise index_error(path, error) from None
    except CodegraspError:
        conn.close()
        raise
    return conn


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


def chunk_count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]


def file_counts(conn: sqlite3.Connection) -> tuple[int, dict[str, int]]:
    """The number of indexed files, and the skipped files by reason."""
    indexed = conn.execute("SELECT COUNT(*) FROM files WHERE skip_reason IS NULL").fetchone()[0]
    skipped = conn.execute(
        "SELECT skip_reason, COUNT(*) FROM files WHERE skip_reason IS NOT NULL GROUP BY skip_reason ORDER BY skip_reason"
    ).fetchall()
    return indexed, dict(skipped)


def replace_file(
    conn: sqlite3.Connection,
    path: str,
    sha256: str | None,
    skip_reason: str | None,
    chunks: Iterable[Chunk],
) -> int:
    """Write one file's row and its chunks in one transaction. Returns the chunk count.

    The upsert never uses INSERT OR REPLACE: that deletes the row first, and the
    cascade would then delete the chunks this call writes.
    """
    rows = [(c.path, c.start_line, c.end_line, c.kind, c.symbol, c.heading, c.text) for c in chunks]
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute(
            "INSERT INTO files(path, sha256, skip_reason) VALUES (?, ?, ?) "
            "ON CONFLICT(path) DO UPDATE SET sha256 = excluded.sha256, skip_reason = excluded.skip_reason",
            (path, sha256, skip_reason),
        )
        conn.execute("DELETE FROM chunks WHERE path = ?", (path,))
        conn.executemany(
            "INSERT INTO chunks(path, start_line, end_line, kind, symbol, heading, text) VALUES (?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
    except BaseException:
        if conn.in_transaction:  # SQLite may have rolled back already, as on a full disk
            conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")
    return len(rows)


def remove_file(conn: sqlite3.Connection, path: str) -> None:
    """Delete one file's row. The cascade removes its chunks."""
    conn.execute("DELETE FROM files WHERE path = ?", (path,))
