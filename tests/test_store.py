import fcntl
import sqlite3

import pytest

from codegrasp import CodegraspError, store
from codegrasp.chunk import Chunk


def chunks_for(path, count, marker="v1"):
    return [Chunk(path, n, n, "code", None, None, f"{marker} line {n}") for n in range(1, count + 1)]


class FullDisk(sqlite3.Connection):
    """A connection whose chunk insert fails as a full disk does: SQLite rolls back first."""

    def executemany(self, sql, rows):
        self.execute("ROLLBACK")
        raise sqlite3.OperationalError("database or disk is full")


def chunk_rows(conn, path):
    return conn.execute("SELECT id, text FROM chunks WHERE path = ? ORDER BY id", (path,)).fetchall()


@pytest.fixture
def conn(tmp_path):
    store.ensure_folder(tmp_path)
    connection = store.connect(tmp_path)
    yield connection
    connection.close()


def all_paths(root):
    return {p.relative_to(root).as_posix() for p in root.rglob("*")}


def test_the_first_open_creates_only_the_index_and_its_gitignore(tmp_path):
    store.ensure_folder(tmp_path)
    store.connect(tmp_path).close()
    assert (tmp_path / ".codegrasp/.gitignore").read_text() == "*\n"
    assert {p for p in all_paths(tmp_path) if not p.startswith(".codegrasp")} == set()
    assert (tmp_path / ".codegrasp/index.sqlite").is_file()
    with sqlite3.connect(tmp_path / ".codegrasp/index.sqlite") as check:
        assert check.execute("PRAGMA user_version").fetchone()[0] == store.SCHEMA_VERSION
        assert check.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_replacing_a_file_keeps_exactly_its_new_chunks(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, chunks_for("a.rb", 2))
    other_ids = [row[0] for row in chunk_rows(conn, "a.rb")]
    store.replace_file(conn, "b.rb", "sha-b1", None, chunks_for("b.rb", 3))
    written = store.replace_file(conn, "b.rb", "sha-b2", None, chunks_for("b.rb", 2, "v2"))
    assert written == 2
    rows = chunk_rows(conn, "b.rb")
    assert [text for _, text in rows] == ["v2 line 1", "v2 line 2"]  # not zero, not five
    assert [row[0] for row in chunk_rows(conn, "a.rb")] == other_ids


def test_replacing_a_file_twice_keeps_one_row_with_the_second_hash(conn):
    store.replace_file(conn, "a.rb", "first", None, chunks_for("a.rb", 1))
    store.replace_file(conn, "a.rb", "second", None, chunks_for("a.rb", 1))
    assert store.stored_files(conn) == {"a.rb": ("second", None)}


def test_a_skipped_file_is_stored_with_its_reason_and_no_chunks(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, chunks_for("a.rb", 2))
    store.replace_file(conn, "a.rb", "sha-bin", "binary", [])
    assert store.stored_files(conn) == {"a.rb": ("sha-bin", "binary")}
    assert chunk_rows(conn, "a.rb") == []


def test_removing_a_file_removes_its_chunks(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, chunks_for("a.rb", 3))
    store.remove_file(conn, "a.rb")
    assert store.stored_files(conn) == {}
    assert chunk_rows(conn, "a.rb") == []


def test_an_error_midway_through_a_replace_rolls_the_file_back(conn):
    store.replace_file(conn, "a.rb", "old", None, chunks_for("a.rb", 2))
    broken = [Chunk("a.rb", 1, 1, "code", None, None, "fine"), Chunk("a.rb", 2, 2, "code", None, None, None)]
    with pytest.raises(sqlite3.IntegrityError):
        store.replace_file(conn, "a.rb", "new", None, broken)
    assert store.stored_files(conn) == {"a.rb": ("old", None)}
    assert [text for _, text in chunk_rows(conn, "a.rb")] == ["v1 line 1", "v1 line 2"]


def test_meta_values_are_set_and_replaced(conn):
    store.set_meta(conn, "run_state", "running")
    store.set_meta(conn, "run_state", "complete")
    assert store.get_meta(conn, "run_state") == "complete"
    assert store.get_meta(conn, "missing") is None


def test_another_schema_version_needs_a_rebuild(tmp_path):
    store.ensure_folder(tmp_path)
    with sqlite3.connect(tmp_path / ".codegrasp/index.sqlite") as other:
        other.execute("PRAGMA user_version = 99")
    with pytest.raises(CodegraspError) as raised:
        store.connect(tmp_path)
    assert raised.value.exit_code == 2
    assert "codegrasp index --rebuild" in raised.value.message
    with sqlite3.connect(tmp_path / ".codegrasp/index.sqlite") as other:
        assert other.execute("PRAGMA journal_mode").fetchone()[0] == "delete"  # refused, so unchanged
    store.delete_index(tmp_path)
    fresh = store.connect(tmp_path)
    assert fresh.execute("PRAGMA user_version").fetchone()[0] == store.SCHEMA_VERSION
    fresh.close()


def test_a_file_that_is_not_an_index_needs_a_rebuild(tmp_path):
    store.ensure_folder(tmp_path)
    (tmp_path / ".codegrasp/index.sqlite").write_bytes(b"this is not sqlite at all, just garbage bytes")
    for opener in (store.connect, store.open_readonly):
        with pytest.raises(CodegraspError) as raised:
            opener(tmp_path)
        assert "not a readable index" in raised.value.message
        assert "codegrasp index --rebuild" in raised.value.message


