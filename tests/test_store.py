import fcntl
import sqlite3
import struct

import pytest

from codegrasp import CodegraspError, store
from codegrasp.chunk import Chunk


def rows_for(path, count, marker="v1", size=4):
    """Rows to store: (chunk, vector, keyword text)."""
    return [
        (Chunk(path, n, n, "code", None, None, f"{marker} line {n}"), [1.0] + [0.0] * (size - 1), f"{marker} word{n}")
        for n in range(1, count + 1)
    ]


def keyword_count(conn):
    return conn.execute("SELECT count(*) FROM chunks_fts").fetchone()[0]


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
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 2))
    other_ids = [row[0] for row in chunk_rows(conn, "a.rb")]
    store.replace_file(conn, "b.rb", "sha-b1", None, rows_for("b.rb", 3))
    written = store.replace_file(conn, "b.rb", "sha-b2", None, rows_for("b.rb", 2, "v2"))
    assert written == 2
    rows = chunk_rows(conn, "b.rb")
    assert [text for _, text in rows] == ["v2 line 1", "v2 line 2"]  # not zero, not five
    assert [row[0] for row in chunk_rows(conn, "a.rb")] == other_ids


def test_replacing_a_file_twice_keeps_one_row_with_the_second_hash(conn):
    store.replace_file(conn, "a.rb", "first", None, rows_for("a.rb", 1))
    store.replace_file(conn, "a.rb", "second", None, rows_for("a.rb", 1))
    assert store.stored_files(conn) == {"a.rb": ("second", None)}


def test_a_skipped_file_is_stored_with_its_reason_and_no_chunks(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 2))
    store.replace_file(conn, "a.rb", "sha-bin", "binary", [])
    assert store.stored_files(conn) == {"a.rb": ("sha-bin", "binary")}
    assert chunk_rows(conn, "a.rb") == []


def test_removing_a_file_removes_its_chunks(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 3))
    store.remove_file(conn, "a.rb")
    assert store.stored_files(conn) == {}
    assert chunk_rows(conn, "a.rb") == []


def test_an_error_midway_through_a_replace_rolls_the_file_back(conn):
    store.replace_file(conn, "a.rb", "old", None, rows_for("a.rb", 2))
    broken = [(Chunk("a.rb", 1, 1, "code", None, None, "fine"), [1.0, 0, 0, 0], "fine"),
              (Chunk("a.rb", 2, 2, "code", None, None, None), [1.0, 0, 0, 0], "")]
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
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 1))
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
        store.replace_file(conn, "a.rb", "sha", None, rows_for("a.rb", 1))
    assert not conn.in_transaction
    conn.close()


def test_a_newer_index_says_to_update_codegrasp(tmp_path):
    store.ensure_folder(tmp_path)
    with sqlite3.connect(tmp_path / ".codegrasp/index.sqlite") as other:
        other.execute(f"PRAGMA user_version = {store.SCHEMA_VERSION + 1}")
    with pytest.raises(store.NeedsRebuild, match="from a newer CodeGrasp than this one"):
        store.connect(tmp_path)


def test_chunk_ids_are_never_reused(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 3))
    first = max(row[0] for row in chunk_rows(conn, "a.rb"))
    store.remove_file(conn, "a.rb")
    store.replace_file(conn, "b.rb", "sha-b", None, rows_for("b.rb", 1))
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


def test_a_current_version_file_without_the_tables_needs_a_rebuild(tmp_path):
    (tmp_path / ".codegrasp").mkdir()
    with sqlite3.connect(tmp_path / ".codegrasp/index.sqlite") as other:
        other.execute(f"PRAGMA user_version = {store.SCHEMA_VERSION}")
    for opener in (store.connect, store.open_readonly):
        with pytest.raises(store.NeedsRebuild, match="lacks CodeGrasp's tables"):
            opener(tmp_path)



