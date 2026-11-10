import builtins
import os
import subprocess
from pathlib import Path

import pytest

from converse_map import MapError, chunk, walk
from conftest import FAKE_SECRET, OUTSIDE_MARKER, SECRET_FILES, git
from test_index import run_cli

README = Path(__file__).parents[1] / "README.md"


def scan_by_path(repo):
    return {entry.path: entry for entry in walk.scan(repo)}


@pytest.fixture
def opened(monkeypatch):
    """Every path the code under test opens: with the built-in open, or with the walk's opener."""
    paths = []
    real_open, real_open_inside = builtins.open, walk._open_inside

    def spy(file, *args, **kwargs):
        paths.append(os.fspath(file))
        return real_open(file, *args, **kwargs)

    def spy_inside(root, path):
        paths.append(path)
        return real_open_inside(root, path)

    monkeypatch.setattr(builtins, "open", spy)
    monkeypatch.setattr(walk, "_open_inside", spy_inside)
    return paths


def test_the_walk_lists_tracked_and_untracked_files_but_not_ignored_ones(sample_repo):
    (sample_repo / "notes").mkdir()
    (sample_repo / "notes/new.md").write_text("# New\n")
    listed = walk.list_files(sample_repo)
    assert "app/models/invoice.rb" in listed
    assert "notes/new.md" in listed
    assert "ignored_dir/x.rb" not in listed
    entry = scan_by_path(sample_repo)["app/models/invoice.rb"]
    assert entry.skip_reason is None and entry.category is None
    assert "class Invoice" in entry.text
    assert len(entry.sha256) == 64


def test_secret_files_are_denied_and_never_opened(sample_repo, opened):
    entries = scan_by_path(sample_repo)
    for name in SECRET_FILES:
        assert entries[name].category == walk.SECRET, name
        assert entries[name].text is None
    assert any(path.endswith("invoice.rb") for path in opened), "the spy saw no reads at all"
    for name in SECRET_FILES:
        assert not any(path.endswith(name) for path in opened), name
    assert not any(FAKE_SECRET in (entry.text or "") for entry in entries.values())


def test_dependency_output_is_denied(sample_repo):
    entry = scan_by_path(sample_repo)["vendor/bundle/ruby/gem.rb"]
    assert entry.category == walk.DEPENDENCY
    assert entry.pattern == "/vendor/"


def test_the_index_folder_never_appears_in_the_listing(sample_repo):
    folder = sample_repo / ".conv-map"
    folder.mkdir()
    (folder / ".gitignore").write_text("*\n")
    (folder / "index.sqlite").write_bytes(b"not listed")
    assert not any(path.startswith(".conv-map/") for path in walk.list_files(sample_repo))
    assert walk.deny_match(".conv-map/index.sqlite") == (".conv-map/", walk.TOOL)
    assert walk.deny_match(".codegrasp/index.sqlite") == (".codegrasp/", walk.TOOL)  # a leftover index under the old name


def test_a_lockfile_is_skipped_not_denied(sample_repo):
    entry = scan_by_path(sample_repo)["Gemfile.lock"]
    assert entry.skip_reason == "lockfile"
    assert entry.category is None


def test_binary_and_non_utf8_files_are_skipped(sample_repo):
    entries = scan_by_path(sample_repo)
    assert entries["app/assets/images/logo.png"].skip_reason == "binary"
    assert entries["docs/legacy_latin1.txt"].skip_reason == "not UTF-8"


def test_a_file_over_the_size_limit_is_skipped(sample_repo, monkeypatch):
    monkeypatch.setattr(walk, "MAX_FILE_BYTES", 100)
    assert scan_by_path(sample_repo)["app/models/invoice.rb"].skip_reason == "too large"


def test_a_symlink_out_of_the_repo_is_skipped_and_its_target_never_read(sample_repo, opened):
    entry = scan_by_path(sample_repo)["app/models/outside_link.rb"]
    assert entry.skip_reason == "not a regular file"
    assert not any(path.endswith("outside.rb") for path in opened)
    assert OUTSIDE_MARKER not in (entry.text or "")


