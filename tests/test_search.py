import hashlib
import json
import re
import sqlite3
import ssl
import urllib.error

import pytest

from codegrasp import chunk, cli, embed, index, search, store, walk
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
    # Second in both lenses beats first in one: 2/62 > 1/61. With no constant, all three would tie at 1.
    places = {1: ("a.rb", 1), 2: ("b.rb", 1), 3: ("c.rb", 1)}
    assert [chunk_id for chunk_id, _ in search.fuse({"keyword": [1, 2], "vector": [3, 2]}, places.__getitem__)] == [2, 1, 3]


def test_code_wins_a_close_call_against_a_note_or_a_test():
    places = {1: ("docs/plan.md", 1), 2: ("app/refund.rb", 1), 3: ("test/refund_test.rb", 1)}
    # Unweighted, the note (first in both lenses) and the test (second) would beat the code (third).
    fused = search.fuse({"keyword": [1, 3, 2], "vector": [1, 3, 2]}, places.__getitem__)
    assert [chunk_id for chunk_id, _ in fused] == [2, 1, 3]  # 2/63 > 0.95 * 2/61 > 0.95 * 2/62


def test_a_much_better_note_still_beats_code():
    places = {1: ("docs/runbook.md", 1), 2: ("app/deploy.rb", 1)}
    ranked = {"keyword": [1] + list(range(100, 108)) + [2], "vector": [1] + list(range(100, 108)) + [2]}
    places.update({chunk_id: (f"app/other_{chunk_id}.rb", 1) for chunk_id in range(100, 108)})
    order = [chunk_id for chunk_id, _ in search.fuse(ranked, places.__getitem__)]
    assert order.index(1) < order.index(2)  # first against tenth: 0.95 * 2/61 > 2/70


@pytest.mark.parametrize("path, second", [
    ("app/models/invoice.rb", False), ("app/test_helpers.rb", False), ("src/codegrasp/search.py", False),
    ("README.md", True), ("docs/x.markdown", True), ("test/lib/a_test.rb", True), ("spec/a_spec.rb", True),
    ("tests/test_search.py", True), ("lib/foo_test.rb", True), ("docs/NOTES.MD", True), ("Spec/a.rb", True),
    # Each rule on its own: a top-level test folder, a _test.py name, a test_*.py name.
    ("test/support/helper.rb", True), ("spec/support/x.rb", True), ("lib/a_test.py", True), ("pkg/test_x.py", True),
    ("app/test/foo.rb", False),  # only a top-level folder counts; a nested one needs a test name
])
def test_secondary_marks_markdown_and_test_files(path, second):
    assert search.secondary(path) is second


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


def test_a_question_of_only_question_words_skips_the_keyword_lens(capsys, indexed):
    result = search_json(capsys, indexed, "where is the")
    keyword = lens(result, "keyword")
    assert keyword == {"name": "keyword", "status": "skipped", "reason": "no search words left after dropping question words"}
    assert lens(result, "vector")["status"] == "answered"  # AGENTS.md rule 8: a skip is not a pass
    assert result["hits"] and all(hit["found_by"] == ["vector"] for hit in result["hits"])


def test_with_no_search_words_and_no_key_no_lens_answers_and_search_exits_1(capsys, indexed, monkeypatch):
    monkeypatch.delenv(embed.KEY)
    code, out, err = run_cli(capsys, "search", "where", "is", "the", "--repo", str(indexed))
    assert code == 1 and out.splitlines() == [
        "keyword skipped: no search words left after dropping question words",
        f"vector skipped: {embed.NO_KEY}",
        "no hits",
    ]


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
        (lambda: urllib.error.URLError(ConnectionRefusedError()), "failed", "could not reach openrouter.ai"),
        (lambda: ssl.SSLEOFError(8, "EOF occurred in violation of protocol"), "failed", "could not reach openrouter.ai after 2 attempts"),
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
        "left out the question words: where, is, the; an index run stopped early; results may miss files"
    )
    assert lens(result, "vector")["note"] == "an index run stopped early; results may miss files"


def test_search_never_changes_the_index(capsys, indexed):
    folder = indexed / ".codegrasp"

    def files():
        # A read may add SQLite's -shm file (shared memory) and an empty -wal file. A write in
        # WAL mode would land in the -wal file, so a -wal file that holds anything counts.
        return {
            str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in folder.rglob("*")  # the run logs in `logs/` too
            if path.is_file() and not path.name.endswith("-shm") and not (path.name.endswith("-wal") and not path.stat().st_size)
        }

    before = files()
    search_json(capsys, indexed, "invoice total")
    assert files() == before


