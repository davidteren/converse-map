import json
import os
import shutil
import sqlite3
import sys

import pytest

from converse_map import cli, doctor, index, store
from conftest import FAKE_SECRET

REAL_GIT, REAL_RG = shutil.which("git"), shutil.which("rg")


@pytest.fixture
def bin_dir(tmp_path, monkeypatch):
    """A PATH with only git and ripgrep, so no real client or `conv-map` on this machine shows up."""
    folder = tmp_path / "bin"
    folder.mkdir()
    for name, real in (("git", REAL_GIT), ("rg", REAL_RG)):
        if real:
            (folder / name).symlink_to(real)
    monkeypatch.setenv("PATH", str(folder))
    return folder


def fake_program(folder, name):
    path = folder / name
    path.write_text(f"#!{sys.executable}\n")
    path.chmod(0o755)
    return path


def run(capsys, *args):
    code = cli.main(["doctor", *args])
    out = capsys.readouterr()
    return code, out.out, out.err


def checks(text):
    return {check["name"]: check for check in json.loads(text)["checks"]}


needs_rg = pytest.mark.skipif(REAL_RG is None, reason="ripgrep is not installed")


@needs_rg
def test_doctor_passes_with_every_tool_and_a_key(bin_dir, sample_repo, monkeypatch, capsys):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    code, out, _ = run(capsys, "--repo", str(sample_repo))
    assert code == 0
    for label in ("sqlite: ok", "git: ok", "ripgrep: ok", "key: ok"):
        assert label in out
    assert "index: missing" in out and "conv-map index" in out
    assert not (sample_repo / ".conv-map").exists()  # doctor never creates the index folder


@needs_rg
def test_doctor_json_has_one_object_with_each_check(bin_dir, sample_repo, monkeypatch, capsys):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    data = json.loads(out)
    assert code == 0 and set(data) == {"version", "python", "repo", "checks", "next"}
    names = [check["name"] for check in data["checks"]]
    assert names[:7] == ["sqlite", "git", "ripgrep", "key", "index", "command", "excludes"]
    assert all(set(check) == {"name", "state", "detail", "next"} for check in data["checks"])


def test_doctor_never_prints_the_key_or_its_length(bin_dir, sample_repo, monkeypatch, capsys):
    outputs = []
    for key in (FAKE_SECRET, FAKE_SECRET * 3):
        monkeypatch.setenv("OPENROUTER_API_KEY", key)
        for flag in ([], ["--json"]):
            _, out, err = run(capsys, "--repo", str(sample_repo), *flag)
            outputs.append(out + err)
    windows = {FAKE_SECRET[n : n + 6] for n in range(len(FAKE_SECRET) - 5)}
    assert not any(window in text for window in windows for text in outputs)
    key_lines = [next(line for line in text.splitlines() if line.startswith("key:")) for text in outputs[::2]]
    assert key_lines[0] == key_lines[1]


def test_no_key_exits_1_and_still_prints_the_report(bin_dir, sample_repo, capsys):
    code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    assert code == 1
    key = checks(out)["key"]
    assert key["state"] == "missing" and "export it" in key["next"]


def test_a_key_with_a_space_at_one_end_is_unusable(bin_dir, sample_repo, monkeypatch, capsys):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key ")
    code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    key = checks(out)["key"]
    assert code == 1 and key["state"] == "unusable" and "header cannot carry" in key["detail"]


def test_no_ripgrep_exits_1_with_the_status_reason(bin_dir, sample_repo, monkeypatch, capsys):
    (bin_dir / "rg").unlink(missing_ok=True)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    rg = checks(out)["ripgrep"]
    status = next(lens for lens in index.status(str(sample_repo))["lenses"] if lens["name"] == "exact")
    assert code == 1 and rg["state"] == "missing" and rg["detail"] == status["reason"]


def test_no_git_exits_1_and_skips_the_checks_that_need_it(bin_dir, sample_repo, monkeypatch, capsys):
    (bin_dir / "git").unlink()
    monkeypatch.chdir(sample_repo)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    code, out, _ = run(capsys, "--json")
    found = checks(out)
    assert code == 1 and found["git"]["state"] == "missing"
    assert found["index"]["state"] == "not checked" and found["excludes"]["state"] == "not checked"