def test_a_tracked_file_deleted_from_the_working_tree_is_not_listed(sample_repo):
    (sample_repo / "lib/comments_only.rb").unlink()
    assert "lib/comments_only.rb" not in walk.list_files(sample_repo)


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read a file with mode 000")
def test_an_unreadable_file_is_skipped_with_its_error(sample_repo):
    locked = sample_repo / "lib/locked.rb"
    locked.write_text("SECRET_SAUCE = 1\n")
    locked.chmod(0)
    try:
        assert scan_by_path(sample_repo)["lib/locked.rb"].skip_reason == "unreadable (PermissionError)"
    finally:
        locked.chmod(0o644)


def test_a_file_deleted_between_the_listing_and_the_read_is_vanished(sample_repo, monkeypatch):
    monkeypatch.setattr(walk, "list_files", lambda root: ["app/models/invoice.rb", "lib/gone.rb"])
    entries = scan_by_path(sample_repo)
    assert entries["lib/gone.rb"].vanished
    assert entries["lib/gone.rb"].skip_reason is None
    assert not entries["app/models/invoice.rb"].vanished


def test_a_folder_that_is_not_a_git_repo_is_bad_use(tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(MapError) as raised:
        walk.repo_root(plain)
    assert raised.value.exit_code == 2
    assert str(plain) in raised.value.message


def test_a_missing_folder_is_bad_use(tmp_path):
    with pytest.raises(MapError) as raised:
        walk.repo_root(tmp_path / "nowhere")
    assert raised.value.exit_code == 2
    assert "no such folder" in raised.value.message


def test_a_missing_git_binary_is_bad_use(tmp_path, monkeypatch):
    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(walk.subprocess, "run", no_git)
    with pytest.raises(MapError) as raised:
        walk.repo_root(tmp_path)
    assert raised.value.exit_code == 2
    assert "git is not installed" in raised.value.message


def test_a_subfolder_resolves_to_the_repo_top_level(sample_repo):
    assert walk.repo_root(sample_repo / "app/models") == sample_repo.resolve()


@pytest.mark.parametrize(
    ("path", "denied"),
    [
        ("a/b/.env", True),
        ("lib/secrets.key", True),
        ("config/secrets.yml", True),
        ("web/node_modules/x/y.js", True),
        ("src/vendor_helpers.rb", False),
        ("public/assets/app.css", True),
        ("lib/public/assets/x.css", False),
        ("app/models/log/entry.rb", False),
        ("app/controllers/vendor/payouts_controller.rb", False),
        ("vendor/bundle/ruby/gem.rb", True),
        ("config/database.yml", True),
        ("lib/engine/config/database.yml", True),
        ("spec/dummy/config/database.yml", True),
        ("apps/api/config/application.yml", True),
        ("deploy/prod.tfvars", True),
        ("keys/gcp-service-account-prod.json", True),
        ("home/.aws/credentials", True),
        ("log/development.log", True),
        ("app/models/invoice.rb", False),
        (".ENV", True),
        ("certs/SERVER.PEM", True),
        ("config/firebaseCredentials.json", True),
        ("deploy/id_ecdsa", True),
        ("deploy/id_dsa", True),
        ("home/.ssh/config", True),
        ("infra/terraform.tfstate.backup", True),
        ("config/application.yml", True),
        ("Vendor/bundle/x.rb", True),
        ("app/models/Invoice.rb", False),
        ("docs/.environment/setup.md", True),  # a folder that matches `.env*` covers what is below it
        ("ios/AuthKey_ABC123.p8", True),
        ("config/secrets.yaml", True),
        ("config/secrets.json", True),
        ("config/\u017fecrets.yml", True),  # a long s: a Mac opens it as `secrets.yml`
        ("deploy/prod.tfvars.json", True),
        ("keys/app-firebase-adminsdk-x1.json", True),
        ("home/.kube/config", True),
        ("home/.dockercfg", True),
        (".kamal/secrets", True),  # Kamal's secrets files may hold passwords
        (".kamal/secrets-common", True),
        (".kamal/SECRETS.staging", True),
        (".kamal/hooks/pre-deploy", False),
        ("apps/web/.kamal/secrets", True),  # an app inside a monorepo
        ("apps/web/.kamal/hooks/pre-deploy", False),
        ("app/models/secrets_finder.rb", False),
    ],
)
def test_the_deny_matcher(path, denied):
    assert (walk.deny_match(path) is not None) is denied


def test_paths_with_spaces_and_non_ascii_letters_come_back_intact(sample_repo):
    (sample_repo / "docs/Plan über.md").write_text("# Plan\n")
    entry = scan_by_path(sample_repo)["docs/Plan über.md"]
    assert entry.text == "# Plan\n"


def test_git_runs_without_the_api_key(sample_repo, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test-sentinel")
    seen = []
    real_run = subprocess.run

    def recording_run(*args, **kwargs):
        seen.append(kwargs.get("env"))
        return real_run(*args, **kwargs)

    monkeypatch.setattr(walk.subprocess, "run", recording_run)
    walk.repo_root(sample_repo)
    walk.list_files(sample_repo)
    assert len(seen) == 2
    for env in seen:
        assert env is not None
        assert "OPENROUTER_API_KEY" not in env
    assert os.environ["OPENROUTER_API_KEY"] == "sk-test-sentinel"


def test_every_deny_pattern_is_listed_in_the_readme():
    table = "\n".join(line for line in README.read_text().splitlines() if line.startswith("| "))
    for pattern, _category in walk.DENY:
        assert f"`{pattern}`" in table, pattern


def test_a_name_that_is_not_utf8_is_skipped_without_a_read(sample_repo):
    entry = next(walk.scan(sample_repo, ["app/caf\udce9.rb"]))
    assert entry.skip_reason == walk.NAME_NOT_UTF8
    assert not entry.vanished  # the walk never looked for the file


def test_a_line_over_the_cap_skips_the_file(sample_repo):
    assert walk.MAX_LINE_CHARS <= chunk.MAX_CHARS  # so no line can make a chunk over the cap
    (sample_repo / "data").mkdir()
    (sample_repo / "data/at_cap.json").write_text("x" * walk.MAX_LINE_CHARS + "\n")
    (sample_repo / "data/over_cap.json").write_text("x" * (walk.MAX_LINE_CHARS + 1) + "\n")
    at_cap = walk.read_file(sample_repo, "data/at_cap.json")
    over_cap = walk.read_file(sample_repo, "data/over_cap.json")
    assert at_cap.skip_reason is None and at_cap.text
    assert over_cap.skip_reason == "line too long" and over_cap.text is None and over_cap.sha256


def test_every_deny_pattern_is_lower_case():
    assert all(pattern == pattern.lower() for pattern, _ in walk.DENY)  # the matcher lowers the path


@pytest.mark.parametrize(
    ("path", "reason"),
    [
        ("app/assets/app.min.js", "minified"),
        ("app/assets/app.min.css", "minified"),
        ("app/assets/app.js.map", "source map"),
        ("app/assets/images/logo.svg", "svg"),
        ("yarn.lock", "lockfile"),
        ("app/assets/app.js", None),
        ("app/assets/images/LOGO.SVG", "svg"),
        ("Gemfile.LOCK", "lockfile"),
    ],
)
def test_the_name_skip_rules(path, reason):
    assert walk.name_skip(path) == reason


def test_a_repo_path_that_is_a_file_is_not_a_folder(sample_repo):
    with pytest.raises(MapError, match="^not a folder: "):
        walk.repo_root(sample_repo / "Gemfile")


def test_git_ignores_repository_variables_from_the_parent(sample_repo, tmp_path, monkeypatch):
    other = Path(__file__).parents[1]  # this project's own checkout
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(other))
    assert walk.repo_root(sample_repo) == sample_repo.resolve()
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(MapError, match="^not a git repository"):
        walk.repo_root(plain)


def plain_git_runs_the_hook(repo, marker):
    """True when this git runs a configured fsmonitor command during `git ls-files`.

    Some git versions never do. Then no test can see the guard, so the test skips instead.
    """
    subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=repo, capture_output=True)
    ran = marker.exists()
    marker.unlink(missing_ok=True)
    return ran


