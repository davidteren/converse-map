"""Local builds and later paid backfill use the same safe incremental index."""

import sqlite3

import pytest

from codegrasp import embed, index, search, store
from conftest import failing, http_error
from test_search import small_repo


def stored(repo):
    with sqlite3.connect(store.db_path(repo)) as conn:
        return conn.execute("SELECT id, path, text, vector FROM chunks ORDER BY id").fetchall()


@pytest.mark.parametrize("has_key", [False, True])
def test_keyword_only_build_never_constructs_a_client(tmp_path, monkeypatch, has_key):
    repo = small_repo(tmp_path, {"docs/a.md": "# Plan\nA local context map.\n"})
    if has_key:
        monkeypatch.setenv(embed.KEY, "unused-test-key")

    def forbidden(*args, **kwargs):
        pytest.fail("a keyword-only build must not construct an embedding client")

    monkeypatch.setattr(embed, "Client", forbidden)
    first = index.run(str(repo), keyword_only=True)
    assert first["mode"] == "keyword_only"
    assert first["chunks_embedded"] == first["tokens"] == first["cost_usd"] == 0
    assert first["chunks"]["total"] > 0
    before = stored(repo)
    assert all(row[3] is None for row in before)
    second = index.run(str(repo), keyword_only=True)
    assert second["chunks"]["written"] == 0 and stored(repo) == before
    report = index.status(str(repo))
    assert report["state"] == "ready"
    assert report["model"] is None and report["dimensions"] is None
    assert report["chunks_embedded"] == 0
    assert report["chunks_without_vectors"] == report["chunks"]
    assert report["lenses"][1] == {"name": "vector", "available": False, "reason": index.NO_VECTORS}
    assert search.search(str(repo), "local context")["hits"]
    rebuilt = index.run(str(repo), rebuild=True, keyword_only=True)
    assert rebuilt["chunks_embedded"] == rebuilt["cost_usd"] == 0
    assert rebuilt["chunks"]["written"] == first["chunks"]["total"]


def test_keyword_refresh_keeps_unchanged_vectors_and_removes_stale_text(tmp_path, fake_openrouter):
    repo = small_repo(tmp_path, {"a.md": "# Alpha\noldmarker\n", "b.md": "# Beta\nkeepmarker\n",
                               "c.md": "# Gamma\ndeletemarker\n"})
    index.run(str(repo))
    before = [row for row in stored(repo) if row[1] == "b.md"]
    fake_openrouter.requests.clear()
    (repo / "a.md").write_text("# Alpha\nnewmarker\n")
    (repo / "c.md").unlink()
    report = index.run(str(repo), keyword_only=True)
    assert report["files"]["changed"] == 1 and report["files"]["removed"] == 1
    assert fake_openrouter.requests == []
    rows = stored(repo)
    assert [row for row in rows if row[1] == "b.md"] == before
    assert [row[3] for row in rows if row[1] == "a.md"] == [None]
    assert not search.search(str(repo), "oldmarker deletemarker", keyword_only=True)["hits"]
    status = index.status(str(repo))
    assert status["chunks_embedded"] == 1 and status["chunks_without_vectors"] == 1
    assert "1 chunks have no vectors" in status["lenses"][1]["note"]


def test_hybrid_backfill_resumes_only_missing_files_after_a_partial_failure(tmp_path, fake_openrouter, monkeypatch):
    repo = small_repo(tmp_path, {"a.md": "# Alpha\nalpha text\n", "b.md": "# Beta\nbeta text\n"})
    first = index.run(str(repo), keyword_only=True)
    monkeypatch.setattr(embed, "BATCH", 1)
    fake_openrouter.on[2] = failing(lambda: http_error(401, "denied"))
    with pytest.raises(embed.KeyRejected):
        index.run(str(repo))
    rows = stored(repo)
    assert len([row for row in rows if row[3] is not None]) == 1
    kept = [row for row in rows if row[3] is not None]
    assert len(search.search(str(repo), "alpha beta", keyword_only=True)["hits"]) == 2
    fake_openrouter.on.clear()
    fake_openrouter.requests.clear()
    report = index.run(str(repo))
    assert report["files"]["backfilled"] == 1
    assert report["files"]["unchanged"] == 1 and report["files"]["changed"] == 0
    assert report["chunks_embedded"] == 1
    assert [row for row in stored(repo) if row[1] == kept[0][1]] == kept
    assert all(row[3] is not None for row in stored(repo))
    assert index.status(str(repo))["chunks_embedded"] == first["chunks"]["total"]
    assert len(fake_openrouter.requests) == 1
