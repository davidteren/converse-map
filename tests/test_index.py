import json
import os
import re
import shutil
import sqlite3
import subprocess

import pytest

from converse_map import chunk, cli, embed, index, store, walk
from conftest import FAKE_SECRET, SECRET_FILES, git


@pytest.fixture(autouse=True)
def openrouter(fake_openrouter):
    """`index` needs the key, so every test here runs with the fake OpenRouter."""
    return fake_openrouter


def log_note(repo) -> str:
    """How the message of a run that stopped after it did work ends: it names the run's log, the newest one."""
    return f"; the log of this run is at {store.latest_log(walk.repo_root(str(repo)))}"


def run_cli(capsys, *args):
    code = cli.main(list(args))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def index_json(capsys, repo, *extra):
    code, out, err = run_cli(capsys, "index", "--repo", str(repo), "--json", *extra)
    assert code == 0, err
    return json.loads(out)


def status_json(capsys, repo):
    code, out, err = run_cli(capsys, "status", "--repo", str(repo), "--json")
    assert code == 0, err
    return json.loads(out)


def db(repo):
    return sqlite3.connect(repo / ".conv-map/index.sqlite")


def index_lenses(report):
    """The lenses that read the index. The exact lens (F-17) needs none, and test_exact.py covers its entry."""
    return [lens for lens in report["lenses"] if lens["name"] in ("keyword", "vector")]


def chunk_ids(repo):
    with db(repo) as conn:
        return dict(conn.execute("SELECT id, path FROM chunks").fetchall())


def ids_by_path(repo, exclude):
    return sorted(i for i, path in chunk_ids(repo).items() if path != exclude)


def test_index_gives_one_chunk_per_method_and_per_markdown_section(capsys, sample_repo):
    report = index_json(capsys, sample_repo)
    assert report["stopped_early"] is None
    with db(sample_repo) as conn:
        methods = [row[0] for row in conn.execute(
            "SELECT symbol FROM chunks WHERE path = 'app/models/invoice.rb' AND kind = 'method' ORDER BY start_line"
        )]
        sections = [row[0] for row in conn.execute(
            "SELECT heading FROM chunks WHERE path = 'docs/guide.md' ORDER BY start_line"
        )]
    assert methods == [
        "Billing::Invoice#total",
        "Billing::Invoice.overdue",
        "Billing::Invoice#stamp_total",
        "Billing::Invoice#secret_helper",
        "Billing::Invoice.build_from",
    ]
    assert sections == ["Guide", "Guide > Setup", "Guide > Setup > Install", "Guide > Usage"]


def test_a_second_run_with_no_edits_rewrites_nothing(capsys, sample_repo):
    first = index_json(capsys, sample_repo)
    before = chunk_ids(sample_repo)
    second = index_json(capsys, sample_repo)
    assert second["files"]["changed"] == 0 and second["files"]["new"] == 0
    assert second["files"]["removed"] == 0
    assert second["files"]["unchanged"] == first["files"]["indexed"]
    assert second["chunks"]["written"] == 0
    assert chunk_ids(sample_repo) == before


def test_a_one_line_edit_rewrites_only_that_file(capsys, sample_repo):
    index_json(capsys, sample_repo)
    others = ids_by_path(sample_repo, exclude="app/models/invoice.rb")
    invoice = sample_repo / "app/models/invoice.rb"
    invoice.write_text(invoice.read_text().replace("lines.sum(&:amount)", "lines.sum(&:amount_cents)"))
    report = index_json(capsys, sample_repo)
    assert report["files"]["changed"] == 1
    assert report["files"]["new"] == 0
    assert ids_by_path(sample_repo, exclude="app/models/invoice.rb") == others


def test_a_deleted_file_loses_its_chunks(capsys, sample_repo):
    index_json(capsys, sample_repo)
    (sample_repo / "docs/guide.md").unlink()
    report = index_json(capsys, sample_repo)
    assert report["files"]["removed"] == 1
    assert "docs/guide.md" not in chunk_ids(sample_repo).values()