def test_git_never_runs_a_command_the_repo_config_names(sample_repo, tmp_path):
    marker = tmp_path / "fsmonitor-ran"
    git(sample_repo, "config", "core.fsmonitor", f"touch '{marker}' #")  # `#` drops the arguments git adds
    if not plain_git_runs_the_hook(sample_repo, marker):
        pytest.skip("this git never runs the fsmonitor command during ls-files")
    walk.repo_root(sample_repo)
    walk.list_files(sample_repo)
    assert not marker.exists()


def test_a_git_call_that_hangs_stops_with_a_clear_error(sample_repo, monkeypatch):
    def hanging_run(command, **kwargs):
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(walk.subprocess, "run", hanging_run)
    with pytest.raises(MapError, match=f"did not finish in {walk.GIT_TIMEOUT} seconds"):
        walk.repo_root(sample_repo)


def test_a_home_folder_is_never_indexed(sample_repo, monkeypatch):
    monkeypatch.setenv("HOME", str(sample_repo))
    with pytest.raises(MapError, match="is your home folder"):
        walk.repo_root(sample_repo)


def test_a_repo_that_holds_the_home_folder_is_never_indexed(capsys, sample_repo, monkeypatch):
    # A stray `git init` above the home folder makes the home folder part of that repo.
    home = sample_repo / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    code, out, err = run_cli(capsys, "status", "--repo", str(home))
    assert code == 2 and out == ""
    assert err.startswith("conv-map: ") and "holds your home folder" in err


