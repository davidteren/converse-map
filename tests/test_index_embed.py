import json

import pytest

from codegrasp import chunk, embed, walk
from conftest import failing, git, http_error
from test_index import db, ids_by_path, index_json, run_cli, status_json


def test_with_no_key_index_creates_nothing(capsys, sample_repo):
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo))
    assert code == 2 and out == ""
    assert err == f"codegrasp: {embed.NO_KEY}\n"
    assert not (sample_repo / ".codegrasp").exists()  # the EP-04 done-when


def test_a_rebuild_with_no_key_leaves_the_old_index_as_it_was(capsys, sample_repo, monkeypatch, fake_openrouter):
    index_json(capsys, sample_repo)
    path = sample_repo / ".codegrasp/index.sqlite"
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
    first_two = fake_openrouter.requests[:2]
    texts = {}
    for body in first_two:
        for text in body["input"]:
            texts.setdefault(sent_path(text), []).append(text)
    changed = sum(1 for e in walk.scan(sample_repo) if not (e.category or e.skip_reason or e.vanished))
    finished = {path for path, chunks in texts.items() if len(chunks) == len(chunk.chunk_file(path, (sample_repo / path).read_text()))}
    assert stored_paths(sample_repo) == finished  # the rest keep no rows
    reason = f"stopped after {len(finished)} of {changed} changed files: HTTP 503 from OpenRouter after 5 attempts (No instances available)"
    assert err.splitlines()[-1] == f"codegrasp: {reason}; run `codegrasp index` again to resume"
    assert json.loads(out)["stopped_early"] == reason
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
    assert f"run `codegrasp index --rebuild` (re-embeds about {report['chunks']['total']} chunks; costs cents)" in err


@pytest.mark.parametrize("status", [401, 503])
def test_the_key_appears_nowhere(capsys, sample_repo, fake_openrouter, monkeypatch, caplog, status):
    sentinel = "sk-or-sentinel-9876543210"
    monkeypatch.setenv(embed.KEY, sentinel)
    fake_openrouter.every = failing(lambda: http_error(status, f"no such key {sentinel}"))
    code, out, err = run_cli(capsys, "index", "--repo", str(sample_repo), "--json")
    assert code in (1, 2) and "[redacted]" in err
    assert sentinel not in out + err + caplog.text
    for path in (sample_repo / ".codegrasp").glob("index.sqlite*"):
        assert sentinel.encode() not in path.read_bytes()