def test_a_new_untracked_file_is_indexed_on_the_next_run(capsys, sample_repo):
    index_json(capsys, sample_repo)
    (sample_repo / "docs/new.md").write_text("# New\n\nFresh notes.\n")
    report = index_json(capsys, sample_repo)
    assert report["files"]["new"] == 1
    assert "docs/new.md" in chunk_ids(sample_repo).values()


def test_secrets_appear_nowhere_in_the_index_or_the_report(capsys, sample_repo):
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    assert code == 0, err
    report = json.loads(out)
    assert report["denied"]["secret"] == len(SECRET_FILES)
    assert FAKE_SECRET not in out
    for name in SECRET_FILES:
        assert name not in out  # the report counts; it lists no path
    files = [path for path in (sample_repo / ".conv-map").rglob("*") if path.is_file()]
    assert any(path.parent.name == "logs" for path in files)  # the run log is read too
    for path in files:
        assert FAKE_SECRET.encode() not in path.read_bytes(), path.name


def test_a_file_that_becomes_binary_loses_its_chunks(capsys, sample_repo):
    index_json(capsys, sample_repo)
    (sample_repo / "lib/comments_only.rb").write_bytes(b"\x00\x01binary now")
    report = index_json(capsys, sample_repo)
    assert report["skipped"]["binary"] == 2
    assert "lib/comments_only.rb" not in chunk_ids(sample_repo).values()


def test_a_run_that_stops_early_exits_1_leaves_incomplete_and_resumes(capsys, sample_repo, monkeypatch):
    real_replace = store.replace_file
    committed = []

    def failing_replace(conn, path, sha256, skip_reason, rows):
        if skip_reason is None:
            committed.append(path)
            if len(committed) == 2:
                raise OSError(28, "No space left on device")
        return real_replace(conn, path, sha256, skip_reason, rows)

    monkeypatch.setattr(store, "replace_file", failing_replace)
    changed = sum(1 for e in walk.scan(sample_repo) if not (e.category or e.skip_reason or e.vanished))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    assert code == 1
    reason = f"stopped after 1 of {changed} changed files: OSError: [Errno 28] No space left on device"
    assert err.splitlines()[-1] == f"conv-map: {reason}; run `conv-map index` again to resume" + log_note(sample_repo)
    report = json.loads(out)
    assert report["stopped_early"] == reason
    assert report["files"]["new"] == 1

    assert status_json(capsys, sample_repo)["state"] == "incomplete"
    monkeypatch.setattr(store, "replace_file", real_replace)
    index_json(capsys, sample_repo)
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_status_reports_missing_and_creates_nothing(capsys, sample_repo):
    report = status_json(capsys, sample_repo)
    assert report["state"] == "missing"
    assert "conv-map index" in report["reason"]
    assert not (sample_repo / ".conv-map").exists()


def test_status_reports_indexing_while_a_run_holds_the_lock(capsys, sample_repo):
    store.ensure_folder(sample_repo)
    with store.run_lock(sample_repo):
        report = status_json(capsys, sample_repo)
    assert report["state"] == "indexing"
    assert "wait" in report["reason"]
    # No index file yet, so no lens can be asked: search would exit 2 now.
    assert index_lenses(report) == [{"name": name, "available": False, "reason": index.INDEXING} for name in ("keyword", "vector")]


def test_while_a_run_updates_a_readable_index_both_lenses_stay_available(capsys, sample_repo):
    index_json(capsys, sample_repo)
    with store.run_lock(sample_repo):
        report = status_json(capsys, sample_repo)
    assert report["state"] == "indexing" and all(lens["available"] for lens in index_lenses(report))


