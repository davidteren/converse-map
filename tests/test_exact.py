"""Exact search (F-17): ripgrep finds a literal string, through the lens, the command, and the MCP tool."""

import base64
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from mcp import Client

from converse_map import MapError, exact, server, walk
from converse_map.server import build_server
from conftest import FAKE_SECRET, OUTSIDE_MARKER, git
from test_index import index_json, run_cli, status_json
from test_search import lens, small_repo
from test_server import command_message, tool_message, tool_text

needs_rg = pytest.mark.skipif(shutil.which("rg") is None, reason="ripgrep (rg) not installed")

RATES = 'x = 1\nRATE_PATTERN = "a.b*(c)"\naXbbc\n'  # line 3 matches a.b*(c) as a regex, not as text
RATES_HIT = {
    "path": "lib/rates.rb",
    "start_line": 2,
    "end_line": 2,
    "snippet": 'RATE_PATTERN = "a.b*(c)"',
    "found_by": ["exact"],
    "truncated": False,
}
MATCH = json.dumps(
    {
        "type": "match",
        "data": {
            "path": {"text": "lib/a.rb"},
            "lines": {"text": "x = 1\n"},
            "line_number": 1,
            "absolute_offset": 0,
            "submatches": [{"match": {"text": "x"}, "start": 0, "end": 1}],
        },
    }
)
GLOB_ERROR = "rg: error parsing glob '!{bad': unclosed alternate group\n"
READ_ERROR = "rg: secret.txt: Permission denied (os error 13)\n"


def write_files(repo, files: dict) -> None:
    """Write files into the temporary repo. A bytes value is written as it is."""
    for path, content in files.items():
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content)


def find(repo, text, limit=exact.LIMIT) -> dict:
    return exact.search(str(repo), text, limit)


def fake_rg(
    monkeypatch, tmp_path, out="", err="", code=0, sleep=0.0, list_out="lib/a.rb\0", list_err="", list_code=0, list_sleep=0.0
):
    """A script named rg, first on the PATH. It logs whether it got the key. The file listing prints
    `list_out` and `list_err` and exits `list_code`; the search prints `out` and `err`, then exits `code`."""
    folder = tmp_path / "fake-bin"
    folder.mkdir(exist_ok=True)
    script = folder / "rg"
    script.write_text(
        f"#!{sys.executable}\n"
        "import os, sys, time\n"
        f"with open({str(tmp_path / 'rg-env.log')!r}, 'a') as log:\n"
        "    log.write(os.environ.get('OPENROUTER_API_KEY', 'absent') + '\\n')\n"
        "if '--files' in sys.argv:\n"
        f"    time.sleep({list_sleep})\n"
        f"    sys.stdout.write({list_out!r})\n"
        f"    sys.stderr.write({list_err!r})\n"
        f"    sys.exit({list_code})\n"
        f"time.sleep({sleep})\n"
        f"sys.stdout.write({out!r})\n"
        f"sys.stderr.write({err!r})\n"
        "sys.stdout.flush()\n"
        f"if {code} < 0:\n"
        f"    os.kill(os.getpid(), {-code})  # killed by a signal\n"
        f"sys.exit({code})\n"
    )
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    return script


def no_ripgrep(monkeypatch, tmp_path):
    """A PATH that holds git and no rg."""
    folder = tmp_path / "git-only"
    folder.mkdir()
    (folder / "git").symlink_to(shutil.which("git"))
    monkeypatch.setenv("PATH", str(folder))


def listed_by_ripgrep(root) -> set[str]:
    """The files the lens's own selection arguments let ripgrep search."""
    select, problem = exact._selection(shutil.which("rg"), root, time.monotonic() + 20)
    assert problem is None
    done = subprocess.run([*select, "--files"], cwd=root, stdin=subprocess.DEVNULL, capture_output=True, check=True)
    return {os.fsdecode(line) for line in done.stdout.splitlines()}


def match_line(path: str, line: int = 1) -> str:
    """One ripgrep JSON match line, for a fake ripgrep to print."""
    message = json.loads(MATCH)
    message["data"]["path"] = {"text": path}
    message["data"]["line_number"] = line
    return json.dumps(message) + "\n"


def denied_path(pattern: str) -> str:
    """A path that `pattern` matches: each wildcard becomes a letter, and a folder pattern gets a file below it."""
    core = pattern.removeprefix("**/").strip("/").replace("*", "x")
    return f"{core}/f.txt" if pattern.endswith("/") else core


# The lens


@needs_rg
def test_a_known_string_returns_its_file_and_line(sample_repo):
    write_files(sample_repo, {"lib/rates.rb": RATES})
    assert find(sample_repo, "a.b*(c)") == {"hits": [RATES_HIT], "lenses": [{"name": "exact", "status": "answered"}]}


@needs_rg
def test_the_search_is_case_sensitive(sample_repo):
    write_files(sample_repo, {"lib/rates.rb": RATES})
    assert find(sample_repo, "rate_pattern")["hits"] == []


@needs_rg
def test_a_hidden_file_is_searched(sample_repo):
    write_files(sample_repo, {".rubocop.yml": "NeedleCop: true\n"})
    assert [hit["path"] for hit in find(sample_repo, "NeedleCop")["hits"]] == [".rubocop.yml"]


@needs_rg
def test_text_that_starts_with_a_dash_is_text_not_a_flag(sample_repo):
    write_files(sample_repo, {"lib/flags.rb": "run --flag-like now\n"})
    result = find(sample_repo, "--flag-like")
    assert [(hit["path"], hit["start_line"]) for hit in result["hits"]] == [("lib/flags.rb", 1)]
    assert result["lenses"] == [{"name": "exact", "status": "answered"}]