def test_no_git_with_a_repo_flag_still_exits_1_with_the_report(bin_dir, sample_repo, capsys):
    (bin_dir / "git").unlink()
    code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    found = checks(out)
    assert code == 1 and found["git"]["state"] == "missing" and found["index"]["state"] == "not checked"


def test_an_old_sqlite_is_unusable_and_names_3_42(bin_dir, sample_repo, monkeypatch, capsys):
    monkeypatch.setattr(sqlite3, "sqlite_version_info", (3, 40, 1))
    monkeypatch.setattr(sqlite3, "sqlite_version", "3.40.1")
    monkeypatch.setattr(store.sqlite3, "sqlite_version_info", (3, 40, 1))
    code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    sqlite = checks(out)["sqlite"]
    assert code == 1 and sqlite["state"] == "unusable" and "3.42" in sqlite["detail"]


def test_outside_a_repo_the_index_is_not_checked_and_named(bin_dir, tmp_path, monkeypatch, capsys):
    outside = tmp_path / "plain"
    outside.mkdir()
    monkeypatch.chdir(outside)
    _, out, _ = run(capsys)
    line = next(line for line in out.splitlines() if line.startswith("index:"))
    assert line.startswith("index: not checked") and str(outside.resolve()) in line
    assert "sqlite:" in out and "git:" in out


def test_a_repo_flag_that_is_not_a_repo_exits_2_with_empty_stdout(bin_dir, tmp_path, capsys):
    code, out, err = run(capsys, "--repo", str(tmp_path), "--json")
    assert code == 2 and out == "" and err.startswith("conv-map: ") and err.endswith("\n")


def test_the_index_line_holds_the_status_state(bin_dir, sample_repo, monkeypatch, capsys):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    for state in ("ready", "needs_rebuild"):
        monkeypatch.setattr(index, "status", lambda repo, s=state: {"state": s, "reason": None if s == "ready" else "why", "files_indexed": 3, "chunks": 9})
        code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
        assert checks(out)["index"]["state"] == state
        assert code == (0 if REAL_RG else 1)


def test_an_unreadable_index_is_not_checked_and_the_report_still_prints(bin_dir, sample_repo, monkeypatch, capsys):
    def denied(repo):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(index, "status", denied)
    code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    entry = checks(out)["index"]
    assert entry["state"] == "not checked" and "Permission denied" in entry["detail"] and code == 1


def test_clients_on_the_path_show_as_found_and_never_change_the_exit_code(bin_dir, sample_repo, monkeypatch, capsys):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    _, before, _ = run(capsys, "--repo", str(sample_repo), "--json")
    claude, grok = fake_program(bin_dir, "claude"), fake_program(bin_dir, "grok")
    code, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    found = checks(out)
    assert found["client claude"] == {"name": "client claude", "state": "found", "detail": str(claude), "next": None}
    assert found["client grok"]["detail"] == str(grok)
    assert found["client codex"]["state"] == "not found"
    assert json.loads(out)["next"][-1] == "conv-map setup --client claude"
    assert code == doctor.exit_code(json.loads(before))


def test_the_command_line_finds_conv_map_on_the_path(bin_dir, sample_repo, capsys):
    _, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    command = checks(out)["command"]
    assert command["state"] == "not found" and "uv tool update-shell" in command["next"]
    fake = fake_program(bin_dir, "conv-map")
    _, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    assert checks(out)["command"] == {"name": "command", "state": "found", "detail": str(fake), "next": None}


def test_the_excludes_line_names_the_global_file(bin_dir, sample_repo, capsys):
    ignore = os.path.join(os.path.expanduser("~"), ".config", "git", "ignore")
    os.makedirs(os.path.dirname(ignore))
    with open(ignore, "w") as handle:
        handle.write("*.local\n")
    _, out, _ = run(capsys, "--repo", str(sample_repo), "--json")
    assert checks(out)["excludes"]["state"] == "found"
