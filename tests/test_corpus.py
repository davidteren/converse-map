"""Bounded corpus navigation keeps source provenance and reads no excluded content."""

import hashlib
import json

import pytest
from mcp import Client

from codegrasp import CodegraspError, cli, corpus, index, server, store, walk
from conftest import git
from test_search import small_repo


@pytest.fixture
def documents(tmp_path):
    repo = small_repo(tmp_path, {
        "README.md": "# Collection\nA small collection.\n",
        "docs/plan.md": "# Plan\nPurpose.\n## Evidence\nSource.\n",
        "docs/many.md": "".join(f"# Topic {n}\nDetail {n}.\n" for n in range(12)),
        "docs2/other.md": "# Other\nSeparate prefix.\n",
        "Gemfile.lock": "lock data\n",
        ".env": "EXAMPLE=fake\n",
        "long.txt": "".join(f"line {n}\n" for n in range(1, 301)),
    })
    (repo / "image.bin").write_bytes(b"\x00\x01")
    index.run(str(repo), keyword_only=True)
    return repo


def test_map_pages_children_and_keeps_coverage_without_reading_sources(documents, monkeypatch):
    def no_read(*args):
        raise AssertionError("a map must not read source contents")
    monkeypatch.setattr(walk, "read_file", no_read)
    first = corpus.map(str(documents), limit=2)
    assert [e["path"] for e in first["entries"]] == ["docs", "docs2"]
    assert first["pagination"] == {"offset": 0, "limit": 2, "total": 6, "next_offset": 2}
    assert first["coverage"] == {
        "listed_files": 8, "indexed_files": 5, "skipped_files": 2,
        "skipped": {"binary": 1, "lockfile": 1}, "denied": {"secret": 1}, "unindexed_files": 0,
    }
    assert first["entries"][0]["count"] == 2
    second = corpus.map(str(documents), limit=2, offset=2)
    assert not {e["path"] for e in first["entries"]} & {e["path"] for e in second["entries"]}
    assert ".env" not in json.dumps(first)


def test_map_has_observed_bounded_headings_and_hashes(documents):
    report = corpus.map(str(documents), prefix="docs/")
    assert report["prefix"] == "docs"
    assert report["coverage"]["listed_files"] == 2
    entries = {e["path"]: e for e in report["entries"]}
    plan = entries["docs/plan.md"]
    assert plan["sha256"] == hashlib.sha256((documents / "docs/plan.md").read_bytes()).hexdigest()
    assert plan["heading"] == "Plan"
    assert [h["heading"] for h in plan["headings"]] == ["Plan", "Plan > Evidence"]
    assert plan["headings"][1]["start_line"] == 3
    many = entries["docs/many.md"]
    assert len(many["headings"]) == corpus.MAX_HEADINGS
    assert many["headings_total"] == 12 and many["headings_truncated"]
    assert corpus.map(str(documents), prefix="docs/plan.md")["entries"] == [plan]


def test_map_reports_unindexed_files_and_does_not_refresh(documents):
    (documents / "docs/new.md").write_text("# New\n")
    before = store.db_path(documents).read_bytes()
    report = corpus.map(str(documents), prefix="docs")
    assert report["coverage"]["unindexed_files"] == 1
    assert next(e for e in report["entries"] if e["path"] == "docs/new.md")["status"] == "unindexed"
    assert store.db_path(documents).read_bytes() == before


def test_read_returns_exact_lines_and_source_hash_without_writes(documents):
    before = store.db_path(documents).read_bytes()
    result = corpus.read(str(documents), "docs/plan.md", start_line=2, end_line=3)
    assert result["content"] == "Purpose.\n## Evidence\n"
    assert (result["start_line"], result["end_line"], result["total_lines"]) == (2, 3, 4)
    assert result["sha256"] == hashlib.sha256((documents / "docs/plan.md").read_bytes()).hexdigest()
    assert not result["truncated"] and result["next_start_line"] == 4
    assert store.db_path(documents).read_bytes() == before


def test_read_enforces_line_and_character_caps(documents):
    default = corpus.read(str(documents), "long.txt")
    assert default["end_line"] == 80 and default["next_start_line"] == 81 and default["truncated"]
    limited = corpus.read(str(documents), "long.txt", end_line=300)
    assert limited["end_line"] == corpus.MAX_READ_LINES and limited["truncated"]
    chars = corpus.read(str(documents), "long.txt", end_line=300, max_chars=9)
    assert chars["content"] == "line 1\nli" and chars["end_line"] == 2 and chars["truncated"]
    assert chars["next_start_line"] == 2