def test_the_json_result_shape(capsys, indexed, monkeypatch):
    result = search_json(capsys, indexed, "invoice total")
    assert set(result) == {"hits", "lenses"}
    for hit in result["hits"]:
        assert set(hit) == {"path", "start_line", "end_line", "snippet", "found_by", "kind", "name", "truncated", "source_sha256"}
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


def test_a_question_vector_of_another_length_fails_only_the_vector_lens(capsys, indexed):
    with db(indexed) as conn:
        conn.execute("UPDATE meta SET value = '32' WHERE key = 'dimensions'")
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed))
    assert code == 0 and err == ""
    assert out.splitlines()[0].startswith("vector failed: ")
    assert "vector of length 64, and this index holds vectors of length 32" in out
    assert "app/models/invoice.rb" in out  # the keyword hits stay


def test_a_file_the_deny_list_now_covers_never_comes_back_as_a_hit(capsys, indexed, monkeypatch):
    before = {hit["path"] for hit in search_json(capsys, indexed, "invoice", "--limit", "50")["hits"]}
    assert "app/models/invoice.rb" in before
    monkeypatch.setattr(walk, "DENY", walk.DENY + (("invoice.rb", walk.SECRET),))  # the deny list grew; the rows stay
    after = {hit["path"] for hit in search_json(capsys, indexed, "invoice", "--limit", "50")["hits"]}
    assert after == before - {"app/models/invoice.rb"}  # the plan's deny check on every hit


def test_search_refuses_an_index_built_with_other_chunk_rules(capsys, indexed, monkeypatch):
    monkeypatch.setattr(chunk, "MAX_LINES", 100)
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed))
    assert code == 2 and out == "" and "chunk rules or caps changed" in err and "--rebuild" in err


def test_a_database_error_in_the_vector_scan_fails_only_that_lens(capsys, indexed, monkeypatch):
    def broken(conn):
        raise sqlite3.OperationalError("disk I/O error")
        yield

    monkeypatch.setattr(store, "vectors", broken)
    result = search_json(capsys, indexed, "invoice total")
    assert lens(result, "vector") == {"name": "vector", "status": "failed", "reason": "the vector search failed: disk I/O error"}
    assert result["hits"] and all(hit["found_by"] == ["keyword"] for hit in result["hits"])


@pytest.mark.parametrize("target", ["keyword_matches", "vectors"])
def test_a_damaged_index_file_that_a_lens_finds_needs_a_rebuild(capsys, indexed, monkeypatch, target):
    def damaged(*args):
        error = sqlite3.DatabaseError("database disk image is malformed")
        error.sqlite_errorname = "SQLITE_CORRUPT"
        raise error

    monkeypatch.setattr(store, target, damaged)
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed))
    assert code == 2 and out == "" and "--rebuild" in err


def test_while_a_run_holds_the_lock_each_answered_lens_says_so(capsys, indexed):
    with store.run_lock(indexed):
        result = search_json(capsys, indexed, "invoice total")
    assert lens(result, "keyword")["note"] == lens(result, "vector")["note"] == search.PARTIAL["indexing"]


def test_the_text_printer_prints_notes_first_and_a_blank_line_between_hits():
    hit = {"path": "a.rb", "start_line": 1, "end_line": 2, "snippet": "x\n\ny", "truncated": False}
    result = {"hits": [hit, {**hit, "path": "b.rb"}], "lenses": [{"name": "keyword", "status": "answered", "note": "n"}]}
    assert cli.format_result(result) == "keyword: n\na.rb:1-2\n  x\n\n  y\n\nb.rb:1-2\n  x\n\n  y"


def test_text_output_separates_the_hits(capsys, indexed):
    code, out, err = run_cli(capsys, "search", "where", "is", "the", "invoice", "total", "--repo", str(indexed))
    lines = out.splitlines()
    assert code == 0 and lines[0] == "keyword: left out the question words: where, is, the"
    heads = [n for n, line in enumerate(lines) if re.fullmatch(r"\S+:\d+(-\d+)?", line)]
    assert heads[0] == 1 and len(heads) > 1 and all(lines[n - 1] == "" for n in heads[1:])