@needs_rg
def test_no_match_is_an_answer_with_no_hits(sample_repo):
    assert find(sample_repo, "cg-nowhere-in-this-repo") == {"hits": [], "lenses": [{"name": "exact", "status": "answered"}]}


@needs_rg
def test_more_matches_than_the_limit_are_cut_and_the_note_says_so(sample_repo):
    write_files(sample_repo, {"lib/many.rb": "".join(f"MANY_{n} = 1\n" for n in range(1, 31))})
    result = find(sample_repo, "MANY_", 20)
    assert [hit["start_line"] for hit in result["hits"]] == list(range(1, 21))
    note = result["lenses"][0]["note"]
    assert "showing the first 20 matches" in note and "--limit" in note
    result = find(sample_repo, "MANY_", 50)
    assert len(result["hits"]) == 30 and result["lenses"] == [{"name": "exact", "status": "answered"}]
    write_files(sample_repo, {"lib/more.rb": "MANY_ = 1\n" * 201})
    note = find(sample_repo, "MANY_", exact.MAX_LIMIT)["lenses"][0]["note"]
    assert note == "showing the first 200 matches; narrow the text"  # no higher limit to raise to


@needs_rg
def test_hits_come_back_in_path_order_on_every_run(sample_repo):
    write_files(sample_repo, {"lib/b.rb": "ORDER_NEEDLE = 2\n", "lib/a.rb": "ORDER_NEEDLE = 1\n"})
    for _ in range(3):
        assert [hit["path"] for hit in find(sample_repo, "ORDER_NEEDLE")["hits"]] == ["lib/a.rb", "lib/b.rb"]


@needs_rg
def test_a_long_match_keeps_its_whole_text_in_the_window(sample_repo):
    needle = "LONGMATCH" + "z" * 241  # 250 characters
    write_files(sample_repo, {"lib/longmatch.rb": "x" * 4000 + needle + "y" * 1000 + "\n"})
    (hit,) = find(sample_repo, needle)["hits"]
    assert needle in hit["snippet"] and hit["truncated"] is True


@needs_rg
def test_a_cut_one_line_hit_names_its_line(capsys, sample_repo):
    write_files(sample_repo, {"lib/long.rb": "x" * 4000 + "LONG_NEEDLE" + "y" * 989 + "\n"})
    code, out, err = run_cli(capsys, "exact", "LONG_NEEDLE", "--repo", str(sample_repo))
    assert (code, out.splitlines()[-1]) == (0, "(snippet cut; the hit is line 1)")


@needs_rg
def test_a_long_line_is_cut_to_a_window_that_holds_the_match(sample_repo):
    write_files(sample_repo, {"lib/long.rb": "x" * 4000 + "LONG_NEEDLE" + "y" * 989 + "\n"})
    (hit,) = find(sample_repo, "LONG_NEEDLE")["hits"]
    assert len(hit["snippet"]) <= exact.SNIPPET_CHARS and "LONG_NEEDLE" in hit["snippet"]
    assert hit["truncated"] is True


@needs_rg
def test_bytes_that_are_not_utf8_become_replacement_characters(sample_repo):
    write_files(sample_repo, {"lib/latin.rb": b"caf\xe9 LATIN_NEEDLE \xe9\n"})
    (hit,) = find(sample_repo, "LATIN_NEEDLE")["hits"]
    assert hit["snippet"] == "caf\ufffd LATIN_NEEDLE \ufffd"


@needs_rg
def test_secret_files_never_match(sample_repo):
    write_files(sample_repo, {"sub/.env.local": f"TOKEN={FAKE_SECRET}\n", "lib/control.rb": f"# {FAKE_SECRET}\n"})
    result = find(sample_repo, FAKE_SECRET)
    assert [hit["path"] for hit in result["hits"]] == ["lib/control.rb"]  # the search ran, and only this file is allowed
    assert result["lenses"] == [{"name": "exact", "status": "answered"}]


@needs_rg
def test_every_deny_pattern_keeps_its_files_out(sample_repo):
    files = {}
    for pattern, _ in walk.DENY:
        path = denied_path(pattern)
        assert walk.deny_match(path)[0] == pattern  # each file tests its own pattern
        files[path] = files[path.upper()] = f"deny-marker {pattern}\n"
        if pattern.startswith("**/") or "/" not in pattern.rstrip("/"):  # any depth
            files[f"nested/{path}"] = f"deny-marker {pattern}\n"
    files["lib/control.rb"] = "deny-marker control\n"
    write_files(sample_repo, files)
    result = find(sample_repo, "deny-marker", exact.MAX_LIMIT)
    assert [hit["path"] for hit in result["hits"]] == ["lib/control.rb"]
    assert result["lenses"] == [{"name": "exact", "status": "answered"}]
    # The --iglob patterns alone keep these out: no path needed its own exclusion.
    select, _ = exact._selection(shutil.which("rg"), walk.repo_root(sample_repo), time.monotonic() + 20)
    assert [value for flag, value in zip(select, select[1:]) if flag == "--glob"] == ["!.git"]
    assert find(sample_repo, "cg-vendored-marker")["hits"] == []  # the fixture's root vendor/ file


FOLDED = (  # ripgrep's --iglob does not fold a long s or a sharp s; the walk's casefold does
    "config/\u017fecrets.yml",
    ".htpa\u00dfwd",
    ".\u00dfh/key\t",  # ripgrep trims whitespace from the end of a glob unless it is escaped
    "dir [1] {a,b}/\u017fecrets.yml",
    "!x/back\\slash *?/\u017fecrets.yml",
)