def test_read_preserves_unicode_and_crlf_line_numbering(tmp_path):
    repo = small_repo(tmp_path, {"notes.md": "one\u2028still one\r\ntwo\n"})
    index.run(str(repo), keyword_only=True)
    result = corpus.read(str(repo), "notes.md", start_line=1, end_line=1)
    assert result["content"] == "one\u2028still one\r\n"
    assert result["end_line"] == 1 and result["total_lines"] == 2


def test_read_refuses_stale_source_and_never_refreshes(documents):
    path = documents / "docs/plan.md"
    path.write_text("# Changed\n")
    before = store.db_path(documents).read_bytes()
    with pytest.raises(CodegraspError, match="changed since indexing"):
        corpus.read(str(documents), "docs/plan.md")
    assert store.db_path(documents).read_bytes() == before


@pytest.mark.parametrize("path", ["../outside", "/etc/passwd", "docs/../README.md", "./README.md", "docs//plan.md", "docs\\plan.md", "a\x00b", "/"])
def test_paths_cannot_escape_or_alias_the_root(documents, path):
    with pytest.raises(CodegraspError, match="relative"):
        corpus.read(str(documents), path)
    with pytest.raises(CodegraspError, match="relative"):
        corpus.map(str(documents), prefix=path)


@pytest.mark.parametrize("path", [".env", "Gemfile.lock", "image.bin", "missing.md"])
def test_read_refuses_denied_skipped_and_unindexed_files(documents, path):
    with pytest.raises(CodegraspError, match="excluded|no indexed source"):
        corpus.read(str(documents), path)


@pytest.mark.parametrize("folder", [False, True])
def test_read_and_map_refuse_a_source_replaced_by_a_symlink(documents, tmp_path, folder):
    target = documents / ("docs" if folder else "README.md")
    moved = tmp_path / "moved"
    target.rename(moved)
    target.symlink_to(moved, target_is_directory=folder)
    with pytest.raises(CodegraspError, match="not a regular file"):
        corpus.read(str(documents), "docs/plan.md" if folder else "README.md")
    mapped = corpus.map(str(documents), prefix="docs" if folder else "README.md")
    assert mapped["coverage"]["indexed_files"] == 0
    assert all(not e["headings"] for e in mapped["entries"])


def test_read_refuses_a_file_removed_from_git_listing(documents):
    git(documents, "rm", "--cached", "docs/plan.md")
    (documents / ".gitignore").write_text("docs/plan.md\n")
    with pytest.raises(CodegraspError, match="no longer in the Git file listing"):
        corpus.read(str(documents), "docs/plan.md")