@pytest.mark.parametrize("question", ["", "   "])
def test_an_empty_question_is_bad_use(capsys, indexed, question):
    code, out, err = run_cli(capsys, "search", question, "--repo", str(indexed))
    assert code == 2 and out == "" and "the question is empty" in err


def test_a_question_with_no_letters_or_digits_says_so(capsys, indexed):
    keyword = lens(search_json(capsys, indexed, "???"), "keyword")
    assert keyword == {"name": "keyword", "status": "skipped", "reason": "the question has no letters or digits to search for"}


def test_a_search_waits_at_most_1_second_on_a_rate_limit(capsys, indexed, fake_openrouter):
    fake_openrouter.on[1] = failing(lambda: http_error(429, "slow down", retry_after="30"))
    result = search_json(capsys, indexed, "invoice total")
    assert fake_openrouter.sleeps == [1] and lens(result, "vector")["status"] == "answered"


def test_a_key_with_a_line_break_fails_the_vector_lens_and_is_never_shown(capsys, indexed, fake_openrouter, monkeypatch):
    monkeypatch.setenv(embed.KEY, "sk-or-sentinel-4444\n")
    code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(indexed), "--json")
    assert code == 0 and "sk-or-sentinel-4444" not in out + err and fake_openrouter.requests == []
    assert lens(json.loads(out), "vector") == {"name": "vector", "status": "failed", "reason": embed.BAD_KEY}


def test_both_lenses_read_one_snapshot_while_a_run_writes(capsys, indexed, monkeypatch):
    real = store.keyword_matches

    def matches_then_a_write(conn, query):
        rows = list(real(conn, query))
        writer = db(indexed)  # another connection writes between the two lenses
        writer.execute("DELETE FROM chunks_fts")
        writer.execute("DELETE FROM chunks")
        writer.commit()
        writer.close()
        return rows

    monkeypatch.setattr(store, "keyword_matches", matches_then_a_write)
    result = search_json(capsys, indexed, "invoice total")
    assert result["hits"] and result["hits"][0]["found_by"] == ["keyword", "vector"]


def test_a_snippet_is_cut_at_30_lines_or_2000_characters():
    assert search.cut_snippet("short\ntext") == ("short\ntext", False)
    snippet, cut = search.cut_snippet("\n".join(["y" * 100] * 25))  # 25 lines, 2,524 characters
    assert cut and len(snippet) == 2000


def test_denied_chunks_leave_each_lens_before_its_cut(capsys, tmp_path, fake_openrouter, monkeypatch):
    repo = small_repo(tmp_path, {
        "notes/a.md": "# Payout\npayout payout payout\n",
        "notes/b.md": "# Payout\npayout payout payout\n",
        "lib/c.rb": "def payout\n  1\nend\n",
    })
    index_json(capsys, repo)
    monkeypatch.setattr(search, "DEPTH", 2)
    monkeypatch.setattr(walk, "DENY", walk.DENY + (("notes/", walk.SECRET),))  # the deny list grew; the rows stay
    [hit] = search_json(capsys, repo, "payout")["hits"]
    assert (hit["path"], hit["found_by"]) == ("lib/c.rb", ["keyword", "vector"])  # not crowded out by denied chunks


def test_a_hit_with_no_heading_or_symbol_has_no_name(capsys, tmp_path, fake_openrouter):
    repo = small_repo(tmp_path, {"docs/notes.md": "release notes with no heading\n"})
    index_json(capsys, repo)
    [hit] = search_json(capsys, repo, "release notes")["hits"]
    assert hit["name"] is None


def test_with_no_index_file_while_a_run_holds_the_lock_search_says_so(capsys, sample_repo):
    store.ensure_folder(sample_repo)
    with store.run_lock(sample_repo):
        code, out, err = run_cli(capsys, "search", "invoice", "--repo", str(sample_repo))
    assert code == 2 and out == "" and err == f"codegrasp: {index.INDEXING}\n"


def test_search_asks_openrouter_before_it_opens_its_read_snapshot(capsys, indexed, fake_openrouter, monkeypatch):
    # A snapshot held across the network call would keep SQLite from resetting the WAL while a run writes.
    events = []
    begin_read = store.begin_read

    def spy_begin_read(conn):
        events.append("snapshot")
        return begin_read(conn)

    def spy_request(reply):
        events.append("request")
        return reply

    monkeypatch.setattr(store, "begin_read", spy_begin_read)
    fake_openrouter.every = spy_request
    search_json(capsys, indexed, "invoice total")
    assert events == ["request", "snapshot"]