def test_git_says_why_it_cannot_use_a_folder(sample_repo, monkeypatch):
    real_git = walk._git

    def git(args, cwd):
        if args[0] == "rev-parse":
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: detected dubious ownership in repository\n")
        return real_git(args, cwd)

    monkeypatch.setattr(walk, "_git", git)
    with pytest.raises(MapError, match="git cannot use .*detected dubious ownership"):
        walk.repo_root(sample_repo)


def test_a_failed_tracked_check_fails_closed(sample_repo, monkeypatch):
    monkeypatch.setattr(walk, "_git", lambda args, cwd: subprocess.CompletedProcess(args, 128, b"", b"fatal: bad index\n"))
    with pytest.raises(MapError, match="git could not list the files .*fatal: bad index"):
        walk.tracked_name(sample_repo, ".conv-map")


def test_a_folder_swapped_for_a_link_is_not_followed(sample_repo, tmp_path):
    outside = tmp_path / "outside_dir"
    outside.mkdir()
    (outside / "notes.rb").write_text(f'X = "{OUTSIDE_MARKER}"\n')
    (sample_repo / "lib/extra").symlink_to(outside)  # as if `lib/extra/` became a link after the listing
    (sample_repo / "lib/plain").write_text("a file where the listing had a folder\n")
    for path in ("lib/extra/notes.rb", "lib/plain/x.rb", "../outside.rb"):
        entry = walk.read_file(sample_repo, path)
        assert entry.skip_reason == "not a regular file" and entry.text is None, path


def test_a_named_pipe_is_skipped_without_waiting(sample_repo):
    os.mkfifo(sample_repo / "lib/pipe.rb")  # opening it for reading would wait for a writer
    assert walk.read_file(sample_repo, "lib/pipe.rb").skip_reason == "not a regular file"