@pytest.mark.parametrize("damage", ["garbage", "version"])
def test_status_reports_needs_rebuild_and_index_refuses_until_rebuild(capsys, sample_repo, damage):
    index_json(capsys, sample_repo)
    path = sample_repo / ".conv-map/index.sqlite"
    if damage == "garbage":
        store.delete_index(sample_repo)
        path.write_bytes(b"not an index")
    else:
        with sqlite3.connect(path) as conn:
            conn.execute("PRAGMA user_version = 99")
    report = status_json(capsys, sample_repo)
    assert report["state"] == "needs_rebuild"
    assert "conv-map index --rebuild" in report["reason"]

    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2
    assert "conv-map index --rebuild" in err
    assert out == ""
    index_json(capsys, sample_repo, "--rebuild")
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_status_json_after_a_run_matches_the_tables(capsys, sample_repo):
    run_report = index_json(capsys, sample_repo)
    report = status_json(capsys, sample_repo)
    with db(sample_repo) as conn:
        files = conn.execute("SELECT COUNT(*) FROM files WHERE skip_reason IS NULL").fetchone()[0]
        chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    assert report["state"] == "ready" and report["reason"] is None
    assert report["files_indexed"] == files and report["chunks"] == chunks
    assert report["schema_version"] == store.SCHEMA_VERSION
    assert report["skipped"] == run_report["skipped"]
    assert report["last_indexed_at"]
    assert (report["model"], report["dimensions"]) == ("voyageai/voyage-code-4", 64)  # 64: the fake's length
    assert index_lenses(report) == [{"name": "keyword", "available": True}, {"name": "vector", "available": True}]


def test_status_text_leads_with_the_state_and_the_reason(capsys, sample_repo):
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert code == 0
    assert out.startswith(
        "state: missing\nreason: no index yet: run `conv-map index` in a terminal, or ask the person before "
        "an agent calls the index tool (it uploads the code to OpenRouter and costs money)\n"
    )
    assert "\nlens keyword: unavailable\nlens vector: unavailable\nlens exact: " in out  # the reason above, not three times


