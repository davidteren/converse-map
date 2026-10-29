import hashlib

import pytest

from codegrasp import CodegraspError, embed, index, search
from test_search import lens, small_repo


def test_keyword_only_search_makes_no_call_even_with_stored_vectors_and_key(tmp_path, fake_openrouter, monkeypatch):
    repo = small_repo(tmp_path, {"notes.md": "# Context\nlocal corpus retrieval\n"})
    index.run(str(repo))
    fake_openrouter.requests.clear()

    def forbidden(*args, **kwargs):
        pytest.fail("a keyword-only search must not create an embedding client")

    monkeypatch.setattr(embed, "Client", forbidden)
    result = search.search(str(repo), "corpus", keyword_only=True, profile="documents")
    assert result["hits"][0]["found_by"] == ["keyword"]
    assert lens(result, "vector")["status"] == "skipped"
    assert result["hits"][0]["source_sha256"] == hashlib.sha256((repo / "notes.md").read_bytes()).hexdigest()
    assert fake_openrouter.requests == []


@pytest.mark.parametrize("keyword_only", [True, False])
def test_path_scope_filters_before_candidate_depth_and_limit(tmp_path, fake_openrouter, monkeypatch, keyword_only):
    repo = small_repo(tmp_path, {"outside/a.md": "# Scope\nneedle needle needle\n",
                               "wanted-extra/a.md": "# Scope\nneedle needle\n",
                               "wanted/b.md": "# Scope\nneedle\n",
                               "wanted/c.md": "# Scope\nneedle\n"})
    index.run(str(repo))
    monkeypatch.setattr(search, "DEPTH", 1)
    result = search.search(str(repo), "needle", limit=1, keyword_only=keyword_only,
                           profile="documents", path_prefix="wanted/")
    assert len(result["hits"]) == 1 and result["hits"][0]["path"].startswith("wanted/")
    result = search.search(str(repo), "needle", keyword_only=keyword_only, path_prefix="wanted/c.md")
    assert [hit["path"] for hit in result["hits"]] == ["wanted/c.md"]
    fake_openrouter.requests.clear()
    assert search.search(str(repo), "needle", path_prefix="absent")["hits"] == []
    assert fake_openrouter.requests == []  # no in-scope vectors means no paid question


@pytest.mark.parametrize("prefix", ["", ".", "..", "../docs", "docs/../other", "/docs", "docs//a",
                                   "./docs", "docs/./a", "docs\\a", "C:/docs", "docs\x00a"])
def test_invalid_prefix_is_rejected_before_a_network_or_index_read(tmp_path, prefix):
    with pytest.raises(CodegraspError, match="path_prefix must be a relative"):
        search.search(str(tmp_path), "needle", path_prefix=prefix)


def test_documents_profile_does_not_penalise_notes_or_tests():
    places = {1: ("docs/plan.md", 1), 2: ("app/refund.rb", 1), 3: ("test/refund_test.rb", 1)}
    ranked = {"keyword": [1, 3, 2], "vector": [1, 3, 2]}
    assert [number for number, _ in search.fuse(ranked, places.__getitem__)] == [2, 1, 3]
    assert [number for number, _ in search.fuse(ranked, places.__getitem__, "documents")] == [1, 3, 2]


def test_unknown_profile_is_an_error(tmp_path):
    with pytest.raises(CodegraspError, match="profile must be"):
        search.search(str(tmp_path), "needle", profile="invented")


def test_partial_vector_lens_reports_missing_embeddings(tmp_path, fake_openrouter):
    repo = small_repo(tmp_path, {"a.md": "# Map\nalpha needle\n"})
    index.run(str(repo))
    (repo / "b.md").write_text("# Map\nbeta needle\n")
    index.run(str(repo), keyword_only=True)
    result = search.search(str(repo), "needle", profile="documents")
    assert "1 chunks have no vectors" in lens(result, "vector")["note"]
    assert {hit["path"] for hit in result["hits"]} == {"a.md", "b.md"}
    assert next(hit for hit in result["hits"] if hit["path"] == "b.md")["found_by"] == ["keyword"]
