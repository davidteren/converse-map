from codegrasp import embed
from test_index import index_json, run_cli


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
