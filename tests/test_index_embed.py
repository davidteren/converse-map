import json
import logging
import os
import shlex
import shutil
import signal
import sqlite3
import urllib.error
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from converse_map import chunk, embed, index, store, walk
from conftest import failing, git, http_error, make_repo
from test_index import db, ids_by_path, index_json, index_lenses, log_note, run_cli, status_json
from test_search import small_repo


def test_with_no_key_index_creates_nothing(capsys, sample_repo):
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and out == ""
    assert err == f"conv-map: {embed.NO_KEY}\n"
    assert not (sample_repo / ".conv-map").exists()  # the EP-04 done-when


def test_a_rebuild_with_no_key_leaves_the_old_index_as_it_was(capsys, sample_repo, monkeypatch, fake_openrouter):
    index_json(capsys, sample_repo)
    path = sample_repo / ".conv-map/index.sqlite"
    before = path.read_bytes()
    monkeypatch.delenv(embed.KEY)
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--rebuild")
    assert code == 2 and embed.KEY in err
    assert path.read_bytes() == before  # the key check runs before --rebuild deletes anything


def stored_paths(repo):
    """The files the index holds chunks for."""
    with db(repo) as conn:
        return {row[0] for row in conn.execute("SELECT DISTINCT path FROM chunks")}


def sent_path(text):
    """The file a sent chunk text came from: its first line, after the document prefix."""
    return text.removeprefix(embed.DOCUMENT_PREFIX).splitlines()[0].removeprefix("path: ")


def sent_paths(requests):
    return {sent_path(text) for body in requests for text in body["input"]}


def finished_files(repo, requests):
    """The files whose every chunk went out in these requests."""
    sent = Counter(sent_path(text) for body in requests for text in body["input"])
    return {path for path, count in sent.items() if count == len(chunk.chunk_file(path, (repo / path).read_text()))}


def three_method_repo(tmp_path):
    repo = tmp_path / "three"
    (repo / "lib").mkdir(parents=True)
    (repo / "lib/three.rb").write_text("class Three\n  def a\n  end\n\n  def b\n  end\n\n  def c\n  end\nend\n")
    git(repo, "-c", "init.defaultBranch=main", "init", "-q")
    git(repo, "add", "-A")
    return repo