def test_a_fresh_index_records_the_model_and_learns_the_vector_length_from_the_first_vector(conn):
    assert conn.execute("PRAGMA user_version").fetchone()[0] == store.SCHEMA_VERSION
    assert store.get_meta(conn, "model") == "voyageai/voyage-code-4"
    assert store.get_meta(conn, "dimensions") is None
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 1, size=64))
    assert store.get_meta(conn, "dimensions") == "64"


def test_chunks_and_keyword_rows_stay_one_to_one(conn):
    store.replace_file(conn, "b.rb", "sha-1", None, rows_for("b.rb", 3))
    assert conn.execute("SELECT count(*) FROM chunks WHERE vector IS NOT NULL").fetchone()[0] == 3
    assert keyword_count(conn) == 3
    store.replace_file(conn, "b.rb", "sha-2", None, rows_for("b.rb", 2, "v2"))
    assert len(chunk_rows(conn, "b.rb")) == 2 and keyword_count(conn) == 2  # not zero, not five
    ids = {row[0] for row in chunk_rows(conn, "b.rb")}
    assert {row[0] for row in conn.execute("SELECT rowid FROM chunks_fts")} == ids  # no orphan keyword rows
    store.remove_file(conn, "b.rb")
    assert chunk_rows(conn, "b.rb") == [] and keyword_count(conn) == 0


def test_a_stored_vector_reads_back_as_little_endian_float32(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 1))
    [blob] = conn.execute("SELECT vector FROM chunks").fetchone()
    assert blob == struct.pack("<4f", 1.0, 0.0, 0.0, 0.0)
    assert store.unpack(blob) == (1.0, 0.0, 0.0, 0.0)


def test_a_chunk_without_a_vector_is_stored_as_null_and_is_searchable_by_keyword(conn):
    c, _, words = rows_for("a.rb", 1)[0]
    store.replace_file(conn, "a.rb", "sha-a", None, [(c, None, words)])
    assert conn.execute("SELECT vector FROM chunks").fetchone() == (None,)
    assert list(store.vectors(conn)) == []
    assert store.get_meta(conn, "dimensions") is None
    assert list(store.keyword_matches(conn, '"word1"'))
    assert store.files_without_vectors(conn) == {"a.rb"}


def test_a_vector_of_another_length_is_refused_and_the_file_is_not_written(conn):
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 2))
    with pytest.raises(store.NeedsRebuild, match=r"vectors of length 8, and this index holds vectors of length 4"):
        store.replace_file(conn, "b.rb", "sha-b", None, rows_for("b.rb", 1, size=8))
    assert "b.rb" not in store.stored_files(conn) and chunk_rows(conn, "b.rb") == []


def test_another_embedding_model_needs_a_rebuild_that_names_the_job_size(tmp_path):
    store.ensure_folder(tmp_path)
    conn = store.connect(tmp_path)
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 3))
    store.set_meta(conn, "model", "openai/text-embedding-3-small")
    conn.close()
    for opener in (store.connect, store.open_readonly):
        with pytest.raises(store.NeedsRebuild) as raised:
            opener(tmp_path)
        assert "built with the embedding model openai/text-embedding-3-small" in raised.value.message
        assert "run `codegrasp index --rebuild` (re-embeds about 3 chunks; costs cents)" in raised.value.message


def test_a_version_1_index_from_ep_03_needs_a_rebuild(tmp_path):
    store.ensure_folder(tmp_path)
    with sqlite3.connect(tmp_path / ".codegrasp/index.sqlite") as other:
        other.executescript("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL); PRAGMA user_version = 1;")
    with pytest.raises(store.NeedsRebuild, match=f"schema version 1, and this CodeGrasp reads version {store.SCHEMA_VERSION}; run `codegrasp index --rebuild`"):
        store.connect(tmp_path)


def test_a_sqlite_without_fts5_is_named(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "_SCHEMA", store._SCHEMA.replace("USING fts5", "USING fts5_missing"))
    store.ensure_folder(tmp_path)
    with pytest.raises(CodegraspError, match="has no FTS5, which keyword search needs"):
        store.connect(tmp_path)