def test_status_text_gives_a_lens_its_own_reason(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.delenv("OPENROUTER_API_KEY")
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert out.splitlines()[-3:-1] == ["lens keyword: available", f"lens vector: unavailable, {embed.NO_KEY}"]


def test_index_text_prints_one_fact_per_line(capsys, sample_repo):
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 0 and err.startswith("embedding ")  # progress goes to stderr
    labels = [line.split(":", 1)[0] for line in out.splitlines()]
    assert labels == ["repo", "index", "files", "skipped", "denied", "chunks", "embedded", "tokens", "cost", "time"]
    assert "denied: 5 (dependency or build output: 1, secret: 4)\n" in out
    assert re.search(r"^files: seen: \d+, indexed: \d+, new: \d+, changed: \d+, unchanged: \d+, removed: \d+$", out, re.M)
    assert re.search(r"^chunks: total: \d+, written: \d+$", out, re.M)


def test_index_json_is_one_object_and_progress_goes_only_to_stderr(capsys, sample_repo):
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    assert code == 0 and err and all(line.startswith(("embedding ", "embedded ")) for line in err.splitlines())
    assert isinstance(json.loads(out), dict)


def test_the_index_folder_leaves_git_status_clean(capsys, sample_repo):
    index_json(capsys, sample_repo)
    porcelain = subprocess.run(
        ["git", "status", "--porcelain"], cwd=sample_repo, capture_output=True, text=True, check=True
    ).stdout
    assert ".conv-map" not in porcelain


def test_a_folder_that_is_not_a_git_repo_is_bad_use(capsys, tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    for command in ("index", "status"):
        for extra in ([], ["--json"]):
            code, out, err = run_cli(capsys, command, "--repo", str(plain), *extra)
            assert code == 2
            assert err.startswith("conv-map: not a git repository")
            assert out == ""  # also with --json: an exit 2 prints no report
    assert not (plain / ".conv-map").exists()


def test_a_second_run_is_refused_while_the_lock_is_held(capsys, sample_repo):
    store.ensure_folder(sample_repo)
    with store.run_lock(sample_repo):
        code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2
    assert err == f"conv-map: {store.BUSY}\n"


def test_deleting_the_index_folder_rebuilds_from_scratch(capsys, sample_repo):
    first = index_json(capsys, sample_repo)
    shutil.rmtree(sample_repo / ".conv-map")
    again = index_json(capsys, sample_repo)
    assert again["files"]["new"] == first["files"]["new"]
    assert again["chunks"]["total"] == first["chunks"]["total"]


def test_a_subfolder_resolves_to_the_repo_top_level(capsys, sample_repo):
    report = index_json(capsys, sample_repo / "app/models")
    assert report["repo"] == str(sample_repo.resolve())
    assert (sample_repo / ".conv-map/index.sqlite").is_file()


def test_a_name_that_is_not_utf8_is_counted_and_the_run_finishes(capsys, sample_repo, monkeypatch):
    real_list = walk.list_files
    monkeypatch.setattr(walk, "list_files", lambda root: real_list(root) + ["caf\udce9.rb", "caf\udce9.svg"])
    report = index_json(capsys, sample_repo)
    assert report["skipped"][walk.NAME_NOT_UTF8] == 2
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_a_failed_last_write_exits_1_and_leaves_incomplete(capsys, sample_repo, monkeypatch):
    real_set = store.set_meta

    def failing_set(conn, key, value):
        if key == "last_indexed_at":
            raise sqlite3.OperationalError("disk I/O error")
        real_set(conn, key, value)

    monkeypatch.setattr(store, "set_meta", failing_set)
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 1 and out == ""
    last = err.splitlines()[-1]
    assert last.startswith("conv-map: stopped after ") and "changed files: OperationalError: disk I/O error; " in last
    monkeypatch.setattr(store, "set_meta", real_set)
    assert status_json(capsys, sample_repo)["state"] == "incomplete"


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file modes")
def test_a_read_only_checkout_is_bad_setup_with_one_line(capsys, sample_repo):
    sample_repo.chmod(0o555)
    try:
        code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    finally:
        sample_repo.chmod(0o755)
    assert code == 2 and out == ""
    assert err.startswith("conv-map: cannot create the index folder ") and err.count("\n") == 1
    assert "make the repo folder writable" in err


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file modes")
def test_an_index_that_cannot_be_opened_is_bad_setup_not_a_rebuild(capsys, sample_repo):
    index_json(capsys, sample_repo)
    path = sample_repo / ".conv-map/index.sqlite"
    path.chmod(0)
    try:
        results = [run_cli(capsys, command, "--repo", str(sample_repo)) for command in ("status", "index")]
    finally:
        path.chmod(0o644)
    for code, out, err in results:
        assert code == 2 and out == ""
        assert err.startswith("conv-map: cannot use the index at ") and "--rebuild" not in err


@pytest.mark.parametrize(
    "plant", ["folder", "index.sqlite", ".gitignore", "index.lock", "index.sqlite-wal", "index.sqlite-shm"]
)
def test_a_linked_index_folder_is_refused_and_nothing_is_written_outside(capsys, sample_repo, tmp_path, plant):
    outside = tmp_path / "outside"
    outside.mkdir()
    if plant == "folder":
        (sample_repo / ".conv-map").symlink_to(outside)
    else:
        (sample_repo / ".conv-map").mkdir()
        (sample_repo / ".conv-map" / plant).symlink_to(outside / "target")
    for command in ("index", "status"):
        code, out, err = run_cli(capsys, command, "--repo", str(sample_repo))
        assert code == 2 and out == ""
        assert "is a link, holds a link, or is not a folder" in err
    assert list(outside.iterdir()) == []


def test_status_reports_indexing_when_a_run_starts_between_its_checks(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    with db(sample_repo) as conn:
        conn.execute("UPDATE meta SET value = 'running' WHERE key = 'run_state'")
    probes = iter([False, True])  # no run at the first probe, a run at the second
    monkeypatch.setattr(store, "lock_held", lambda root: next(probes))
    assert status_json(capsys, sample_repo)["state"] == "indexing"


def test_an_index_whose_run_never_wrote_its_state_is_incomplete(capsys, sample_repo):
    store.ensure_folder(sample_repo)
    store.connect(sample_repo).close()  # the schema exists, and no run finished
    report = status_json(capsys, sample_repo)
    assert report["state"] == "incomplete"


def test_a_failed_git_listing_leaves_nothing_behind(capsys, sample_repo, monkeypatch):
    real_git = walk._git

    def git(args, cwd):
        if args[0] == "ls-files":
            return subprocess.CompletedProcess(args, 128, b"", b"error: bad signature\nfatal: index file corrupt\n")
        return real_git(args, cwd)

    monkeypatch.setattr(walk, "_git", git)
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and out == ""
    detail = "error: bad signature; fatal: index file corrupt"  # git's lines, joined into one
    assert err == f"conv-map: git could not list the files in {sample_repo.resolve()}: {detail}\n"
    assert not (sample_repo / ".conv-map").exists()


def test_a_file_that_vanishes_after_the_listing_is_removed(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    listed = walk.list_files(sample_repo)
    (sample_repo / "docs/guide.md").unlink()
    monkeypatch.setattr(walk, "list_files", lambda root: listed)  # the listing still names it
    report = index_json(capsys, sample_repo)
    assert report["files"]["removed"] == 1
    assert "docs/guide.md" not in chunk_ids(sample_repo).values()


def test_status_text_when_ready_prints_the_counts(capsys, sample_repo):
    run_report = index_json(capsys, sample_repo)
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert code == 0
    labels = [line.split(":", 1)[0] for line in out.splitlines()]
    assert labels == [
        "state", "repo", "index", "schema version", "model", "vector length", "last indexed", "files indexed",
        "chunks", "skipped", "lens keyword", "lens vector", "lens exact",
    ]
    assert f"chunks: {run_report['chunks']['total']}\n" in out


def test_a_damaged_index_needs_a_rebuild_and_status_still_reports_it(capsys, sample_repo):
    index_json(capsys, sample_repo)
    path = sample_repo / ".conv-map/index.sqlite"
    for side in ("-wal", "-shm"):  # read every page from the main file
        path.with_name(path.name + side).unlink(missing_ok=True)
    data = path.read_bytes()
    path.write_bytes(data[:4096] + b"\xff" * (len(data) - 4096))  # keep the header, spoil every page
    report = status_json(capsys, sample_repo)
    assert report["state"] == "needs_rebuild" and "--rebuild" in report["reason"]
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert out.startswith("state: needs_rebuild\n") and "never" not in out and "None" not in out
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "--rebuild" in err and "resume" not in err
    index_json(capsys, sample_repo, "--rebuild")
    assert status_json(capsys, sample_repo)["state"] == "ready"


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file modes")
def test_a_read_only_index_file_is_bad_setup_and_nothing_ran(capsys, sample_repo):
    index_json(capsys, sample_repo)
    path = sample_repo / ".conv-map/index.sqlite"
    path.chmod(0o444)
    try:
        code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
        report = status_json(capsys, sample_repo)
    finally:
        path.chmod(0o644)
    assert code == 2 and err.startswith("conv-map: cannot use the index at ") and "resume" not in err
    assert report["state"] == "ready"  # nothing ran, so the last finished run still stands


def test_changed_chunk_caps_need_a_rebuild(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.setattr(chunk, "MAX_LINES", 100)
    report = status_json(capsys, sample_repo)
    assert report["state"] == "needs_rebuild" and "chunk rules or caps changed" in report["reason"]
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "--rebuild" in err
    index_json(capsys, sample_repo, "--rebuild")
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_an_empty_index_file_is_no_index_yet(capsys, sample_repo):
    store.ensure_folder(sample_repo)
    (sample_repo / ".conv-map/index.sqlite").write_bytes(b"")  # a first run stopped before the schema
    assert status_json(capsys, sample_repo)["state"] == "missing"
    index_json(capsys, sample_repo)
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_the_run_lists_its_files_again_under_the_lock(capsys, sample_repo, monkeypatch):
    (sample_repo / "docs/new.md").write_text("# New\n\nFresh notes.\n")
    index_json(capsys, sample_repo)  # a run that held the lock first indexed docs/new.md
    real_list = walk.list_files
    listings = iter([[p for p in real_list(sample_repo) if p != "docs/new.md"]])  # listed before new.md existed
    monkeypatch.setattr(walk, "list_files", lambda root: next(listings, None) or real_list(root))
    report = index_json(capsys, sample_repo)
    assert report["files"]["removed"] == 0
    assert "docs/new.md" in chunk_ids(sample_repo).values()


@pytest.mark.parametrize("failing_key", ["chunker", "created_at"])
def test_a_first_run_that_stops_during_setup_can_resume(capsys, sample_repo, monkeypatch, failing_key):
    real_set = store.set_meta

    def failing_set(conn, key, value):
        if key == failing_key:
            raise sqlite3.OperationalError("disk I/O error")
        real_set(conn, key, value)

    monkeypatch.setattr(store, "set_meta", failing_set)
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 1 and "run `conv-map index` again to resume" in err
    monkeypatch.setattr(store, "set_meta", real_set)
    index_json(capsys, sample_repo)  # the resume works: no "chunk rules changed"
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_a_committed_index_folder_is_not_trusted(capsys, sample_repo):
    index_json(capsys, sample_repo)
    git(sample_repo, "add", "-f", ".conv-map/index.sqlite")  # the repo now ships an index
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and out == "" and "git tracks files under .conv-map/" in err
    report = status_json(capsys, sample_repo)
    assert report["state"] == "needs_rebuild" and "git rm -r --cached -- .conv-map" in report["reason"]


def test_a_file_that_becomes_denied_is_removed(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.setattr(walk, "DENY", walk.DENY + (("guide.md", walk.SECRET),))  # the deny list grew
    report = index_json(capsys, sample_repo)
    assert report["files"]["removed"] == 1
    assert "docs/guide.md" not in chunk_ids(sample_repo).values()


def test_status_reports_a_disk_error_as_bad_setup_not_a_state(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    real_get = store.get_meta

    def failing_get(conn, key):
        if key == "last_indexed_at":
            raise sqlite3.OperationalError("disk I/O error")  # not a damaged file
        return real_get(conn, key)

    monkeypatch.setattr(store, "get_meta", failing_get)
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert code == 2 and out == ""
    assert err.startswith("conv-map: cannot use the index at ") and "--rebuild" not in err


def test_a_damaged_file_found_during_the_run_needs_a_rebuild(capsys, sample_repo, monkeypatch):
    def damaged_replace(*args, **kwargs):
        error = sqlite3.DatabaseError("database disk image is malformed")
        error.sqlite_errorname = "SQLITE_CORRUPT"
        raise error

    monkeypatch.setattr(store, "replace_file", damaged_replace)
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    assert code == 2 and out == ""
    assert "--rebuild" in err and "resume" not in err


def test_status_reports_a_bad_setup_error_with_one_line(capsys, sample_repo, monkeypatch):
    def denied(root):
        raise PermissionError(13, "Permission denied", str(root / ".conv-map/index.lock"))

    monkeypatch.setattr(store, "lock_held", denied)
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert code == 2 and out == ""
    assert err.startswith("conv-map: [Errno 13] Permission denied") and err.count("\n") == 1


def test_the_commands_use_the_current_folder_by_default(capsys, sample_repo, monkeypatch):
    monkeypatch.chdir(sample_repo / "app/models")
    assert status_json(capsys, ".")["state"] == "missing"
    code, out, err = run_cli(capsys, "status", "--json")  # no --repo at all
    assert code == 0 and json.loads(out)["repo"] == str(sample_repo.resolve())


def test_a_pathspec_setting_cannot_switch_off_the_committed_index_check(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    git(sample_repo, "add", "-f", ".conv-map/index.sqlite")
    monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")  # the guard passes no pathspec; this catches one coming back
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "git tracks files under .conv-map/" in err


def test_an_error_names_the_folder_not_a_dot(capsys, tmp_path, monkeypatch):
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.chdir(plain)
    code, out, err = run_cli(capsys, "status")  # --repo defaults to "."
    assert code == 2 and err == f"conv-map: not a git repository: {plain.resolve()}\n"


def test_a_foreign_sqlite_file_needs_a_rebuild_not_a_first_run(capsys, sample_repo):
    store.ensure_folder(sample_repo)
    with sqlite3.connect(sample_repo / ".conv-map/index.sqlite") as other:
        other.execute("CREATE TABLE meta (key TEXT)")  # tables, and user_version 0
    report = status_json(capsys, sample_repo)
    assert report["state"] == "needs_rebuild" and "--rebuild" in report["reason"]
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "--rebuild" in err
    index_json(capsys, sample_repo, "--rebuild")
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_the_index_folder_gitignore_is_restored(capsys, sample_repo):
    (sample_repo / ".conv-map").mkdir()
    (sample_repo / ".conv-map/.gitignore").write_text("*.log\n")  # no longer ignores the index
    index_json(capsys, sample_repo)
    assert (sample_repo / ".conv-map/.gitignore").read_text() == "*\n"
    porcelain = subprocess.run(
        ["git", "status", "--porcelain"], cwd=sample_repo, capture_output=True, text=True, check=True
    ).stdout
    assert ".conv-map" not in porcelain


def test_status_on_a_damaged_empty_index_needs_a_rebuild(capsys, sample_repo):
    store.ensure_folder(sample_repo)
    with sqlite3.connect(sample_repo / ".conv-map/index.sqlite") as other:
        other.execute("CREATE TABLE t (x TEXT)")  # schema version 0, one table
    path = sample_repo / ".conv-map/index.sqlite"
    data = bytearray(path.read_bytes())
    data[100:200] = b"\xff" * 100  # page 1 below the header: the table list is damaged
    path.write_bytes(bytes(data))
    report = status_json(capsys, sample_repo)
    assert report["state"] == "needs_rebuild" and "--rebuild" in report["reason"]


def test_status_reads_one_snapshot_while_a_run_writes(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    before = status_json(capsys, sample_repo)
    real_counts = store.file_counts

    def counts_then_a_write(conn):
        counts = real_counts(conn)
        writer = db(sample_repo)  # another process, between two reads of status
        writer.execute("DELETE FROM chunks")
        writer.commit()
        writer.close()
        return counts

    monkeypatch.setattr(store, "file_counts", counts_then_a_write)
    assert status_json(capsys, sample_repo)["chunks"] == before["chunks"] > 0


def test_removed_or_edited_text_leaves_no_trace_in_the_index_files(capsys, sample_repo):
    # One keyword token each, and one the stemmer keeps whole. The keyword index stores a term's
    # tail even when the term shares a prefix with the term before it, so the tails are checked.
    (sample_repo / "notes").mkdir()
    (sample_repo / "notes/gone.md").write_text("# Gone\n\nzqxqgoneprooftail\n")
    (sample_repo / "notes/kept.md").write_text("# Kept\n\nzqxqeditprooftail\n")
    index_json(capsys, sample_repo)
    (sample_repo / "notes/gone.md").unlink()
    (sample_repo / "notes/kept.md").write_text("# Kept\n\nplain words now\n")
    index_json(capsys, sample_repo)
    with db(sample_repo) as conn:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    for path in (sample_repo / ".conv-map").glob("index.sqlite*"):
        data = path.read_bytes()
        assert b"goneprooftail" not in data and b"editprooftail" not in data, path.name


def test_the_json_reports_keep_their_keys(capsys, sample_repo):
    report = index_json(capsys, sample_repo)
    assert set(report) == {
        "repo", "index", "files", "skipped", "denied", "chunks", "chunks_embedded", "tokens", "cost_usd",
        "seconds", "stopped_early",
    }
    assert set(report["chunks"]) == {"total", "written"}
    assert set(status_json(capsys, sample_repo)) == {
        "repo", "index", "state", "reason", "schema_version", "model", "dimensions", "last_indexed_at",
        "files_indexed", "chunks", "skipped", "lenses",
    }


def test_a_committed_index_under_a_look_alike_folder_name_is_refused(capsys, sample_repo):
    alias = sample_repo / ".Conv-Map"  # another case: a case-insensitive Mac maps it onto `.conv-map`
    alias.mkdir()
    (alias / "index.sqlite").write_text("a planted index\n")
    git(sample_repo, "add", "-f", str(alias / "index.sqlite"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "git tracks files under .Conv-Map/" in err
    assert "git rm -r --cached -- .Conv-Map`" in err  # the name git tracks, not `.conv-map`
    assert "a name that can reach .conv-map/" in err
    assert status_json(capsys, sample_repo)["state"] == "needs_rebuild"
    git(sample_repo, "rm", "-r", "-q", "--cached", ".Conv-Map")  # the advice works
    index_json(capsys, sample_repo, "--rebuild")


def test_a_submodule_at_the_index_folder_is_refused(capsys, sample_repo):
    git(sample_repo, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},.conv-map")
    (sample_repo / ".conv-map").mkdir()  # its checkout could hold a planted index
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "git tracks files under .conv-map/," in err
    assert status_json(capsys, sample_repo)["state"] == "needs_rebuild"


def test_a_tracked_link_to_the_index_folder_is_not_a_committed_index(capsys, sample_repo):
    (sample_repo / "cache").symlink_to(".conv-map")
    git(sample_repo, "add", "cache")  # git tracks the link itself, never files through it
    index_json(capsys, sample_repo)
    index_json(capsys, sample_repo)  # now the folder exists, and the link reaches it


def test_index_and_status_agree_on_a_linked_index_folder_that_git_tracks(capsys, sample_repo):
    (sample_repo / ".conv-map").mkdir()
    (sample_repo / ".conv-map/x").write_text("x\n")
    git(sample_repo, "add", "-f", ".conv-map/x")
    (sample_repo / ".conv-map/x").unlink()
    (sample_repo / ".conv-map").rmdir()
    (sample_repo / "ci").mkdir()
    (sample_repo / ".conv-map").symlink_to("ci")  # both at once: a link, and a tracked name
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "is a link, holds a link, or is not a folder" in err and "git rm" not in err
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert code == 2 and "is a link, holds a link, or is not a folder" in err


def test_with_the_key_removed_the_vector_lens_is_unavailable(capsys, sample_repo, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.delenv(embed.KEY)
    lenses = index_lenses(status_json(capsys, sample_repo))
    assert lenses == [
        {"name": "keyword", "available": True},
        {"name": "vector", "available": False, "reason": embed.NO_KEY},
    ]


def test_another_model_makes_both_lenses_unavailable_and_status_still_exits_0(capsys, sample_repo):
    index_json(capsys, sample_repo)
    with db(sample_repo) as conn:
        conn.execute("UPDATE meta SET value = 'openai/text-embedding-3-small' WHERE key = 'model'")
    report = status_json(capsys, sample_repo)  # asserts exit 0
    assert report["state"] == "needs_rebuild" and "conv-map index --rebuild" in report["reason"]
    assert all(lens == {"name": lens["name"], "available": False, "reason": report["reason"]} for lens in index_lenses(report))


def test_with_no_index_the_model_fields_are_null_and_no_lens_can_be_asked(capsys, sample_repo):
    report = status_json(capsys, sample_repo)
    assert report["state"] == "missing" and report["model"] is None and report["dimensions"] is None
    assert [lens["available"] for lens in index_lenses(report)] == [False, False]
    assert all(lens["reason"] == index.MISSING for lens in index_lenses(report))


def test_rough_size_does_not_follow_a_symlink(sample_repo, tmp_path):
    before = index.rough_size(str(sample_repo))
    outside = tmp_path / "outside.txt"
    outside.write_bytes(b"x" * 5000)
    link = sample_repo / "docs" / "linked.md"
    link.symlink_to(outside)
    git(sample_repo, "add", "docs/linked.md")
    after = index.rough_size(str(sample_repo))
    assert after["files"] == before["files"] + 1
    assert after["bytes"] == before["bytes"]
    assert after["unreadable"] == before["unreadable"] + 1


def test_the_key_appears_in_no_status_output(capsys, sample_repo, monkeypatch):
    sentinel = "sk-or-sentinel-4444444444"
    index_json(capsys, sample_repo)
    monkeypatch.setenv(embed.KEY, sentinel)
    for args in (("status",), ("status", "--json")):
        code, out, err = run_cli(capsys, *args, "--repo", str(sample_repo))
        assert code == 0 and sentinel not in out + err