def test_a_file_that_grows_past_the_limit_while_read_is_skipped(sample_repo, monkeypatch):
    real_fstat = os.fstat
    monkeypatch.setattr(walk, "MAX_FILE_BYTES", 10)
    monkeypatch.setattr(os, "fstat", lambda fd: one_byte(real_fstat(fd)))  # the size check passes
    assert walk.read_file(sample_repo, "app/models/invoice.rb").skip_reason == "too large"


def one_byte(info):
    """A stat result that reports one byte, as a file does before it grows."""
    values = list(info)
    values[6] = 1  # st_size
    return os.stat_result(values)


def test_child_processes_get_no_key_and_no_repo_variable(monkeypatch):
    for name in walk.GIT_REPO_VARS | {"OPENROUTER_API_KEY"}:
        monkeypatch.setenv(name, "x")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "0")
    env = walk.child_env()
    assert not (walk.GIT_REPO_VARS | {"OPENROUTER_API_KEY"}) & env.keys()
    assert env["GIT_CONFIG_COUNT"] == "0"  # the user's own git settings still reach git


def test_a_safe_directory_setting_in_the_environment_still_reaches_git(sample_repo, monkeypatch):
    # This machine's own git config must not answer: a CI runner can allow every folder.
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_TEST_ASSUME_DIFFERENT_OWNER", "1")  # git acts as if another user owns it
    with pytest.raises(MapError) as refused:
        walk.repo_root(sample_repo)
    assert "dubious ownership" in refused.value.message and "safe.directory" not in refused.value.message
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "safe.directory")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "*")
    assert walk.repo_root(sample_repo) == sample_repo.resolve()


def test_a_fsmonitor_command_from_the_environment_never_runs(sample_repo, tmp_path, monkeypatch):
    marker = tmp_path / "fsmonitor-ran"
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.fsmonitor")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", f"touch '{marker}' #")  # `#` drops the arguments git adds
    if not plain_git_runs_the_hook(sample_repo, marker):
        pytest.skip("this git never runs the fsmonitor command during ls-files")
    walk.list_files(sample_repo)
    walk.tracked_name(sample_repo, ".conv-map")
    assert not marker.exists()


def test_a_git_failure_with_no_message_is_not_a_git_repository(tmp_path, monkeypatch):
    monkeypatch.setattr(walk, "_git", lambda args, cwd: subprocess.CompletedProcess(args, 128, b"", b""))
    with pytest.raises(MapError, match="not a git repository"):
        walk.repo_root(tmp_path)


def test_a_symlink_loop_is_no_such_folder(tmp_path):
    loop = tmp_path / "loop"
    loop.symlink_to(loop)
    with pytest.raises(MapError, match="no such folder"):
        walk.repo_root(loop)


def test_no_home_folder_is_not_a_crash(sample_repo, monkeypatch):
    monkeypatch.setattr(walk.os.path, "expanduser", lambda path: path)  # as with no HOME and no passwd entry
    assert walk.repo_root(str(sample_repo)) == sample_repo.resolve()


def test_the_guard_prefers_the_exact_name_and_ignores_other_folders(sample_repo, monkeypatch):
    listing = b".Conv-Map/a\0.conv-map/b\0app/models/invoice.rb\0"
    monkeypatch.setattr(walk, "_git", lambda args, cwd: subprocess.CompletedProcess(args, 0, listing, b""))
    assert walk.tracked_name(sample_repo, ".conv-map") == ".conv-map"  # `git rm` on it untracks the real one
    assert walk.tracked_name(sample_repo, "ignored_dir") is None  # a folder git tracks nothing under


def test_a_submodule_is_skipped_and_leaves_no_open_descriptor(sample_repo):
    git(sample_repo, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},engine_sub")
    (sample_repo / "engine_sub").mkdir()  # a submodule checkout is a folder
    before = len(os.listdir("/dev/fd"))
    for _ in range(3):
        assert scan_by_path(sample_repo)["engine_sub"].skip_reason == "not a regular file"
    assert len(os.listdir("/dev/fd")) == before