@needs_rg
def test_names_that_fold_onto_a_deny_pattern_are_never_opened(sample_repo):
    write_files(sample_repo, {path: "fold-marker\n" for path in FOLDED})
    for path in FOLDED:
        (sample_repo / path).chmod(0)  # opening it would print a read error
    try:
        result = find(sample_repo, "fold-marker")
        listed = listed_by_ripgrep(walk.repo_root(sample_repo))
    finally:
        for path in FOLDED:
            (sample_repo / path).chmod(0o644)
    assert result == {"hits": [], "lenses": [{"name": "exact", "status": "answered"}]}  # no read-error note
    assert not set(FOLDED) & listed


@needs_rg
def test_a_bad_ignore_line_in_a_denied_folder_stays_out_of_the_result(sample_repo):
    # ripgrep would warn about the bad line, and quote it, beside a read error that is real.
    write_files(sample_repo, {".\u00dfh/.gitignore": "TOPSECRET{unclosed\n", "lib/locked.rb": "LOCKED_NEEDLE\n", "lib/a.rb": "LOCKED_NEEDLE\n"})
    (sample_repo / "lib/locked.rb").chmod(0)
    try:
        result = find(sample_repo, "LOCKED_NEEDLE")
    finally:
        (sample_repo / "lib/locked.rb").chmod(0o644)
    assert "TOPSECRET" not in json.dumps(result)
    if os.geteuid() != 0:  # root reads a file with no permissions
        assert [hit["path"] for hit in result["hits"]] == ["lib/a.rb"]
        assert result["lenses"] == [
            {"name": "exact", "status": "answered", "note": "could not read 1 file or folder; first: lib/locked.rb: Permission denied"}
        ]


@needs_rg
def test_files_that_git_s_excludes_file_ignores_never_match(tmp_path, sample_repo):
    # Set in the repo's own config, which ripgrep does not read: git still ignores the folder.
    excludes = tmp_path / "excludes"
    excludes.write_text("private_dir/\n")
    git(sample_repo, "config", "core.excludesFile", str(excludes))
    write_files(sample_repo, {"private_dir/notes.rb": "EXCLUDED_NEEDLE\n", "lib/a.rb": "EXCLUDED_NEEDLE\n"})
    assert "private_dir/notes.rb" not in walk.list_files(walk.repo_root(sample_repo))
    assert [hit["path"] for hit in find(sample_repo, "EXCLUDED_NEEDLE")["hits"]] == ["lib/a.rb"]


@needs_rg
def test_the_repo_s_excludes_file_replaces_the_global_one(tmp_path, sample_repo):
    # git reads only the excludes file the repo's config names; ripgrep on its own would read the global one too.
    home = fake_home()
    (home / "global-excludes").write_text("*.local.rb\n")
    (home / ".gitconfig").write_text(f"[core]\n\texcludesFile = {home / 'global-excludes'}\n")
    (tmp_path / "repo-excludes").write_text("private_dir/\n")
    git(sample_repo, "config", "core.excludesFile", str(tmp_path / "repo-excludes"))
    write_files(sample_repo, {"lib/a.local.rb": "GLOBAL_NEEDLE\n", "private_dir/b.rb": "GLOBAL_NEEDLE\n"})
    assert "lib/a.local.rb" in walk.list_files(walk.repo_root(sample_repo))
    # The repo's file applies, and the global one does not.
    assert [hit["path"] for hit in find(sample_repo, "GLOBAL_NEEDLE")["hits"]] == ["lib/a.local.rb"]


def fake_home() -> Path:
    """The empty home folder that conftest gives every test."""
    return Path(os.environ["HOME"])


@needs_rg
def test_git_s_default_global_ignore_file_applies(sample_repo):
    home = fake_home()  # no core.excludesFile anywhere
    (home / ".config/git").mkdir(parents=True)
    (home / ".config/git/ignore").write_text("*.xdg.rb\n")
    write_files(sample_repo, {"lib/a.xdg.rb": "DEFAULT_NEEDLE\n", "lib/a.rb": "DEFAULT_NEEDLE\n"})
    assert "lib/a.xdg.rb" not in walk.list_files(walk.repo_root(sample_repo))
    assert [hit["path"] for hit in find(sample_repo, "DEFAULT_NEEDLE")["hits"]] == ["lib/a.rb"]


@needs_rg
def test_a_global_config_git_does_not_read_changes_nothing(monkeypatch, tmp_path, sample_repo):
    home = fake_home()
    (home / "global-excludes").write_text("*.local.rb\n")
    (home / ".gitconfig").write_text(f"[core]\n\texcludesFile = {home / 'global-excludes'}\n")
    (tmp_path / "empty.gitconfig").write_text("")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "empty.gitconfig"))  # git reads this, not ~/.gitconfig
    write_files(sample_repo, {"lib/a.local.rb": "GLOBAL_NEEDLE\n"})
    assert "lib/a.local.rb" in walk.list_files(walk.repo_root(sample_repo))
    assert [hit["path"] for hit in find(sample_repo, "GLOBAL_NEEDLE")["hits"]] == ["lib/a.local.rb"]


@needs_rg
def test_nested_repos_and_submodules_are_not_searched(sample_repo):
    # git lists each as one entry. Inside, ripgrep would drop the outer repo's ignore rules.
    (sample_repo / ".gitignore").write_text("ignored_dir/\n*.log\n")
    write_files(sample_repo, {"nested/x.log": "NESTED_NEEDLE\n", "nested/n.rb": "NESTED_NEEDLE\n"})
    git(sample_repo / "nested", "init", "-q")
    write_files(sample_repo, {"vendorsub/s.rb": "NESTED_NEEDLE\n", "lib/a.rb": "NESTED_NEEDLE\n"})
    git(sample_repo, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},vendorsub")
    listed = walk.list_files(walk.repo_root(sample_repo))
    assert "nested/" in listed and "vendorsub" in listed
    assert [hit["path"] for hit in find(sample_repo, "NESTED_NEEDLE")["hits"]] == ["lib/a.rb"]