def test_a_second_run_lock_is_refused_while_the_first_is_held(tmp_path):
    store.ensure_folder(tmp_path)
    with store.run_lock(tmp_path):
        assert store.lock_held(tmp_path)
        with pytest.raises(CodegraspError) as raised, store.run_lock(tmp_path):
            pass
        assert raised.value.exit_code == 2
        assert raised.value.message.startswith("an index run is still going in this repo")
    assert not store.lock_held(tmp_path)
    with store.run_lock(tmp_path):
        pass


def test_the_lock_probe_never_creates_the_lock_file(tmp_path):
    store.ensure_folder(tmp_path)
    assert not store.lock_held(tmp_path)
    assert not (tmp_path / ".codegrasp/index.lock").exists()


def test_a_read_only_open_with_no_index_creates_nothing(tmp_path):
    assert store.open_readonly(tmp_path) is None
    assert not (tmp_path / ".codegrasp").exists()


def test_a_read_only_open_cannot_write(conn, tmp_path):
    store.replace_file(conn, "a.rb", "sha-a", None, chunks_for("a.rb", 1))
    reader = store.open_readonly(tmp_path)
    with pytest.raises(sqlite3.OperationalError):
        reader.execute("DELETE FROM files")
    assert reader.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 1
    reader.close()


def test_a_status_probe_does_not_make_a_run_busy(tmp_path, monkeypatch):
    store.ensure_folder(tmp_path)
    probe = open(tmp_path / ".codegrasp" / store.LOCK_NAME, "a")
    fcntl.flock(probe, fcntl.LOCK_SH)  # what the status probe holds for a moment
    monkeypatch.setattr(store.time, "sleep", lambda seconds: probe.close())  # the probe ends
    with store.run_lock(tmp_path):
        pass


def test_a_write_that_sqlite_rolled_back_keeps_its_own_error(tmp_path):
    store.ensure_folder(tmp_path)
    store.connect(tmp_path).close()
    conn = sqlite3.connect(tmp_path / ".codegrasp/index.sqlite", isolation_level=None, factory=FullDisk)
    with pytest.raises(sqlite3.OperationalError, match="database or disk is full"):
        store.replace_file(conn, "a.rb", "sha", None, chunks_for("a.rb", 1))
    assert not conn.in_transaction
    conn.close()


def test_a_newer_index_says_to_update_codegrasp(tmp_path):
    store.ensure_folder(tmp_path)
    with sqlite3.connect(tmp_path / ".codegrasp/index.sqlite") as other:
        other.execute(f"PRAGMA user_version = {store.SCHEMA_VERSION + 1}")
    with pytest.raises(store.NeedsRebuild, match="from a newer CodeGrasp than this one"):
        store.connect(tmp_path)


def test_chunk_ids_are_never_reused(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, chunks_for("a.rb", 3))
    first = max(row[0] for row in chunk_rows(conn, "a.rb"))
    store.remove_file(conn, "a.rb")
    store.replace_file(conn, "b.rb", "sha-b", None, chunks_for("b.rb", 1))
    assert chunk_rows(conn, "b.rb")[0][0] > first


def test_an_empty_index_file_opens_as_no_index(tmp_path):
    store.ensure_folder(tmp_path)
    (tmp_path / ".codegrasp/index.sqlite").write_bytes(b"")
    assert store.open_readonly(tmp_path) is None


def test_a_plain_file_named_like_the_index_folder_is_refused(tmp_path):
    (tmp_path / ".codegrasp").write_text("not a folder")
    with pytest.raises(CodegraspError, match="is a link, holds a link, or is not a folder"):
        store.ensure_folder(tmp_path)


def test_a_hard_linked_index_file_is_refused(tmp_path):
    outside = tmp_path / "outside.sqlite"
    outside.write_bytes(b"someone else's file")
    (tmp_path / ".codegrasp").mkdir()
    (tmp_path / ".codegrasp/index.sqlite-wal").hardlink_to(outside)  # SQLite would overwrite it
    with pytest.raises(CodegraspError, match="is a link, holds a link, or is not a folder"):
        store.ensure_folder(tmp_path)
    assert outside.read_bytes() == b"someone else's file"


@pytest.mark.parametrize("content", [b"*\n!index.sqlite\n", b"# *\n", b"\xff\n", b"*"])
def test_a_changed_index_folder_gitignore_is_restored(tmp_path, content):
    (tmp_path / ".codegrasp").mkdir()
    (tmp_path / ".codegrasp/.gitignore").write_bytes(content)
    store.ensure_folder(tmp_path)
    assert (tmp_path / ".codegrasp/.gitignore").read_bytes() == b"*\n"


def test_a_schema_version_1_file_without_the_tables_needs_a_rebuild(tmp_path):
    (tmp_path / ".codegrasp").mkdir()
    with sqlite3.connect(tmp_path / ".codegrasp/index.sqlite") as other:
        other.execute("PRAGMA user_version = 1")
    for opener in (store.connect, store.open_readonly):
        with pytest.raises(store.NeedsRebuild, match="lacks CodeGrasp's tables"):
            opener(tmp_path)