def test_an_untracked_nested_repo_is_skipped_not_vanished(sample_repo):
    inner = sample_repo / "inner"
    inner.mkdir()
    (inner / "a.rb").write_text("A = 1\n")
    git(inner, "-c", "init.defaultBranch=main", "init", "-q")
    entry = scan_by_path(sample_repo)["inner/"]  # git lists another repo as one folder entry
    assert entry.skip_reason == "not a regular file" and not entry.vanished


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read any folder")
def test_a_file_below_a_search_only_folder_is_read(sample_repo):
    folder = sample_repo / "app/models"
    folder.chmod(0o111)  # search only: a path lookup works, a folder listing does not
    try:
        assert walk.read_file(sample_repo, "app/models/invoice.rb").text is not None
    finally:
        folder.chmod(0o755)


def test_a_tracked_index_folder_name_in_another_case_is_caught(sample_repo, monkeypatch):
    listing = ".CONV-MAP/index.sqlite\0".encode()  # no such folder on disk, so only the name can tell
    monkeypatch.setattr(walk, "_git", lambda args, cwd: subprocess.CompletedProcess(args, 0, listing, b""))
    assert walk.tracked_name(sample_repo, ".conv-map") == ".CONV-MAP"


def test_excludes_file_names_the_file_git_reads(tmp_path, sample_repo, monkeypatch):
    root = walk.repo_root(sample_repo)
    assert walk.excludes_file(root) is None  # nothing named, and no default file
    default = Path(os.environ["HOME"]) / ".config/git/ignore"
    default.parent.mkdir(parents=True)
    default.write_text("*.tmp\n")
    assert walk.excludes_file(root) == default
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    (tmp_path / "xdg/git").mkdir(parents=True)
    (tmp_path / "xdg/git/ignore").write_text("*.tmp\n")
    assert walk.excludes_file(root) == tmp_path / "xdg/git/ignore"
    git(sample_repo, "config", "core.excludesFile", "my-excludes")  # relative to the repo
    assert walk.excludes_file(root) is None  # named but missing: git reads no global file then
    (sample_repo / "my-excludes").write_text("*.tmp\n")
    assert walk.excludes_file(root) == root / "my-excludes"


def test_a_git_config_git_cannot_read_fails_closed(sample_repo):
    root = walk.repo_root(sample_repo)  # before the bad value, which repo_root would refuse too
    git(sample_repo, "config", "core.excludesFile", "~cg-no-such-user/excludes")  # git cannot expand it
    with pytest.raises(MapError) as raised:
        walk.excludes_file(root)
    assert "git could not read its config" in raised.value.message


def test_ignore_case_reads_git_s_setting(sample_repo):
    root = walk.repo_root(sample_repo)
    for setting, expected in (("true", True), ("false", False)):
        git(sample_repo, "config", "core.ignoreCase", setting)
        assert walk.ignore_case(root) is expected


@pytest.mark.skipif(os.geteuid() == 0, reason="root can search any folder")
def test_an_excludes_file_behind_a_folder_that_cannot_be_searched_is_none(tmp_path, sample_repo):
    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "excludes").write_text("*.tmp\n")
    git(sample_repo, "config", "core.excludesFile", str(locked / "excludes"))
    locked.chmod(0)
    try:
        assert walk.excludes_file(walk.repo_root(sample_repo)) is None
    finally:
        locked.chmod(0o755)


def test_a_tracked_folder_name_with_a_unicode_fold_is_caught(sample_repo, monkeypatch):
    listing = "\u017fecrets/x\0".encode()  # a long s: casefold maps it to `secrets`, lower() does not
    monkeypatch.setattr(walk, "_git", lambda args, cwd: subprocess.CompletedProcess(args, 0, listing, b""))
    assert walk.tracked_name(sample_repo, "secrets") == "\u017fecrets"