def test_a_sqlite_older_than_3_42_is_named(tmp_path, monkeypatch):
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 41, 2))
    monkeypatch.setattr(sqlite3, "sqlite_version", "3.41.2")
    store.ensure_folder(tmp_path)
    with pytest.raises(CodegraspError, match=r"SQLite \(3.41.2\) is older than 3.42"):
        store.connect(tmp_path)


def test_a_first_file_with_vectors_of_two_lengths_says_so(conn):
    rows = rows_for("a.rb", 1, size=4) + rows_for("a.rb", 1, size=8)
    with pytest.raises(store.NeedsRebuild) as raised:
        store.replace_file(conn, "a.rb", "sha-a", None, rows)
    assert "vectors of length 4, 8" in raised.value.message and "None" not in raised.value.message


def test_version_2_reads_without_migration_and_upgrades_without_losing_paid_data(tmp_path):
    store.ensure_folder(tmp_path)
    legacy = sqlite3.connect(store.db_path(tmp_path), isolation_level=None)
    legacy.executescript(store._SCHEMA.replace("vector BLOB\n", "vector BLOB NOT NULL\n")
                         .replace(f"user_version = {store.SCHEMA_VERSION}", "user_version = 2"))
    store.replace_file(legacy, "a.rb", "sha-a", None, rows_for("a.rb", 2))
    store.replace_file(legacy, "deleted.rb", "sha-deleted", None, rows_for("deleted.rb", 10))
    high = legacy.execute("SELECT seq FROM sqlite_sequence WHERE name = 'chunks'").fetchone()[0]
    store.remove_file(legacy, "deleted.rb")
    before = legacy.execute("SELECT * FROM chunks ORDER BY id").fetchall()
    words = legacy.execute("SELECT rowid, keyword_text FROM chunks_fts ORDER BY rowid").fetchall()
    legacy.close()
    reader = store.open_readonly(tmp_path)
    assert reader.execute("PRAGMA user_version").fetchone()[0] == 2
    assert reader.execute("SELECT * FROM chunks ORDER BY id").fetchall() == before
    reader.close()
    writer = store.connect(tmp_path)
    assert writer.execute("PRAGMA user_version").fetchone()[0] == store.SCHEMA_VERSION
    assert writer.execute("SELECT * FROM chunks ORDER BY id").fetchall() == before
    assert writer.execute("SELECT rowid, keyword_text FROM chunks_fts ORDER BY rowid").fetchall() == words
    assert store.get_meta(writer, "dimensions") == "4"
    c, _, words = rows_for("new.md", 1)[0]
    store.replace_file(writer, "new.md", "sha-new", None, [(c, None, words)])
    assert writer.execute("SELECT id FROM chunks WHERE path = 'new.md'").fetchone()[0] > high
    assert writer.execute("PRAGMA foreign_key_check").fetchall() == []
    writer.close()


def test_failed_version_2_upgrade_rolls_back_the_whole_schema_and_data(tmp_path):
    store.ensure_folder(tmp_path)
    conn = sqlite3.connect(store.db_path(tmp_path), isolation_level=None)
    conn.executescript(store._SCHEMA.replace("vector BLOB\n", "vector BLOB NOT NULL\n")
                      .replace(f"user_version = {store.SCHEMA_VERSION}", "user_version = 2"))
    store.replace_file(conn, "a.rb", "sha-a", None, rows_for("a.rb", 2))
    before = conn.execute("SELECT * FROM chunks ORDER BY id").fetchall()
    # Fail after the old chunks table has gone; the transaction must restore it.
    conn.set_authorizer(lambda action, *args: sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_ALTER_TABLE else sqlite3.SQLITE_OK)
    with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
        store._migrate_vectors(conn)
    conn.set_authorizer(None)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 2
    assert conn.execute("SELECT * FROM chunks ORDER BY id").fetchall() == before
    assert conn.execute("SELECT count(*) FROM chunks_fts").fetchone()[0] == 2
    assert not conn.execute("SELECT name FROM sqlite_master WHERE name = 'chunks_v3'").fetchall()
    conn.close()