@needs_rg
def test_a_binary_file_is_not_searched(sample_repo):
    write_files(sample_repo, {"lib/blob.bin": b"\0\0BIN_NEEDLE\n", "lib/note.txt": "BIN_NEEDLE\n"})
    assert [hit["path"] for hit in find(sample_repo, "BIN_NEEDLE")["hits"]] == ["lib/note.txt"]


@needs_rg
@pytest.mark.parametrize(
    ("line", "starts", "ends"),
    [
        ("EDGE_NEEDLE" + "y" * 2000, "EDGE_NEEDLE", "y"),  # a match at the start keeps the start
        ("x" * 2000 + "EDGE_NEEDLE", "x", "EDGE_NEEDLE"),  # a match at the end keeps the end
        ("x" * 100 + "EDGE_NEEDLE" + "N" * 489 + "y" * 100, "EDGE_NEEDLE", "N"),  # a 500-character match keeps its start
    ],
)
def test_the_snippet_window_stays_inside_the_line(sample_repo, line, starts, ends):
    write_files(sample_repo, {"lib/edge.rb": line + "\n"})
    text = "EDGE_NEEDLE" + "N" * 489 if "N" * 489 in line else "EDGE_NEEDLE"
    (hit,) = find(sample_repo, text)["hits"]
    assert len(hit["snippet"]) == exact.SNIPPET_CHARS and hit["truncated"] is True
    assert hit["snippet"].startswith(starts) and hit["snippet"].endswith(ends)


@needs_rg
def test_an_unreadable_folder_that_held_the_only_files_is_named(capsys, tmp_path):
    repo = tmp_path / "locked-repo"
    repo.mkdir()
    git(repo, "-c", "init.defaultBranch=main", "init", "-q")
    write_files(repo, {"locked/a.rb": "LOCKED_NEEDLE\n", ".env": f"TOKEN={FAKE_SECRET}\n"})
    (repo / "locked").chmod(0)
    try:
        result = find(repo, "LOCKED_NEEDLE")
        code, out, err = run_cli(capsys, "exact", "LOCKED_NEEDLE", "--repo", str(repo))
    finally:
        (repo / "locked").chmod(0o755)
    if os.geteuid() == 0:  # root reads a folder with no permissions
        return
    assert result == {
        "hits": [],
        "lenses": [{"name": "exact", "status": "answered", "note": "could not read 1 file or folder; first: locked: Permission denied"}],
    }
    assert (code, out) == (0, "exact: could not read 1 file or folder; first: locked: Permission denied\nno hits\n")


@needs_rg
def test_a_git_file_is_not_searched(tmp_path):
    # A worktree or a submodule has a `.git` file that names a local path. The deny list covers only a `.git/` folder.
    repo = tmp_path / "work"
    subprocess.run(["git", "init", "-q", f"--separate-git-dir={tmp_path / 'git-dir'}", str(repo)], check=True)
    write_files(repo, {"lib/a.rb": "gitdir: control\n"})
    assert (repo / ".git").is_file()
    assert [hit["path"] for hit in find(repo, "gitdir:")["hits"]] == ["lib/a.rb"]


@needs_rg
def test_a_ripgrep_config_file_changes_nothing(monkeypatch, tmp_path, sample_repo):
    config = tmp_path / "ripgreprc"
    config.write_text("--ignore-case\n--follow\n")
    monkeypatch.setenv("RIPGREP_CONFIG_PATH", str(config))
    write_files(sample_repo, {"lib/rates.rb": RATES})
    assert find(sample_repo, "rate_pattern")["hits"] == []
    assert find(sample_repo, OUTSIDE_MARKER)["hits"] == []  # --follow would read the linked file outside the repo


@needs_rg
def test_a_carriage_return_is_not_part_of_the_snippet(sample_repo):
    write_files(sample_repo, {"lib/crlf.rb": b"CRLF_NEEDLE here\r\nnext\r\n"})
    assert [hit["snippet"] for hit in find(sample_repo, "CRLF_NEEDLE")["hits"]] == ["CRLF_NEEDLE here"]


@needs_rg
def test_the_snippet_window_counts_characters_not_bytes(sample_repo):
    write_files(sample_repo, {"lib/mb.rb": "\u00e9" * 1000 + "MBNEEDLE" + "y" * 3000 + "\n"})
    (hit,) = find(sample_repo, "MBNEEDLE")["hits"]
    assert "MBNEEDLE" in hit["snippet"] and len(hit["snippet"]) <= exact.SNIPPET_CHARS


@needs_rg
def test_a_vendor_folder_below_the_root_is_still_searched(sample_repo):
    write_files(sample_repo, {"app/controllers/vendor/pay.rb": 'PAY = "cg-vendored-marker"\n'})
    assert [hit["path"] for hit in find(sample_repo, "cg-vendored-marker")["hits"]] == ["app/controllers/vendor/pay.rb"]


@needs_rg
def test_git_internals_the_index_folder_gitignored_files_and_links_never_match(sample_repo):
    write_files(sample_repo, {".conv-map/notes.txt": "conv-map-folder-marker\n"})
    assert find(sample_repo, "repositoryformatversion")["hits"] == []  # only in .git/config
    assert find(sample_repo, "conv-map-folder-marker")["hits"] == []
    assert find(sample_repo, "IGNORED = true")["hits"] == []  # only in ignored_dir/, which .gitignore ignores
    assert find(sample_repo, OUTSIDE_MARKER)["hits"] == []  # only behind a link to a file outside the repo


