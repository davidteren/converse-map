import hashlib
import json

import pytest

from codegrasp import cli, embed, search
from conftest import failing, git, http_error
from test_index import db, index_json, run_cli


def search_json(capsys, repo, *words, code=0):
    status, out, err = run_cli(capsys, "search", *words, "--repo", str(repo), "--json")
    assert status == code, err
    return json.loads(out)


def lens(result, name):
    return next(entry for entry in result["lenses"] if entry["name"] == name)


def small_repo(tmp_path, files):
    repo = tmp_path / "small"
    for path, text in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text)
    git(repo, "-c", "init.defaultBranch=main", "init", "-q")
    git(repo, "add", "-A")
    return repo


@pytest.fixture
def indexed(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    fake_openrouter.requests.clear()
    return sample_repo


def test_a_plain_question_finds_the_known_method_first(capsys, indexed):
    first = search_json(capsys, indexed, "sum of the line amounts")["hits"][0]  # the EP-04 done-when
    assert (first["path"], first["start_line"], first["name"]) == ("app/models/invoice.rb", 6, "Billing::Invoice#total")
    assert first["found_by"] == ["keyword", "vector"]


def test_each_lens_can_find_a_hit_the_other_misses(capsys, tmp_path, fake_openrouter, monkeypatch):
    repo = small_repo(tmp_path, {
        "lib/a.rb": "def payout_total\n  42\nend\n",
        "lib/b.rb": "def disbursement\n  ledger\nend\n",
        "lib/c.rb": "def disbursement_report\n  ledger\nend\n",
    })
    index_json(capsys, repo)
    monkeypatch.setattr(search, "DEPTH", 2)
    fake_openrouter.synonyms = {"payout": "disbursement"}  # only the question moves; the stored vectors stay
    found = {hit["path"]: hit["found_by"] for hit in search_json(capsys, repo, "payout")["hits"]}
    assert found["lib/a.rb"] == ["keyword"] and found["lib/b.rb"] == ["vector"]  # the F-10 acceptance


def test_the_fusion_order_worked_out_by_hand():
    places = {1: ("b.rb", 1), 2: ("c.rb", 1), 3: ("a.rb", 5), 4: ("a.rb", 9)}
    fused = search.fuse({"keyword": [1, 2, 3], "vector": [3, 4, 1]}, places.__getitem__)
    # 1 and 3 each score 1/61 + 1/63; 2 and 4 each score 1/62. Ties break by path, then line.
    assert fused == [(3, ["keyword", "vector"]), (1, ["keyword", "vector"]), (4, ["vector"]), (2, ["keyword"])]


def test_with_no_key_the_vector_lens_is_skipped_and_keyword_hits_remain(capsys, indexed, monkeypatch):
    monkeypatch.delenv(embed.KEY)
    result = search_json(capsys, indexed, "invoice total")
    assert lens(result, "vector") == {"name": "vector", "status": "skipped", "reason": embed.NO_KEY}
    assert result["hits"] and all(hit["found_by"] == ["keyword"] for hit in result["hits"])


def test_with_no_index_search_is_bad_setup(capsys, sample_repo):
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(sample_repo))
    assert code == 2 and out == ""
    assert err.startswith("codegrasp: no index yet: ") and "`codegrasp index`" in err
    assert not (sample_repo / ".codegrasp").exists()


def test_another_model_is_refused_with_no_network_call(capsys, indexed, fake_openrouter):
    with db(indexed) as conn:
        conn.execute("UPDATE meta SET value = 'openai/text-embedding-3-small' WHERE key = 'model'")
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed))
    assert code == 2 and "codegrasp index --rebuild" in err and fake_openrouter.requests == []


def test_query_syntax_cannot_break_the_keyword_lens(capsys, indexed):
    result = search_json(capsys, indexed, '"foo" AND (bar OR baz*) NEAR/2 -qux: ^')
    assert lens(result, "keyword")["status"] == "answered"


def test_a_question_of_only_question_words_leaves_no_keyword_query(capsys, indexed):
    result = search_json(capsys, indexed, "where is the")
    keyword = lens(result, "keyword")
    assert keyword == {"name": "keyword", "status": "answered", "note": "no search words left after dropping question words"}
    assert lens(result, "vector")["status"] == "answered"
    assert all(hit["found_by"] == ["vector"] for hit in result["hits"])


def test_the_keyword_note_names_the_dropped_question_words(capsys, indexed):
    note = lens(search_json(capsys, indexed, "where is the invoice total"), "keyword")["note"]
    assert note == "left out the question words: where, is, the"


def test_the_limit_defaults_to_8_and_must_be_1_to_50(capsys, indexed):
    assert len(search_json(capsys, indexed, "def end class")["hits"]) == 8
    for limit in ("0", "51"):
        code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed), "--limit", limit)
        assert code == 2 and out == "" and "--limit must be from 1 to 50" in err


def test_a_long_section_gives_a_cut_snippet_with_the_full_range(capsys, tmp_path, fake_openrouter):
    body = "\n".join(f"line {n} of the release notes" for n in range(1, 100))
    repo = small_repo(tmp_path, {"docs/notes.md": f"# Release notes\n{body}\n"})
    index_json(capsys, repo)
    [hit] = search_json(capsys, repo, "release notes")["hits"]
    assert hit["truncated"] and len(hit["snippet"].split("\n")) == 30
    assert (hit["start_line"], hit["end_line"]) == (1, 100)
    code, out, err = run_cli(capsys, "search", "release", "notes", "--repo", str(repo))
    assert out.splitlines()[-1] == "(snippet cut; the hit covers lines 1 to 100)"