@pytest.mark.parametrize("kwargs", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_map_rejects_bad_bounds(documents, kwargs):
    with pytest.raises(CodegraspError, match="limit"):
        corpus.map(str(documents), **kwargs)


@pytest.mark.parametrize("kwargs", [{"start_line": 0}, {"start_line": 2, "end_line": 1}, {"max_chars": 0}, {"max_chars": 20001}, {"start_line": 1000}])
def test_read_rejects_bad_bounds(documents, kwargs):
    with pytest.raises(CodegraspError):
        corpus.read(str(documents), "README.md", **kwargs)


def test_missing_index_never_starts_a_build(tmp_path):
    repo = small_repo(tmp_path, {"README.md": "# Local\n"})
    for call in (lambda: corpus.map(str(repo)), lambda: corpus.read(str(repo), "README.md")):
        with pytest.raises(CodegraspError, match="no index yet"):
            call()
    assert not (repo / ".codegrasp").exists()


def test_cli_local_index_search_map_read_match_core(tmp_path, capsys, fake_openrouter):
    repo = small_repo(tmp_path, {"docs/guide.md": "# Evidence\nCitations support the answer.\n"})
    assert cli.main(["index", "--repo", str(repo), "--keyword-only", "--json"]) == 0
    capsys.readouterr()
    assert cli.main(["search", "citations", "--repo", str(repo), "--keyword-only", "--profile", "documents", "--path", "docs", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["hits"][0]["path"] == "docs/guide.md"
    assert cli.main(["map", "--repo", str(repo), "--path", "docs", "--limit", "1", "--offset", "0", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == corpus.map(str(repo), "docs", 1, 0)
    assert cli.main(["read", "docs/guide.md", "--repo", str(repo), "--start-line", "2", "--end-line", "2", "--max-chars", "100", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == corpus.read(str(repo), "docs/guide.md", 2, 2, 100)
    assert fake_openrouter.requests == []


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_mcp_map_read_search_and_local_refresh(documents, fake_openrouter):
    expected_map = corpus.map(str(documents), "docs", 1)
    async with Client(server.build_server(str(documents))) as client:
        mapped = await client.call_tool("map", {"prefix": "docs", "limit": 1})
        read = await client.call_tool("read", {"path": "docs/plan.md", "start_line": 3, "end_line": 4})
        found = await client.call_tool("search", {"question": "Evidence", "keyword_only": True, "profile": "documents", "path_prefix": "docs"})
        refreshed = await client.call_tool("index", {"keyword_only": True})
    for result in (mapped, read, found, refreshed):
        assert not result.is_error and result.structured_content is None
        assert len(result.content) == 1 and "\n" not in result.content[0].text
    assert json.loads(mapped.content[0].text) == expected_map
    assert json.loads(read.content[0].text) == corpus.read(str(documents), "docs/plan.md", 3, 4)
    assert json.loads(found.content[0].text)["hits"][0]["path"] == "docs/plan.md"
    assert fake_openrouter.requests == []


@pytest.mark.anyio
async def test_local_first_build_does_not_authorize_mcp_paid_backfill(documents, fake_openrouter):
    assert index.status(str(documents))["last_embedded_at"] is None
    async with Client(server.build_server(str(documents))) as client:
        refused = await client.call_tool("index", {})
        local = await client.call_tool("index", {"keyword_only": True})
    assert refused.is_error and "no completed embedding build" in refused.content[0].text
    assert not local.is_error and fake_openrouter.requests == []
    with pytest.raises(CodegraspError, match="no completed embedding build"):
        index.run(str(documents), refresh_only=True)
    assert fake_openrouter.requests == []


def test_completed_paid_build_authorizes_refresh_and_survives_local_updates(documents, fake_openrouter):
    index.run(str(documents))
    timestamp = index.status(str(documents))["last_embedded_at"]
    assert timestamp
    (documents / "docs/new.md").write_text("# More\n")
    index.run(str(documents), keyword_only=True)
    assert index.status(str(documents))["last_embedded_at"] == timestamp
    index.run(str(documents), refresh_only=True)
    assert index.status(str(documents))["chunks_without_vectors"] == 0


def test_legacy_paid_completion_is_preserved_by_a_local_refresh(documents, fake_openrouter):
    index.run(str(documents))
    conn = store.connect(documents)
    try:
        conn.execute("DELETE FROM meta WHERE key IN ('run_mode', 'last_embedded_at')")
    finally:
        conn.close()
    previous = index.status(str(documents))["last_embedded_at"]
    assert previous
    index.run(str(documents), keyword_only=True)
    assert index.status(str(documents))["last_embedded_at"] == previous
    index.run(str(documents), refresh_only=True)


def test_interrupted_first_embedding_build_does_not_authorize_paid_refresh(documents, fake_openrouter):
    from codegrasp import embed

    def stop(_reply):
        raise embed.CallFailed("test failure")

    fake_openrouter.every = stop
    with pytest.raises(CodegraspError, match="test failure"):
        index.run(str(documents))
    assert index.status(str(documents))["last_embedded_at"] is None
    fake_openrouter.requests.clear()
    with pytest.raises(CodegraspError, match="no completed embedding build"):
        index.run(str(documents), refresh_only=True)
    assert fake_openrouter.requests == []


@pytest.mark.anyio
async def test_mcp_read_refusal_and_first_build_gate(tmp_path):
    repo = small_repo(tmp_path, {"README.md": "# Test\n"})
    async with Client(server.build_server(str(repo))) as client:
        for name, args in (("index", {"keyword_only": True}), ("map", {}), ("read", {"path": "README.md"})):
            result = await client.call_tool(name, args)
            assert result.is_error and "no index yet" in result.content[0].text
    assert not (repo / ".codegrasp").exists()
    index.run(str(repo), keyword_only=True)
    (repo / "README.md").write_text("# Changed\n")
    async with Client(server.build_server(str(repo))) as client:
        result = await client.call_tool("read", {"path": "README.md"})
    assert result.is_error and "changed since indexing" in result.content[0].text