@needs_rg
def test_ripgrep_searches_the_files_the_walk_lists(sample_repo):
    write_files(sample_repo, {"ignored_dir/forced.rb": "FORCED = true\n", ".ignore": "app/\n", ".rgignore": "docs/\n"})
    git(sample_repo, "add", "-f", "ignored_dir/forced.rb")
    for name in (".gitignore", ".ignore", ".rgignore"):  # git reads no ignore file above the repo, and nor does ripgrep
        (sample_repo.parent / name).write_text("*\n")
    root = walk.repo_root(sample_repo)
    # The walk reads no link, and ripgrep follows none.
    walked = {path for path in walk.list_files(root) if walk.deny_match(path) is None and not (root / path).is_symlink()}
    listed = listed_by_ripgrep(root)
    # The one gap: git lists a tracked file that .gitignore matches, and ripgrep skips it.
    assert walked - listed == {"ignored_dir/forced.rb"}
    assert listed - walked == set()
    # The index skips these, and ripgrep still lists them. It skips the binary one's content.
    assert {"app/assets/images/logo.png", "docs/legacy_latin1.txt", "Gemfile.lock"} <= listed


@needs_rg
def test_a_piped_stdin_is_not_searched(sample_repo):
    # With no path, ripgrep searches a piped stdin, such as the MCP server's protocol channel.
    write_files(sample_repo, {"lib/rates.rb": RATES})
    done = subprocess.run(
        [sys.executable, "-m", "converse_map", "exact", "a.b*(c)", "--repo", str(sample_repo), "--json"],
        input=b"a.b*(c) on stdin\n",
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["hits"] == [RATES_HIT]


def test_ripgrep_never_receives_the_key(monkeypatch, tmp_path, sample_repo):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test-sentinel")
    fake_rg(monkeypatch, tmp_path, code=1)
    find(sample_repo, "x")
    calls = (tmp_path / "rg-env.log").read_text().splitlines()
    assert calls and set(calls) == {"absent"}


def test_the_listing_and_the_search_share_one_time_budget(monkeypatch, tmp_path, sample_repo):
    monkeypatch.setattr(exact, "TIMEOUT", 3)
    fake_rg(monkeypatch, tmp_path, out=MATCH + "\n", list_sleep=2, sleep=2)  # each alone fits; both do not
    assert find(sample_repo, "x")["lenses"][0]["status"] == "timeout"


def test_a_failed_lens_keeps_only_the_first_hits_up_to_the_limit(monkeypatch, tmp_path, sample_repo):
    out = match_line("lib/a.rb", 1) + match_line("lib/a.rb", 2) + match_line("lib/b.rb", 1)
    fake_rg(monkeypatch, tmp_path, out=out, err=GLOB_ERROR, code=2)
    result = find(sample_repo, "x", 1)
    assert [(hit["path"], hit["start_line"]) for hit in result["hits"]] == [("lib/a.rb", 1)]
    assert result["lenses"][0]["status"] == "failed"


def test_a_failed_file_listing_fails_the_lens_before_the_search(monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, out=MATCH + "\n", list_err=GLOB_ERROR, list_code=2)
    assert find(sample_repo, "x") == {"hits": [], "lenses": [{"name": "exact", "status": "failed", "reason": GLOB_ERROR.strip()}]}
    assert (tmp_path / "rg-env.log").read_text().splitlines() == ["absent"]  # only the listing ran


def test_a_hit_in_a_denied_file_is_dropped_before_the_cut(monkeypatch, tmp_path, sample_repo):
    out = match_line(".env") + match_line("config/\u017fecrets.yml") + match_line("lib/a.rb")
    fake_rg(monkeypatch, tmp_path, out=out)
    result = find(sample_repo, "x", 1)
    assert [hit["path"] for hit in result["hits"]] == ["lib/a.rb"]
    assert result["lenses"] == [{"name": "exact", "status": "answered"}]  # no limit note: the denied hits do not count


def test_hits_are_sorted_by_path_then_line(monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, out=match_line("lib/b.rb", 2) + match_line("lib/b.rb", 1) + match_line("lib/a.rb", 5))
    hits = find(sample_repo, "x")["hits"]
    assert [(hit["path"], hit["start_line"]) for hit in hits] == [("lib/a.rb", 5), ("lib/b.rb", 1), ("lib/b.rb", 2)]


def test_two_notes_join_and_count_every_unreadable_file(monkeypatch, tmp_path, sample_repo):
    second = "rg: ./locked: Permission denied (os error 13)\n"  # a folder ripgrep could not read
    fake_rg(monkeypatch, tmp_path, out=match_line("lib/a.rb", 1) + match_line("lib/a.rb", 2), err=READ_ERROR + second, code=2)
    assert find(sample_repo, "x", 1)["lenses"] == [{
        "name": "exact",
        "status": "answered",
        "note": "showing the first match; narrow the text or raise --limit; could not read 2 files or folders; first: locked: Permission denied",
    }]


def test_a_glob_error_fails_the_lens(monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, err=GLOB_ERROR, code=2)
    result = find(sample_repo, "x")
    assert result["hits"] == []
    assert result["lenses"][0]["status"] == "failed" and "error parsing glob" in result["lenses"][0]["reason"]


def test_a_file_ripgrep_cannot_read_keeps_the_hits_and_says_so(monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, out=MATCH + "\n", err=READ_ERROR, code=2)
    result = find(sample_repo, "x")
    assert [hit["path"] for hit in result["hits"]] == ["lib/a.rb"]
    assert result["lenses"] == [
        {"name": "exact", "status": "answered", "note": "could not read 1 file or folder; first: secret.txt: Permission denied"}
    ]


def test_a_read_error_beside_another_error_still_fails_and_keeps_the_hits(monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, out=MATCH + "\n", err=READ_ERROR + GLOB_ERROR, code=2)
    result = find(sample_repo, "x")
    assert [hit["path"] for hit in result["hits"]] == ["lib/a.rb"]
    assert result["lenses"] == [{"name": "exact", "status": "failed", "reason": GLOB_ERROR.strip()}]


def test_a_slow_ripgrep_times_out(monkeypatch, tmp_path, sample_repo):
    monkeypatch.setattr(exact, "TIMEOUT", 2)  # room for the fake's file listing, which starts Python, on a busy machine
    fake_rg(monkeypatch, tmp_path, sleep=30)
    result = find(sample_repo, "x")
    assert result == {
        "hits": [],
        "lenses": [{"name": "exact", "status": "timeout", "reason": "ripgrep did not finish in 2 seconds; narrow the text"}],
    }


def test_a_slow_file_listing_times_out_without_blaming_the_text(monkeypatch, tmp_path, sample_repo):
    monkeypatch.setattr(exact, "TIMEOUT", 0.5)
    fake_rg(monkeypatch, tmp_path, list_sleep=5)
    assert find(sample_repo, "x")["lenses"] == [
        {"name": "exact", "status": "timeout", "reason": LISTING_TIMEOUT.format(0.5)}
    ]


LISTING_TIMEOUT = "exact search could not list and check the repo's files in {} seconds; narrowing the text will not help"


def test_a_slow_deny_check_stops_at_the_deadline_without_blaming_the_text(monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, out=MATCH + "\n", list_out="lib/a.rb\0lib/b.rb\0lib/c.rb\0")
    real = walk.deny_match
    checked = []

    def slow(path):
        checked.append(path)
        monkeypatch.setattr(exact.time, "monotonic", lambda: float("inf"))  # this check used up the time
        return real(path)

    monkeypatch.setattr(walk, "deny_match", slow)
    assert find(sample_repo, "x")["lenses"] == [
        {"name": "exact", "status": "timeout", "reason": LISTING_TIMEOUT.format(exact.TIMEOUT)}
    ]
    assert checked == ["lib/a.rb"]  # the loop stopped at the deadline, and the search never ran


@needs_rg
@pytest.mark.parametrize("files", [{}, {".env": f"TOKEN={FAKE_SECRET}\n"}])
def test_a_repo_with_nothing_to_search_is_an_empty_answer(capsys, tmp_path, files):
    repo = tmp_path / "bare"
    repo.mkdir()
    git(repo, "-c", "init.defaultBranch=main", "init", "-q")
    write_files(repo, files)
    assert find(repo, "TOKEN") == {"hits": [], "lenses": [{"name": "exact", "status": "answered"}]}
    assert run_cli(capsys, "exact", "TOKEN", "--repo", str(repo)) == (0, "no hits\n", "")


@needs_rg
def test_ignore_rules_follow_git_s_letter_case_setting(sample_repo):
    # git sets core.ignoreCase on macOS, and then a rule matches any letter case.
    (sample_repo / ".gitignore").write_text("ignored_dir/\n*.private\n")
    write_files(sample_repo, {"lib/notes.PRIVATE": "CASE_NEEDLE\n", "lib/a.rb": "CASE_NEEDLE\n"})
    root = walk.repo_root(sample_repo)
    for setting, private_listed in (("true", False), ("false", True)):
        git(sample_repo, "config", "core.ignoreCase", setting)
        assert ("lib/notes.PRIVATE" in walk.list_files(root)) is private_listed
        hits = [hit["path"] for hit in find(sample_repo, "CASE_NEEDLE")["hits"]]
        assert hits == (["lib/a.rb", "lib/notes.PRIVATE"] if private_listed else ["lib/a.rb"])


@pytest.mark.parametrize(
    ("out", "code", "reason"),
    [
        ("not json\n", 0, "ripgrep printed output that is not its JSON lines"),
        ("", 3, "ripgrep exited with code 3"),
        (MATCH + "\n", -9, "ripgrep exited with code -9"),  # killed: its output is not trusted, even when it parses
        ('{"type": "match"}\n', 0, "ripgrep printed output that is not its JSON lines"),
    ],
)
def test_output_or_an_exit_code_that_ripgrep_does_not_give_fails_the_lens(
    monkeypatch, tmp_path, sample_repo, out, code, reason
):
    fake_rg(monkeypatch, tmp_path, out=out, code=code)
    assert find(sample_repo, "x") == {"hits": [], "lenses": [{"name": "exact", "status": "failed", "reason": reason}]}


def test_a_path_that_is_not_utf8_is_decoded_with_replacement_characters(monkeypatch, tmp_path, sample_repo):
    message = json.loads(MATCH)
    message["data"]["path"] = {"bytes": base64.b64encode(b"lib/caf\xe9.rb").decode()}
    fake_rg(monkeypatch, tmp_path, out=json.dumps(message) + "\n")
    assert [hit["path"] for hit in find(sample_repo, "x")["hits"]] == ["lib/caf\ufffd.rb"]


def test_without_ripgrep_the_lens_cannot_run(monkeypatch, tmp_path, sample_repo):
    no_ripgrep(monkeypatch, tmp_path)
    with pytest.raises(MapError) as raised:
        find(sample_repo, "x")
    assert raised.value.exit_code == 2 and raised.value.message == exact.NO_RIPGREP and "ripgrep" in exact.NO_RIPGREP


@pytest.mark.parametrize(
    ("text", "limit", "words"),
    [
        ("", 20, "the text is empty"),
        ("a\nb", 20, "line break"),
        ("a\rb", 20, "line break"),
        ("a\0b", 20, "NUL byte"),
        ("a\ud800b", 20, "not valid Unicode"),  # a lone surrogate, which an MCP client can send
        ("a\udc80b", 20, "not valid Unicode"),  # a low one, which os.fsencode would let through
        ("x", 0, "from 1 to 200, not 0"),
        ("x", 201, "from 1 to 200, not 201"),
    ],
)
def test_bad_input_is_bad_use(sample_repo, text, limit, words):
    with pytest.raises(MapError) as raised:
        find(sample_repo, text, limit)
    assert raised.value.exit_code == 2 and words in raised.value.message


# The command and the status entry


@needs_rg
def test_the_command_prints_one_json_object(capsys, sample_repo):
    write_files(sample_repo, {"lib/rates.rb": RATES})
    code, out, err = run_cli(capsys, "exact", "a.b*(c)", "--repo", str(sample_repo), "--json")
    assert code == 0, err
    assert json.loads(out) == {"hits": [RATES_HIT], "lenses": [{"name": "exact", "status": "answered"}]}


@needs_rg
def test_the_text_prints_the_place_then_the_line(capsys, sample_repo):
    write_files(sample_repo, {"lib/rates.rb": RATES})
    assert run_cli(capsys, "exact", "a.b*(c)", "--repo", str(sample_repo)) == (0, 'lib/rates.rb:2\n  RATE_PATTERN = "a.b*(c)"\n', "")


@needs_rg
def test_the_text_prints_the_limit_note_first(capsys, sample_repo):
    write_files(sample_repo, {"lib/many.rb": "".join(f"MANY_{n} = 1\n" for n in range(1, 31))})
    code, out, err = run_cli(capsys, "exact", "MANY_", "--repo", str(sample_repo), "--limit", "20")
    lines = out.splitlines()
    assert code == 0
    assert lines[0] == "exact: showing the first 20 matches; narrow the text or raise --limit"
    assert sum(line.startswith("lib/many.rb:") for line in lines) == 20


@needs_rg
def test_no_match_prints_no_hits(capsys, sample_repo):
    assert run_cli(capsys, "exact", "cg-nowhere-in-this-repo", "--repo", str(sample_repo)) == (0, "no hits\n", "")


def test_a_partial_answer_exits_0_with_the_note_first(capsys, monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, out=MATCH + "\n", err=READ_ERROR, code=2)
    code, out, err = run_cli(capsys, "exact", "x", "--repo", str(sample_repo))
    assert code == 0
    assert out.splitlines()[:2] == ["exact: could not read 1 file or folder; first: secret.txt: Permission denied", "lib/a.rb:1"]


@needs_rg
def test_the_command_needs_no_index_and_no_key_and_writes_nothing(capsys, sample_repo):
    write_files(sample_repo, {"lib/rates.rb": RATES})
    assert "OPENROUTER_API_KEY" not in os.environ
    code, out, err = run_cli(capsys, "exact", "a.b*(c)", "--repo", str(sample_repo), "--json")
    assert code == 0 and json.loads(out)["hits"] == [RATES_HIT]
    assert not (sample_repo / ".conv-map").exists()


def test_without_ripgrep_the_command_exits_2_and_names_it(capsys, monkeypatch, tmp_path, sample_repo):
    no_ripgrep(monkeypatch, tmp_path)
    assert run_cli(capsys, "exact", "x", "--repo", str(sample_repo)) == (2, "", f"conv-map: {exact.NO_RIPGREP}\n")


def test_a_failed_lens_exits_1_and_prints_the_reason_first(capsys, monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, out=MATCH + "\n", err=GLOB_ERROR, code=2)
    code, out, err = run_cli(capsys, "exact", "x", "--repo", str(sample_repo))
    assert code == 1
    assert out.splitlines()[:2] == [f"exact failed: {GLOB_ERROR.strip()}", "lib/a.rb:1"]


def test_a_timeout_exits_1(capsys, monkeypatch, tmp_path, sample_repo):
    monkeypatch.setattr(exact, "TIMEOUT", 0.5)
    fake_rg(monkeypatch, tmp_path, sleep=5)
    code, out, err = run_cli(capsys, "exact", "x", "--repo", str(sample_repo), "--json")
    assert code == 1 and lens(json.loads(out), "exact")["status"] == "timeout"


def test_a_folder_outside_a_repo_exits_2(capsys, tmp_path):
    code, out, err = run_cli(capsys, "exact", "x", "--repo", str(tmp_path))
    assert (code, out) == (2, "") and f"not a git repository: {os.path.realpath(tmp_path)}" in err


@pytest.mark.parametrize(("args", "words"), [(("",), "the text is empty"), (("x", "--limit", "500"), "from 1 to 200")])
def test_bad_input_exits_2(capsys, sample_repo, args, words):
    code, out, err = run_cli(capsys, "exact", *args, "--repo", str(sample_repo))
    assert (code, out) == (2, "") and words in err


def test_ripgrep_found_through_a_relative_path_entry_still_runs(monkeypatch, tmp_path, sample_repo):
    script = fake_rg(monkeypatch, tmp_path, out=MATCH + "\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", f"fake-bin{os.pathsep}{os.environ['PATH']}")
    command = exact.ripgrep_status()["command"]
    assert os.path.isabs(command) and os.path.samefile(command, script)
    assert [hit["path"] for hit in find(sample_repo, "x")["hits"]] == ["lib/a.rb"]  # run from inside the repo


@needs_rg
def test_text_after_a_double_dash_starts_with_a_dash(capsys, sample_repo):
    write_files(sample_repo, {"lib/flags.rb": "run --flag-like now\n"})
    code, out, err = run_cli(capsys, "exact", "--repo", str(sample_repo), "--", "--flag-like")
    assert (code, out.splitlines()[0]) == (0, "lib/flags.rb:1")


def test_status_names_ripgrep_and_never_runs_it(capsys, monkeypatch, tmp_path, sample_repo):
    script = fake_rg(monkeypatch, tmp_path)
    assert lens(status_json(capsys, sample_repo), "exact") == {"name": "exact", "available": True, "command": str(script)}
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert code == 0 and f"lens exact: available, {script}\n" in out
    assert not (tmp_path / "rg-env.log").exists()


def test_status_without_ripgrep_says_the_lens_is_unavailable(capsys, monkeypatch, tmp_path, sample_repo):
    no_ripgrep(monkeypatch, tmp_path)
    assert lens(status_json(capsys, sample_repo), "exact") == {"name": "exact", "available": False, "reason": exact.NO_RIPGREP}
    code, out, err = run_cli(capsys, "status", "--repo", str(sample_repo))
    assert code == 0 and f"lens exact: unavailable, {exact.NO_RIPGREP}\n" in out


# The MCP tool


@pytest.mark.anyio
@needs_rg
async def test_the_tool_matches_the_command_with_no_index(capsys, sample_repo):
    write_files(sample_repo, {"lib/rates.rb": RATES})
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("exact", {"text": "a.b*(c)"})
    assert result.is_error is False
    text = tool_text(result)  # also checks structured content is the same object
    command = json.loads(run_cli(capsys, "exact", "a.b*(c)", "--repo", str(sample_repo), "--json")[1])
    assert json.loads(text) == command and command["hits"] == [RATES_HIT]
    assert "\n" not in text
    assert not (sample_repo / ".conv-map").exists()


@pytest.mark.anyio
async def test_without_ripgrep_the_tool_error_matches_the_command(capsys, monkeypatch, tmp_path, sample_repo):
    no_ripgrep(monkeypatch, tmp_path)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("exact", {"text": "x"})
        status = await client.call_tool("status", {})
    assert result.is_error is True
    assert tool_message(result, "exact") == command_message(capsys, "exact", "x", "--repo", str(sample_repo))
    assert "ripgrep" in tool_message(result, "exact")
    assert status.is_error is False and lens(json.loads(tool_text(status)), "exact")["available"] is False


@pytest.mark.anyio
async def test_a_failed_lens_is_an_error_that_keeps_the_result(monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, err=GLOB_ERROR, code=2)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("exact", {"text": "x"})
    assert result.is_error is True
    parsed = json.loads(tool_text(result))
    assert parsed["lenses"] == [{"name": "exact", "status": "failed", "reason": GLOB_ERROR.strip()}]
    assert parsed["message"] == "no lens answered" and parsed["next"] == server.NEXT_NO_LENS


@pytest.mark.anyio
async def test_a_partial_answer_is_a_normal_result(monkeypatch, tmp_path, sample_repo):
    fake_rg(monkeypatch, tmp_path, out=MATCH + "\n", err=READ_ERROR, code=2)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("exact", {"text": "x"})
    parsed = json.loads(tool_text(result))
    assert result.is_error is False
    assert [hit["path"] for hit in parsed["hits"]] == ["lib/a.rb"] and "could not read 1 file or folder" in parsed["lenses"][0]["note"]


@pytest.mark.anyio
@needs_rg
async def test_one_session_answers_a_meaning_question_and_an_exact_string(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    async with Client(build_server(str(sample_repo))) as client:
        meaning = await client.call_tool("search", {"question": "sum of the line amounts"})
        exact_hits = await client.call_tool("exact", {"text": "lines.sum(&:amount)"})
    assert meaning.is_error is False and json.loads(tool_text(meaning))["hits"]
    assert exact_hits.is_error is False
    assert [hit["path"] for hit in json.loads(tool_text(exact_hits))["hits"]] == ["app/models/invoice.rb"]


@pytest.mark.anyio
async def test_a_limit_outside_the_range_matches_the_command(capsys, sample_repo):
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("exact", {"text": "x", "limit": 0})
    assert result.is_error is True
    assert tool_message(result, "exact") == command_message(capsys, "exact", "x", "--repo", str(sample_repo), "--limit", "0")
    assert json.loads(tool_text(result))["next"] == server.NEXT_EXACT_LIMIT


@pytest.mark.anyio
@needs_rg
async def test_the_tool_searches_the_repo_a_call_names(sample_repo, tmp_path):
    other = small_repo(tmp_path, {"lib/rates.rb": RATES})
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("exact", {"text": "a.b*(c)", "repo": str(other)})
        empty = await client.call_tool("exact", {"text": ""})
    assert result.is_error is False
    assert json.loads(tool_text(result))["hits"] == [RATES_HIT]
    assert json.loads(tool_text(empty))["next"] == server.NEXT_TEXT


@pytest.mark.anyio
async def test_the_tool_list_states_what_exact_does(sample_repo):
    async with Client(build_server(str(sample_repo))) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    tool = tools["exact"]
    assert tool.output_schema is None
    assert set(tool.input_schema["properties"]) == {"text", "limit", "repo"}
    assert tool.annotations.read_only_hint is True
    assert tool.annotations.destructive_hint is False
    assert tool.annotations.idempotent_hint is True
    assert tool.annotations.open_world_hint is False
    assert "defaults to 20" in tool.description and "1 to 200" in tool.description and "one line" in tool.description
    assert "literal, case-sensitive" in tool.description and "deny list" in tool.description