@pytest.mark.parametrize(
    ("answer", "status", "reason"),
    [
        (lambda: http_error(503, "No instances available"), "failed", "HTTP 503 from OpenRouter after 2 attempts"),
        (TimeoutError, "timeout", "no answer from OpenRouter within 15 seconds, after 2 attempts"),
        (lambda: __import__("urllib.error").error.URLError(ConnectionRefusedError()), "failed", "could not reach openrouter.ai"),
    ],
)
def test_a_failed_query_call_leaves_the_keyword_hits(capsys, indexed, fake_openrouter, answer, status, reason):
    fake_openrouter.every = failing(answer)
    result = search_json(capsys, indexed, "invoice total")
    vector = lens(result, "vector")
    assert vector["status"] == status and reason in vector["reason"]
    assert result["hits"] and lens(result, "keyword")["status"] == "answered"


def test_no_lens_answered_exits_1_and_prints_both_reasons(capsys, indexed, monkeypatch):
    monkeypatch.delenv(embed.KEY)
    monkeypatch.setattr(search, "keyword_query", lambda question: ('"unterminated', []))  # the SQLite call fails
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed))
    assert code == 1 and err == ""
    lines = out.splitlines()
    assert lines[0].startswith("keyword failed: the keyword search failed: ")
    assert lines[1] == f"vector skipped: {embed.NO_KEY}" and lines[2] == "no hits"


def test_after_a_run_that_stopped_early_each_answered_lens_says_so(capsys, indexed):
    with db(indexed) as conn:
        conn.execute("UPDATE meta SET value = 'running' WHERE key = 'run_state'")
    result = search_json(capsys, indexed, "where is the invoice total")
    assert lens(result, "keyword")["note"] == (
        "left out the question words: where, is, the; the last index run stopped early; results may miss files"
    )
    assert lens(result, "vector")["note"] == "the last index run stopped early; results may miss files"


def test_search_never_changes_the_index(capsys, indexed):
    path = indexed / ".codegrasp/index.sqlite"
    before = (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size)
    search_json(capsys, indexed, "invoice total")
    assert (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size) == before


def test_the_json_result_shape(capsys, indexed, monkeypatch):
    result = search_json(capsys, indexed, "invoice total")
    assert set(result) == {"hits", "lenses"}
    for hit in result["hits"]:
        assert set(hit) == {"path", "start_line", "end_line", "snippet", "found_by", "kind", "name", "truncated"}
    assert result["lenses"] == [{"name": "keyword", "status": "answered"}, {"name": "vector", "status": "answered"}]
    monkeypatch.delenv(embed.KEY)
    skipped = lens(search_json(capsys, indexed, "invoice"), "vector")
    assert set(skipped) == {"name", "status", "reason"}


def test_text_output_puts_lens_problems_first_and_says_no_hits(capsys, indexed, monkeypatch):
    monkeypatch.delenv(embed.KEY)
    code, out, err = run_cli(capsys, "search", "invoice", "total", "--repo", str(indexed))
    lines = out.splitlines()
    assert code == 0 and lines[0] == f"vector skipped: {embed.NO_KEY}"
    assert lines[1].startswith("app/models/invoice.rb:") and lines[2].startswith("  ")
    code, out, err = run_cli(capsys, "search", "zzzqqq", "--repo", str(indexed))
    assert out.splitlines()[-1] == "no hits"


def test_the_key_appears_in_no_search_output(capsys, indexed, fake_openrouter, monkeypatch):
    sentinel = "sk-or-sentinel-5555555555"
    monkeypatch.setenv(embed.KEY, sentinel)
    fake_openrouter.every = failing(lambda: http_error(401, f"no such key {sentinel}"))
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed), "--json")
    assert code == 0 and "[redacted]" in out and sentinel not in out + err


def test_the_text_printer_marks_a_one_line_hit_with_one_line_number():
    result = {"hits": [{"path": "a.rb", "start_line": 3, "end_line": 3, "snippet": "X = 1", "truncated": False}], "lenses": []}
    assert cli.format_result(result) == "a.rb:3\n  X = 1"


def test_search_refuses_an_index_that_git_tracks(capsys, indexed):
    git(indexed, "add", "-f", ".codegrasp/index.sqlite")  # a planted index would feed an agent's context
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed))
    assert code == 2 and out == "" and "git tracks files under .codegrasp/" in err


def test_search_refuses_a_linked_index_folder(capsys, sample_repo, tmp_path):
    (tmp_path / "elsewhere").mkdir()
    (sample_repo / ".codegrasp").symlink_to(tmp_path / "elsewhere")
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(sample_repo))
    assert code == 2 and "is a link, holds a link, or is not a folder" in err


def test_a_question_vector_of_another_length_needs_a_rebuild(capsys, indexed):
    with db(indexed) as conn:
        conn.execute("UPDATE meta SET value = '32' WHERE key = 'dimensions'")
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed))
    assert code == 2 and "vector of length 64, and this index holds vectors of length 32" in err