def test_a_first_build_embeds_every_chunk_and_is_ready(capsys, sample_repo, fake_openrouter):
    report = index_json(capsys, sample_repo)
    with db(sample_repo) as conn:
        chunks = conn.execute("SELECT count(*) FROM chunks WHERE length(vector) = 64 * 4").fetchone()[0]
        keywords = conn.execute("SELECT count(*) FROM chunks_fts").fetchone()[0]
    assert chunks == keywords == report["chunks"]["total"] == report["chunks_embedded"] > 0
    assert report["tokens"] == 10 * chunks and report["cost_usd"] == pytest.approx(1e-6 * chunks)
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_a_one_line_edit_embeds_only_that_file(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    before = ids_by_path(sample_repo, exclude="app/models/invoice.rb")
    fake_openrouter.requests.clear()
    path = sample_repo / "app/models/invoice.rb"
    path.write_text(path.read_text().replace("def total", "def total # edited", 1))
    report = index_json(capsys, sample_repo)
    assert sent_paths(fake_openrouter.requests) == {"app/models/invoice.rb"}
    assert ids_by_path(sample_repo, exclude="app/models/invoice.rb") == before  # the Phase 1 exit line
    assert report["files"]["changed"] == 1 and report["files"]["new"] == 0


def test_with_no_change_nothing_is_sent(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    fake_openrouter.requests.clear()
    report = index_json(capsys, sample_repo)
    assert fake_openrouter.requests == [] and report["chunks_embedded"] == 0


def test_a_failed_request_keeps_the_finished_files_and_the_next_run_resumes(capsys, sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[1] = fake_openrouter.on[2] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    assert code == 1
    changed = sum(1 for e in walk.scan(sample_repo) if not (e.category or e.skip_reason or e.vanished))
    finished = finished_files(sample_repo, fake_openrouter.requests[:2])
    assert stored_paths(sample_repo) == finished  # the rest keep no rows
    reason = f"stopped after {len(finished)} of {changed} changed files: HTTP 503 from OpenRouter after 5 attempts (No instances available)"
    assert err.splitlines()[-1] == f"conv-map: {reason}; run `conv-map index` again to resume" + log_note(sample_repo)
    stopped = json.loads(out)
    assert stopped["stopped_early"] == reason
    # Two requests of 5 texts went through; the fake bills 10 tokens and 1e-6 dollars a text.
    assert (stopped["chunks_embedded"], stopped["tokens"]) == (10, 100) and stopped["cost_usd"] == pytest.approx(10e-6)
    assert status_json(capsys, sample_repo)["state"] == "incomplete"
    fake_openrouter.every = None
    fake_openrouter.requests.clear()
    index_json(capsys, sample_repo)
    assert sent_paths(fake_openrouter.requests).isdisjoint(finished)  # only what was left
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_a_file_that_spans_two_requests_commits_whole(capsys, tmp_path, fake_openrouter, monkeypatch):
    repo = three_method_repo(tmp_path)
    monkeypatch.setattr(embed, "BATCH", 2)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(400, "bad input"))
    code, out, err = run_cli(capsys, "index", "--repo", str(repo))
    assert code == 1 and stored_paths(repo) == set()  # its first two chunks had vectors, and it is still absent
    fake_openrouter.every = None
    index_json(capsys, repo)
    assert stored_paths(repo) == {"lib/three.rb"}


def test_a_rejected_key_exits_2_and_commits_no_file(capsys, sample_repo, fake_openrouter):
    fake_openrouter.every = failing(lambda: http_error(401, "User not found"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "OpenRouter rejected the key" in err
    assert stored_paths(sample_repo) == set() and len(fake_openrouter.requests) == 1


def test_another_model_in_the_index_is_refused_before_any_request(capsys, sample_repo, fake_openrouter):
    report = index_json(capsys, sample_repo)
    with db(sample_repo) as conn:
        conn.execute("UPDATE meta SET value = 'openai/text-embedding-3-small' WHERE key = 'model'")
    fake_openrouter.requests.clear()
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and fake_openrouter.requests == []
    assert f"run `conv-map index --rebuild` (re-embeds about {report['chunks']['total']} chunks; costs cents)" in err


@pytest.mark.parametrize("status", [401, 402, 403, 503])
def test_the_key_appears_nowhere(capsys, sample_repo, fake_openrouter, monkeypatch, caplog, status):
    caplog.set_level(logging.DEBUG)  # the default level would miss a debug line
    sentinel = "sk-or-sentinel-9876543210"
    monkeypatch.setenv(embed.KEY, sentinel)
    fake_openrouter.every = failing(lambda: http_error(status, f"no such key {sentinel}"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    assert code in (1, 2) and "[redacted]" in err
    assert sentinel not in out + err + caplog.text
    logs = list((sample_repo / ".conv-map/logs").glob("*.log"))
    assert logs  # the run logged, so the check below reads its log
    for path in [*(sample_repo / ".conv-map").glob("index.sqlite*"), *logs]:
        assert sentinel.encode() not in path.read_bytes()


def test_a_key_rejected_in_the_middle_of_a_run_keeps_the_finished_files(capsys, sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(401, "User not found"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    finished = finished_files(sample_repo, fake_openrouter.requests[:1])
    changed = sum(1 for e in walk.scan(sample_repo) if not (e.category or e.skip_reason or e.vanished))
    cause = "OpenRouter rejected the key: HTTP 401 (User not found); check OPENROUTER_API_KEY"
    detail = (
        f"the run stopped partway, after {len(finished)} of {changed} changed files, "
        f"with 5 chunks embedded, 50 tokens, and a cost of $0.000005: {cause}"
    )
    assert code == 2
    assert err.splitlines()[-1] == f"conv-map: {detail}; then run `conv-map index` again to resume" + log_note(sample_repo)
    stopped = json.loads(out)  # this exit 2 already did work, so --json prints the partial summary
    assert stopped["stopped_early"] == detail
    assert (stopped["chunks_embedded"], stopped["tokens"]) == (5, 50) and stopped["cost_usd"] == pytest.approx(5e-6)
    assert finished and stored_paths(sample_repo) == finished
    report = status_json(capsys, sample_repo)
    assert report["state"] == "incomplete"
    log = store.latest_log(walk.repo_root(str(sample_repo)))
    assert report["reason"] == (
        f"an index run stopped early ({cause}); run `conv-map index` to finish it; the latest run log is at {log}"
    )
    fake_openrouter.every = None
    index_json(capsys, sample_repo)  # a good key finishes the run
    assert status_json(capsys, sample_repo)["state"] == "ready"
    with db(sample_repo) as conn:  # a later run that dies without a word must not show the old cause
        conn.execute("UPDATE meta SET value = 'running' WHERE key = 'run_state'")
    latest = store.latest_log(walk.repo_root(str(sample_repo)))
    assert status_json(capsys, sample_repo)["reason"] == f"{index.INCOMPLETE}; the latest run log is at {latest}"


@pytest.mark.parametrize(
    ("answer", "code", "requests"),
    [
        (lambda: http_error(401, "User not found"), 2, 1),
        (lambda: http_error(402, "Insufficient credits"), 2, 1),
        (lambda: urllib.error.URLError(ConnectionRefusedError(61, "Connection refused")), 2, 5),
    ],
)
def test_a_rebuild_whose_key_check_fails_deletes_nothing(capsys, sample_repo, fake_openrouter, answer, code, requests):
    index_json(capsys, sample_repo)
    path = sample_repo / ".conv-map/index.sqlite"
    before = path.read_bytes()
    fake_openrouter.requests.clear()
    fake_openrouter.every = failing(answer)
    status, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--rebuild", "--json")
    assert status == 2 and out == "" and path.read_bytes() == before  # nothing ran, so exit 2
    assert err.splitlines() == [
        "checking the key with one small request before the rebuild",
        err.splitlines()[-1],
    ] and err.splitlines()[-1].startswith("conv-map: the rebuild stopped before it deleted anything: ")
    assert [len(body["input"]) for body in fake_openrouter.requests] == [1] * requests  # only the key check went out
    assert " finished\n" in run_log(sample_repo)  # a run refused before the lock makes no log


def test_a_rebuild_checks_the_key_with_one_small_request_then_builds(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    fake_openrouter.requests.clear()
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--rebuild", "--json")
    report = json.loads(out)
    assert code == 0 and err.splitlines()[0] == "checking the key with one small request before the rebuild"
    first, *rest = fake_openrouter.requests
    assert len(first["input"]) == 1
    assert sum(len(body["input"]) for body in rest) == report["chunks_embedded"] == report["chunks"]["total"] > 0
    root = shlex.quote(str(walk.repo_root(str(sample_repo))))
    assert run_log(sample_repo).splitlines()[0].endswith(f" conv-map index --rebuild --repo {root}")
    assert "checking the key" not in run_log(sample_repo)  # it prints before the lock, as the README says


def test_a_stopped_rebuild_resumes_with_a_plain_index_run(capsys, sample_repo, fake_openrouter, monkeypatch):
    # The README says so: a second `--rebuild` would delete the part already paid for.
    index_json(capsys, sample_repo)
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.requests.clear()
    fake_openrouter.on[1] = fake_openrouter.on[2] = fake_openrouter.on[3] = lambda reply: reply  # the key check, two batches
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    assert run_cli(capsys, "index", "--repo", str(sample_repo), "--rebuild")[0] == 1
    finished = finished_files(sample_repo, fake_openrouter.requests[1:3])
    assert finished and stored_paths(sample_repo) == finished
    assert status_json(capsys, sample_repo)["state"] == "incomplete"
    fake_openrouter.every = None
    fake_openrouter.requests.clear()
    assert index_json(capsys, sample_repo)["stopped_early"] is None
    sent = sent_paths(fake_openrouter.requests)
    assert sent and not sent & finished  # the finished files were kept, not sent again
    assert status_json(capsys, sample_repo)["state"] == "ready"


def stop_with_paid_chunks(capsys, tmp_path, fake_openrouter, monkeypatch):
    """A first `conv-map index` that stores one file, then stops: chunks are paid for, and no run finished."""
    repo = small_repo(tmp_path, {"lib/a.rb": "def alpha\n  1\nend\n", "lib/b.rb": "def beta\n  2\nend\n"})
    monkeypatch.setattr(embed, "BATCH", 1)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    assert run_cli(capsys, "index", "--repo", str(repo))[0] == 1
    fake_openrouter.every = None
    fake_openrouter.requests.clear()
    with db(repo) as conn:
        assert store.chunk_count(conn) > 0
    assert status_json(capsys, repo)["last_indexed_at"] is None
    return repo


def test_a_rebuild_of_a_stopped_first_build_says_to_resume_it(capsys, tmp_path, fake_openrouter, monkeypatch):
    repo = stop_with_paid_chunks(capsys, tmp_path, fake_openrouter, monkeypatch)
    code, out, err = run_cli(capsys, "index", "--repo", str(repo), "--rebuild")
    assert code == 2 and out == ""
    assert err.splitlines()[-1] == f"conv-map: {index.PAID_INCOMPLETE}"
    assert err.splitlines()[-1].endswith("run `conv-map index`, or call the index tool without rebuild")
    asked = len(fake_openrouter.requests)
    run_cli(capsys, "index", "--repo", str(repo), "--rebuild")
    assert len(fake_openrouter.requests) == asked  # refused before the paid key check
    with db(repo) as conn:
        assert store.chunk_count(conn) > 0  # nothing paid for was deleted


def test_a_stop_before_embedding_says_that_no_changed_file_was_stored(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    (sample_repo / "docs/guide.md").unlink()  # a removal for the walk phase
    path = sample_repo / "app/models/invoice.rb"
    path.write_text(path.read_text() + "\n# edited\n")

    def broken(conn, path):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(store, "remove_file", broken)
    fake_openrouter.requests.clear()
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    seen = json.loads(out)["files"]["seen"]
    assert code == 1 and fake_openrouter.requests == []
    assert err.splitlines()[-1] == (
        f"conv-map: index stopped: OperationalError: disk I/O error; {seen} of {seen} files checked, "
        "and no file was embedded yet; run `conv-map index` again to resume" + log_note(sample_repo)
    )


def test_a_key_a_header_cannot_carry_exits_2_and_creates_nothing(capsys, sample_repo, monkeypatch):
    monkeypatch.setenv(embed.KEY, "sk-or-sentinel-3333\n")
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and err == f"conv-map: {embed.BAD_KEY}\n" and out == ""
    assert not (sample_repo / ".conv-map").exists()


def test_the_summary_says_unknown_when_the_api_reports_no_usage(capsys, sample_repo, fake_openrouter):
    fake_openrouter.every = lambda reply: {key: value for key, value in reply.items() if key != "usage"}
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 0 and {"tokens: unknown", "cost: unknown"} <= set(out.splitlines())


def test_progress_names_the_job_then_each_request_on_stderr(capsys, sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setattr(embed, "BATCH", 5)
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    report = json.loads(out)
    total, files = report["chunks_embedded"], report["files"]["new"]
    done = [min(n, total) for n in range(5, total + 5, 5)]
    assert code == 0 and err.splitlines() == [f"embedding {total} chunks from {files} files"] + [
        f"embedded {n} of {total} chunks" for n in done
    ]


def test_status_says_a_key_with_a_line_break_cannot_serve_the_vector_lens(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.setenv(embed.KEY, "sk-or-sentinel-1111\n")
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo), "--json")
    vector = next(entry for entry in json.loads(out)["lenses"] if entry["name"] == "vector")
    assert code == 0 and vector == {"name": "vector", "available": False, "reason": embed.BAD_KEY}
    assert "sentinel" not in out + err


def test_a_sqlite_too_old_for_the_index_is_refused_before_a_rebuild_deletes_anything(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    path = sample_repo / ".conv-map/index.sqlite"
    before = path.read_bytes()
    fake_openrouter.requests.clear()
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 41, 2))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--rebuild")
    assert code == 2 and "is older than 3.42" in err
    assert fake_openrouter.requests == [] and path.read_bytes() == before


def shorter(reply):
    """The fake's reply with every vector cut to 32 numbers: the model changed its vector length."""
    return {**reply, "data": [{**item, "embedding": item["embedding"][:32]} for item in reply["data"]]}


def test_a_model_that_starts_returning_another_vector_length_needs_a_rebuild(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    fake_openrouter.every = shorter
    path = sample_repo / "app/models/invoice.rb"
    path.write_text(path.read_text() + "\n# edited\n")
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    message = err.splitlines()[-1].removeprefix("conv-map: ")
    assert code == 2 and message.startswith("the run stopped partway,")
    assert "vectors of length 32, and this index holds vectors of length 64" in message
    assert json.loads(out)["stopped_early"] + log_note(sample_repo) == message  # the message also names the log
    report = status_json(capsys, sample_repo)
    assert report["state"] == "needs_rebuild" and not any(lens["available"] for lens in index_lenses(report))
    assert report["reason"].startswith("the last index run found that the embedding model returned vectors of length 32, ")
    assert f"(re-embeds about {report['chunks']} chunks; costs cents)" in report["reason"]  # the size the index still has
    fake_openrouter.requests.clear()
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and "--rebuild" in err and fake_openrouter.requests == []  # refused before a paid request
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(sample_repo))
    assert code == 2 and "--rebuild" in err and fake_openrouter.requests == []
    index_json(capsys, sample_repo, "--rebuild")  # the model's new length
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_a_sqlite_without_fts5_is_refused_before_a_rebuild_deletes_anything(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    path = sample_repo / ".conv-map/index.sqlite"
    before = path.read_bytes()
    fake_openrouter.requests.clear()
    monkeypatch.setattr(store, "_SCHEMA", store._SCHEMA.replace("USING fts5", "USING fts5_missing"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--rebuild")
    assert code == 2 and "has no FTS5" in err
    assert fake_openrouter.requests == [] and path.read_bytes() == before


def test_a_length_change_in_the_middle_of_a_first_build_keeps_the_finished_files(capsys, sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = shorter
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    finished = finished_files(sample_repo, fake_openrouter.requests[:1])
    assert code == 2 and "the run stopped partway," in err and finished and stored_paths(sample_repo) == finished
    report = status_json(capsys, sample_repo)
    assert report["state"] == "needs_rebuild" and report["reason"].startswith("the last index run found that ")
    rebuilt = index_json(capsys, sample_repo, "--rebuild")  # every vector now has the new length
    assert f"(re-embeds about {rebuilt['chunks_embedded']} chunks; costs cents)" in report["reason"]
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_a_length_change_that_only_search_meets_leaves_status_ready(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    fake_openrouter.every = shorter
    fake_openrouter.requests.clear()
    index_json(capsys, sample_repo)  # no file changed, so no request goes out and nothing is learned
    assert fake_openrouter.requests == [] and status_json(capsys, sample_repo)["state"] == "ready"
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(sample_repo), "--json")
    assert code == 0 and err == ""
    result = json.loads(out)
    vector = next(entry for entry in result["lenses"] if entry["name"] == "vector")
    assert vector["status"] == "failed" and "vector of length 32, and this index holds vectors of length 64" in vector["reason"]
    assert any(hit["found_by"] == ["keyword"] for hit in result["hits"])
    assert status_json(capsys, sample_repo)["state"] == "ready"  # search never writes (AGENTS.md rule 9)


def test_an_index_request_holds_no_more_characters_than_the_budget(capsys, sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setattr(embed, "BATCH_CHARS", 2000)
    index_json(capsys, sample_repo)
    sizes = [[len(text) - len(embed.DOCUMENT_PREFIX) for text in body["input"]] for body in fake_openrouter.requests]
    assert len(sizes) > 1 and all(sum(size) <= 2000 or len(size) == 1 for size in sizes)
    assert status_json(capsys, sample_repo)["state"] == "ready"


def test_a_file_that_one_request_finished_is_stored_when_the_next_request_fails(capsys, sample_repo, fake_openrouter, monkeypatch):
    # Each request is its own step, so the index does not hold a finished file back for a later request.
    monkeypatch.setattr(embed, "BATCH_CHARS", 2000)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    finished = finished_files(sample_repo, fake_openrouter.requests[:1])
    assert code == 1 and finished and stored_paths(sample_repo) == finished


BEGUN = datetime(2026, 10, 16, 19, 5, 12, tzinfo=UTC)  # a run's start time, for the logs made below
OLD_LOGS = [f"2000-01-{day:02d}T00-00-00Z.log" for day in range(1, 13)]  # twelve earlier runs, oldest first


def run_log(repo) -> str:
    """The newest run log."""
    return store.latest_log(walk.repo_root(str(repo))).read_text()


def logs_folder_names(repo) -> list[str]:
    """The names in the logs folder."""
    return sorted(path.name for path in store.logs_folder(walk.repo_root(str(repo))).iterdir())


def logged_report(text: str) -> dict:
    """The report at the end of a run log."""
    return json.loads(text[text.index("\n{") + 1 :])


def test_a_run_that_stops_after_it_did_work_names_its_log(capsys, sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setenv(embed.KEY, "sk-or-sentinel-7777")
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(401, "User not found"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    assert code == 2 and err.splitlines()[-1].endswith(log_note(sample_repo))
    text = run_log(sample_repo)
    assert "embedded 5 of" in text and "stopped with exit 2: the run stopped partway" in text
    assert logged_report(text) == json.loads(out)  # the partial summary, spend included
    assert "sk-or-sentinel-7777" not in text


def test_every_run_writes_its_own_log_and_a_finished_run_does_not_mention_it(capsys, sample_repo, fake_openrouter):
    root = walk.repo_root(str(sample_repo))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    first = store.latest_log(root)
    text = first.read_text()
    assert code == 0 and ".log" not in out + err
    assert first.parent == root / ".conv-map" / "logs"  # AGENTS.md rule 4
    when, command = text.splitlines()[0].split(" ", 1)
    assert when.endswith("+00:00") and first.name == datetime.fromisoformat(when).strftime(store.LOG_NAME_FORMAT)  # UTC start
    assert command == f"conv-map index --repo {shlex.quote(str(root))}"
    assert " finished\n" in text and logged_report(text) == json.loads(out)
    again = index_json(capsys, sample_repo)  # the next run writes its own log
    second = store.latest_log(root)
    assert second != first and first.read_text() == text  # the earlier log stays as it was
    assert second.read_text().count(" conv-map index ") == 1 and logged_report(second.read_text()) == again
    assert "\0" not in second.read_text()


class Frozen(datetime):
    """A clock stopped at BEGUN, so two runs start in the same second."""

    @classmethod
    def now(cls, tz=None):
        return BEGUN


def test_a_retry_keeps_the_log_that_a_stop_message_named(capsys, sample_repo, fake_openrouter, monkeypatch):
    # Issue #22: a retry that is refused after the lock writes its own log, so it cannot erase the named one.
    monkeypatch.setattr(index, "datetime", Frozen)
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = shorter
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))  # stops partway: a length change
    named = Path(err.splitlines()[-1].rsplit("; the log of this run is at ", 1)[1])
    before = named.read_text()
    assert code == 2 and "stopped with exit 2: the run stopped partway" in before
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))  # refused: the index needs a rebuild
    assert code == 2 and "the log of this run" not in err  # refused before any work, so it names no log
    assert named.read_text() == before
    retry = store.latest_log(walk.repo_root(str(sample_repo)))
    assert "stopped with exit 2: the last index run found that" in retry.read_text()
    assert (named.name, retry.name) == ("2026-10-16T19-05-12Z.log", "2026-10-16T19-05-13Z.log")  # one second later


def test_a_run_that_stops_before_it_changes_the_index_leaves_ready_and_its_own_log(capsys, sample_repo, fake_openrouter, monkeypatch):
    # Issue #22, the second case: `ready` stays true, and the stopped log describes only its own run.
    index_json(capsys, sample_repo)
    root = walk.repo_root(str(sample_repo))
    finished = store.latest_log(root)
    listings = iter([walk.list_files(root)])

    def list_files(root):
        try:
            return next(listings)  # the listing before the lock
        except StopIteration:
            raise KeyboardInterrupt from None  # the listing under the lock, before any write

    monkeypatch.setattr(walk, "list_files", list_files)
    with pytest.raises(KeyboardInterrupt):
        run_cli(capsys, "index", "--repo", str(sample_repo))
    stopped = store.latest_log(root)
    assert status_json(capsys, sample_repo)["state"] == "ready"
    assert stopped != finished and " finished\n" in finished.read_text()
    assert stopped.read_text().rstrip().endswith(" stopped: KeyboardInterrupt") and " finished\n" not in stopped.read_text()


def test_a_run_that_finds_another_run_going_makes_no_log(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    before = logs_folder_names(sample_repo)
    with store.run_lock(sample_repo):
        code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and logs_folder_names(sample_repo) == before


def test_a_run_cut_short_by_ctrl_c_says_so_in_its_log(capsys, sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(KeyboardInterrupt)
    with pytest.raises(KeyboardInterrupt):
        run_cli(capsys, "index", "--repo", str(sample_repo))
    assert run_log(sample_repo).rstrip().endswith(" stopped: KeyboardInterrupt")
    latest = store.latest_log(walk.repo_root(str(sample_repo)))
    assert status_json(capsys, sample_repo)["reason"] == f"{index.INCOMPLETE}; the latest run log is at {latest}"


def test_the_error_that_names_the_log_reads_the_same_as_text(sample_repo, fake_openrouter, monkeypatch):
    # The command prints `message`; another caller may print the error itself.
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(401, "User not found"))
    with pytest.raises(embed.KeyRejected) as caught:
        index.run(str(sample_repo))
    assert str(caught.value) == caught.value.message and caught.value.message.endswith(log_note(sample_repo))


def test_a_log_that_cannot_be_made_does_not_change_how_a_run_ends(capsys, sample_repo, fake_openrouter, monkeypatch):
    def refused(root):
        raise PermissionError(13, "Permission denied")  # as a read-only logs folder would, also for root

    monkeypatch.setattr(store, "_open_logs", refused)
    assert index_json(capsys, sample_repo)["stopped_early"] is None
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[len(fake_openrouter.requests) + 1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    path = sample_repo / "app/models/invoice.rb"
    path.write_text(path.read_text() + "\n# edited\n")
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 1 and "HTTP 503 from OpenRouter" in err.splitlines()[-1]  # the run's own error, not the log's
    assert "the log of this run" not in err  # the run could not make its log, so it names none


def test_a_new_log_removes_the_oldest_so_10_stay(capsys, sample_repo, fake_openrouter, tmp_path):
    root = walk.repo_root(str(sample_repo))
    store.ensure_folder(root)
    logs = store.logs_folder(root)
    logs.mkdir()
    for name in OLD_LOGS:
        (logs / name).write_text(name)
    kept = tmp_path / "kept.log"
    kept.write_text("keep")
    (logs / OLD_LOGS[0]).unlink()
    (logs / OLD_LOGS[0]).symlink_to(kept)  # a link among the old logs: the link goes, its target stays
    mine = ["saved.log", "2000-1-13T00-00-00Z.log", "２０００-01-13T00-00-00Z.log"]  # not the exact form of a run log
    for name in mine:
        (logs / name).write_text("mine")  # no run removes these
    (logs / "1999-12-31T00-00-00Z.log").mkdir()  # the oldest name, but a folder: it stays, and pruning goes on
    index_json(capsys, sample_repo)
    stays = [*mine, "1999-12-31T00-00-00Z.log"]
    assert logs_folder_names(sample_repo) == sorted([*OLD_LOGS[-9:], store.latest_log(root).name, *stays])
    assert kept.read_text() == "keep" and (logs / OLD_LOGS[-1]).read_text() == OLD_LOGS[-1]
    index_json(capsys, sample_repo)
    assert len(logs_folder_names(sample_repo)) == 10 + len(stays) and OLD_LOGS[-9] not in logs_folder_names(sample_repo)


@pytest.mark.parametrize("planted", ["link", "file", "pipe"])
def test_a_link_or_a_file_at_the_logs_folder_is_removed_not_followed(capsys, sample_repo, fake_openrouter, tmp_path, planted):
    root = walk.repo_root(str(sample_repo))
    store.ensure_folder(root)
    outside = tmp_path / "outside"
    outside.mkdir()
    for name in OLD_LOGS:  # pruning through a link would remove some of these
        (outside / name).write_text("keep")
    logs = store.logs_folder(root)
    if planted == "link":
        logs.symlink_to(outside, target_is_directory=True)
    elif planted == "file":
        logs.write_text("keep")
    else:
        os.mkfifo(logs)  # opening a pipe waits for a writer; the run removes it and never opens it

    def blocked(signum, frame):
        pytest.fail("the index run blocked on what was at the logs folder")

    previous = signal.signal(signal.SIGALRM, blocked)
    signal.alarm(20)
    try:
        assert index_json(capsys, sample_repo)["stopped_early"] is None
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    assert sorted(path.name for path in outside.iterdir()) == OLD_LOGS  # nothing pruned or written there
    assert not logs.is_symlink() and logs_folder_names(sample_repo) == [store.latest_log(root).name]


def test_a_link_that_comes_back_at_the_logs_folder_is_never_followed(tmp_path, monkeypatch):
    store.folder(tmp_path).mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    for name in OLD_LOGS:
        (outside / name).write_text("keep")
    store.logs_folder(tmp_path).symlink_to(outside, target_is_directory=True)
    monkeypatch.setattr(Path, "unlink", lambda self, missing_ok=False: None)  # the link is back at once
    with store.new_log(tmp_path, BEGUN) as (log, path):
        assert log is None and path is None and store.write_log(log, "a log line\n") is False
    assert sorted(path.name for path in outside.iterdir()) == OLD_LOGS
    assert store.latest_log(tmp_path) is None  # status follows no link at the logs folder either


@pytest.mark.parametrize("planted", ["link", "dangling link", "hard link", "pipe"])
def test_a_new_log_never_writes_into_what_is_at_its_name(tmp_path, planted):
    store.folder(tmp_path).mkdir()
    store.logs_folder(tmp_path).mkdir()
    target = tmp_path / "index.sqlite"
    target.write_text("keep")
    taken = store.logs_folder(tmp_path) / "2026-10-16T19-05-12Z.log"
    if planted == "link":
        taken.symlink_to(target)
    elif planted == "dangling link":
        taken.symlink_to(tmp_path / "missing")
    elif planted == "hard link":
        os.link(target, taken)
    else:
        os.mkfifo(taken)
    with store.new_log(tmp_path, BEGUN) as (log, path):
        assert store.write_log(log, "a log line\n")
    assert path.name == "2026-10-16T19-05-13Z.log" and path.read_text() == "a log line\n"  # the next free second
    assert target.read_text() == "keep" and not (tmp_path / "missing").exists()


def test_a_link_that_appears_at_the_name_before_the_create_is_never_followed(tmp_path, monkeypatch):
    store.folder(tmp_path).mkdir()
    store.logs_folder(tmp_path).mkdir()
    target = tmp_path / "index.sqlite"
    target.write_text("keep")
    (store.logs_folder(tmp_path) / "2026-10-16T19-05-12Z.log").symlink_to(target)
    monkeypatch.setattr(os, "listdir", lambda folder: [])  # the listing misses the link: it appears just after
    with store.new_log(tmp_path, BEGUN) as (log, path):
        assert log is None and path is None and store.write_log(log, "a log line\n") is False
    assert target.read_text() == "keep"


def test_runs_in_one_second_get_their_own_logs_in_run_order(tmp_path):
    store.folder(tmp_path).mkdir()
    made = []
    for run in range(1, 13):
        with store.new_log(tmp_path, BEGUN) as (log, path):
            store.write_log(log, f"run {run}\n")
            made.append(path)
    assert [path.name for path in made[:2]] == ["2026-10-16T19-05-12Z.log", "2026-10-16T19-05-13Z.log"]
    assert sorted(store.logs_folder(tmp_path).iterdir()) == sorted(made[-10:])  # the oldest two are gone
    assert store.latest_log(tmp_path) == made[-1] and made[-1].read_text() == "run 12\n"
    with store.new_log(tmp_path, BEGUN + timedelta(minutes=1)) as (log, path):
        assert path.name == "2026-10-16T19-06-12Z.log"  # a later start keeps its own time


def test_a_clock_that_moved_back_keeps_the_logs_in_run_order(tmp_path):
    # Ten logs from a clock that ran a day ahead: a new log still sorts newest, so the retry keeps it.
    store.folder(tmp_path).mkdir()
    store.logs_folder(tmp_path).mkdir()
    for second in range(10):
        (store.logs_folder(tmp_path) / f"2026-10-17T00-00-{second:02d}Z.log").write_text("ahead")
    with store.new_log(tmp_path, BEGUN) as (log, named):
        store.write_log(log, "stopped\n")
    assert named.name == "2026-10-17T00-00-10Z.log" and store.latest_log(tmp_path) == named
    with store.new_log(tmp_path, BEGUN) as (log, retry):
        assert retry.name == "2026-10-17T00-00-11Z.log"
    assert named.read_text() == "stopped\n" and len(list(store.logs_folder(tmp_path).iterdir())) == 10


def test_a_newest_log_at_the_last_second_of_9999_makes_no_log_and_no_error(tmp_path):
    store.folder(tmp_path).mkdir()
    store.logs_folder(tmp_path).mkdir()
    (store.logs_folder(tmp_path) / "9999-12-31T23-59-59Z.log").write_text("planted")  # one second later overflows
    with store.new_log(tmp_path, BEGUN) as (log, path):
        assert log is None and path is None


def test_status_skips_a_log_that_is_gone_since_the_listing(tmp_path, monkeypatch):
    store.folder(tmp_path).mkdir()
    with store.new_log(tmp_path, BEGUN) as (log, path):
        pass
    listdir = os.listdir
    monkeypatch.setattr(os, "listdir", lambda folder: [*listdir(folder), "2999-01-01T00-00-00Z.log"])  # pruned since
    assert store.latest_log(tmp_path) == path


def test_the_log_path_is_named_only_while_it_holds_this_runs_log(tmp_path):
    store.folder(tmp_path).mkdir()
    with store.new_log(tmp_path, BEGUN) as (log, path):
        assert store.names_log(log, path)
        other = tmp_path / "other.log"
        other.write_text("")
        other.replace(path)  # the path is there, but it holds another file
        assert not store.names_log(log, path)
    assert not store.names_log(None, None)


def test_an_unexpected_error_goes_into_the_log_by_its_type_only(capsys, sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setattr(embed, "BATCH", 5)
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: RuntimeError("a bug that quotes sk-or-sentinel-5555"))
    with pytest.raises(RuntimeError):
        run_cli(capsys, "index", "--repo", str(sample_repo))
    text = run_log(sample_repo)
    assert text.rstrip().endswith(" stopped: RuntimeError") and "sk-or-sentinel-5555" not in text


def test_search_and_status_never_write_a_log(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    logs = store.logs_folder(walk.repo_root(str(sample_repo)))
    shutil.rmtree(logs)
    run_cli(capsys, "search", "invoice total", "--repo", str(sample_repo))
    status_json(capsys, sample_repo)
    assert not logs.exists()


def test_status_names_the_newest_run_log_that_is_a_file(capsys, sample_repo, fake_openrouter, tmp_path):
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    run_cli(capsys, "index", "--repo", str(sample_repo))
    root = walk.repo_root(str(sample_repo))
    log = store.latest_log(root)
    report = status_json(capsys, sample_repo)
    assert report["state"] == "incomplete" and report["reason"].endswith(f"; the latest run log is at {log}")
    newer = log.with_name("2999-01-01T00-00-00Z.log")
    newer.mkdir()  # a newer name, but not a file
    assert status_json(capsys, sample_repo)["reason"].endswith(f"; the latest run log is at {log}")
    newer.rmdir()
    newer.symlink_to(sample_repo / "docs/guide.md")  # a link, for example to the repo's `.env`, is no run's log
    assert status_json(capsys, sample_repo)["reason"].endswith(f"; the latest run log is at {log}")
    logs = store.logs_folder(root)
    logs.rename(tmp_path / "moved")
    logs.symlink_to(tmp_path / "moved", target_is_directory=True)  # a linked logs folder: status follows no link
    reason = status_json(capsys, sample_repo)["reason"]
    assert "run log" not in reason and "HTTP 503 from OpenRouter" in reason  # the cause stays


def test_a_later_run_that_stops_before_it_clears_the_cause_has_the_latest_log(capsys, sample_repo, fake_openrouter, monkeypatch):
    # The shown cause is the earlier run's, and the named log is the later run's: status says "latest", not "that run".
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    run_cli(capsys, "index", "--repo", str(sample_repo))
    root = walk.repo_root(str(sample_repo))
    first = store.latest_log(root)
    listings = iter([walk.list_files(root)])

    def list_files(root):
        try:
            return next(listings)  # the listing before the lock
        except StopIteration:
            raise KeyboardInterrupt from None  # the listing under the lock, after the log is made

    monkeypatch.setattr(walk, "list_files", list_files)
    with pytest.raises(KeyboardInterrupt):
        run_cli(capsys, "index", "--repo", str(sample_repo))
    log = store.latest_log(root)
    reason = status_json(capsys, sample_repo)["reason"]
    assert log != first and "HTTP 503 from OpenRouter" in reason and reason.endswith(f"; the latest run log is at {log}")
    assert log.read_text().rstrip().endswith(" stopped: KeyboardInterrupt")


def test_a_stop_whose_ending_cannot_be_logged_names_no_log(capsys, sample_repo, fake_openrouter, monkeypatch):
    # The message names the log only when the log says how the run ended.
    real = store.write_log
    monkeypatch.setattr(store, "write_log", lambda log, text: " stopped with exit " not in text and real(log, text))
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 1 and "the log of this run" not in err


def test_the_log_names_a_repo_path_with_a_space_as_one_word(capsys, tmp_path, fake_openrouter):
    (tmp_path / "a folder").mkdir()
    repo = make_repo(tmp_path / "a folder")
    index_json(capsys, repo)
    command = run_log(repo).splitlines()[0].split(" ", 1)[1]  # the time, then the command
    assert shlex.split(command) == ["conv-map", "index", "--repo", str(walk.repo_root(str(repo)))]


def test_a_write_the_disk_refuses_is_swallowed():
    class Full:
        def write(self, text):
            raise OSError(28, "No space left on device")

    assert store.write_log(Full(), "a log line\n") is False


@pytest.mark.parametrize("planted", ["link", "hard link"])
def test_a_linked_log_locks_nothing_out_and_its_target_stays(capsys, sample_repo, fake_openrouter, tmp_path, planted):
    # A person may keep a copy of a log with `ln`; no command refuses the folder, and no run writes through it.
    index_json(capsys, sample_repo)
    kept = tmp_path / "kept.log"
    kept.write_text("keep")
    log = store.latest_log(walk.repo_root(str(sample_repo)))
    log.unlink()
    if planted == "link":
        log.symlink_to(kept)
    else:
        os.link(kept, log)
    assert status_json(capsys, sample_repo)["state"] == "ready"
    assert run_cli(capsys, "search", "invoice total", "--repo", str(sample_repo))[0] == 0
    assert index_json(capsys, sample_repo)["stopped_early"] is None
    assert kept.read_text() == "keep" and " finished\n" in run_log(sample_repo)


def test_a_log_moved_during_the_run_is_not_named_at_its_old_path(capsys, sample_repo, fake_openrouter, tmp_path):
    # The run keeps writing to its open file; the message names the path only while the path is that file.
    root = walk.repo_root(str(sample_repo))
    saved = tmp_path / "saved.log"

    def move_then_fail(reply):
        if not saved.exists():
            store.latest_log(root).rename(saved)
        raise http_error(503, "No instances available")

    fake_openrouter.every = move_then_fail
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 1 and "the log of this run" not in err
    assert "stopped with exit 1: stopped after 0 of" in saved.read_text()  # the run's log went where it was moved
