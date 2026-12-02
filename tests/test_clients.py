"""`conv-map setup`. Every client here is a fake program on a temporary PATH, and HOME is a temporary
folder (tests/conftest.py), so no test runs a real client or touches a real client config."""

import json
import os
import re
import shlex
import shutil
import sys
import time
from pathlib import Path

import pytest

from converse_map import cli, clients, embed
from conftest import FAKE_SECRET

README = Path(__file__).parents[1] / "README.md"
REAL_GIT, REAL_RG = shutil.which("git"), shutil.which("rg")
FAKE = """#!{python}
import json, os, sys, time
with open(os.path.join(os.path.dirname(__file__), "{name}.calls"), "a") as log:
    log.write(json.dumps({{"argv": sys.argv[1:], "cwd": os.getcwd(), "env": sorted(os.environ)}}) + "\\n")
if os.environ.get("FAKE_HANG"):
    time.sleep(30)
sys.stderr.write(os.environ.get("FAKE_ERROR", ""))
sys.exit(int(os.environ.get("FAKE_EXIT", "0")))
"""


@pytest.fixture
def bin_dir(tmp_path, monkeypatch):
    """A PATH with only git and ripgrep. A test adds the fake clients it needs."""
    folder = tmp_path / "bin"
    folder.mkdir()
    for name, real in (("git", REAL_GIT), ("rg", REAL_RG)):
        if real:
            (folder / name).symlink_to(real)
    monkeypatch.setenv("PATH", str(folder))
    return folder


def fake(folder, name):
    path = folder / name
    path.write_text(FAKE.format(python=sys.executable, name=name))
    path.chmod(0o755)
    return path


def calls(folder, name):
    log = folder / f"{name}.calls"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def home(*parts):
    return Path(os.path.expanduser("~"), *parts)


def setup(capsys, *args):
    code = cli.main(["setup", *args])
    out = capsys.readouterr()
    return code, out.out, out.err


def test_claude_runs_its_own_add_command_at_user_scope(bin_dir, sample_repo, monkeypatch, capsys):
    fake(bin_dir, "claude")
    monkeypatch.chdir(sample_repo)
    code, out, _ = setup(capsys, "--client", "claude")
    assert code == 0
    assert calls(bin_dir, "claude")[0]["argv"] == ["mcp", "add", "--scope", "user", "conv-map", "--", "conv-map", "serve"]
    for text in ("Claude Code", "~/.claude.json", "undo: claude mcp remove --scope user conv-map", "restart the client"):
        assert text in out


def test_grok_names_user_scope_in_both_lines(bin_dir, capsys):
    fake(bin_dir, "grok")
    code, out, _ = setup(capsys, "--client", "grok")
    assert code == 0
    assert calls(bin_dir, "grok")[0]["argv"] == ["mcp", "add", "--scope", "user", "conv-map", "conv-map", "--", "serve"]
    assert "undo: grok mcp remove --scope user conv-map" in out


def test_codex_runs_add_and_prints_the_env_vars_step(bin_dir, capsys):
    fake(bin_dir, "codex")
    code, out, _ = setup(capsys, "--client", "codex")
    assert code == 0
    assert calls(bin_dir, "codex")[0]["argv"] == ["mcp", "add", "conv-map", "--", "conv-map", "serve"]
    assert 'env_vars = ["OPENROUTER_API_KEY"]' in out and "~/.codex/config.toml" in out


def test_the_key_reaches_no_argument_no_output_and_no_client(bin_dir, monkeypatch, capsys):
    monkeypatch.setenv("OPENROUTER_API_KEY", FAKE_SECRET)
    fake(bin_dir, "claude")
    for flag in ([], ["--json"]):
        home(".claude.json").unlink(missing_ok=True)
        code, out, err = setup(capsys, "--client", "claude", *flag)
        assert code == 0 and FAKE_SECRET not in out + err
    for call in calls(bin_dir, "claude"):
        assert FAKE_SECRET not in " ".join(call["argv"]) and "OPENROUTER_API_KEY" not in call["env"]


def test_claude_with_repo_runs_from_the_root_at_local_scope(bin_dir, sample_repo, capsys):
    fake(bin_dir, "claude")
    sub = sample_repo / "app"
    code, out, _ = setup(capsys, "--client", "claude", "--repo", str(sub))
    root = str(sample_repo.resolve())
    call = calls(bin_dir, "claude")[0]
    assert code == 0 and os.path.realpath(call["cwd"]) == root
    assert call["argv"] == ["mcp", "add", "--scope", "local", "conv-map", "--", "conv-map", "serve", "--repo", root]
    assert "claude mcp remove --scope local conv-map" in out
    cd = f"cd {shlex.quote(root)} && "
    assert f"line: {cd}claude mcp add --scope local" in out and f"undo: {cd}claude mcp remove" in out
    assert "next: conv-map setup --client" not in out  # setup prints its own next steps, not doctor's


def write_claude(data):
    home(".claude.json").write_text(json.dumps(data))


def test_the_same_local_entry_is_already_registered(bin_dir, sample_repo, capsys):
    fake(bin_dir, "claude")
    root = str(sample_repo.resolve())
    write_claude({"projects": {root: {"mcpServers": {"conv-map": {"type": "stdio", "command": "conv-map", "args": ["serve", "--repo", root], "env": {}}}}}})
    code, out, _ = setup(capsys, "--client", "claude", "--repo", root)
    assert code == 0 and "already registered" in out and calls(bin_dir, "claude") == []


def test_a_user_entry_does_not_stop_a_local_registration(bin_dir, sample_repo, capsys):
    fake(bin_dir, "claude")
    write_claude({"mcpServers": {"conv-map": {"command": "other", "args": []}}})
    code, _, _ = setup(capsys, "--client", "claude", "--repo", str(sample_repo))
    assert code == 0 and len(calls(bin_dir, "claude")) == 1


def test_a_different_entry_exits_2_with_the_remove_line_of_its_scope(bin_dir, sample_repo, capsys):
    fake(bin_dir, "claude")
    root = str(sample_repo.resolve())
    write_claude({"projects": {root: {"mcpServers": {"conv-map": {"command": "old-map", "args": ["serve"]}}}}})
    before = home(".claude.json").read_bytes()
    code, out, err = setup(capsys, "--client", "claude", "--repo", root)
    assert code == 2 and out == "" and "--scope local" in err and "different conv-map entry" in err
    assert home(".claude.json").read_bytes() == before
    write_claude({"mcpServers": {"conv-map": {"command": "old-map", "args": ["serve"]}}})
    before = home(".claude.json").read_bytes()
    code, out, err = setup(capsys, "--client", "claude")
    assert code == 2 and "claude mcp remove --scope user conv-map" in err
    assert calls(bin_dir, "claude") == [] and home(".claude.json").read_bytes() == before


def test_a_different_entry_never_prints_its_arguments(bin_dir, capsys):
    fake(bin_dir, "claude")
    stored = ["-c", f"OPENROUTER_API_KEY={FAKE_SECRET} conv-map serve"]
    write_claude({"mcpServers": {"conv-map": {"command": "sh", "args": stored}}})
    code, out, err = setup(capsys, "--client", "claude")
    assert code == 2 and out == "" and "claude mcp remove --scope user conv-map" in err
    assert FAKE_SECRET not in err and calls(bin_dir, "claude") == []


def test_a_repo_flag_that_is_not_a_repo_exits_2_and_runs_nothing(bin_dir, tmp_path, capsys):
    fake(bin_dir, "claude")
    code, out, err = setup(capsys, "--client", "claude", "--repo", str(tmp_path), "--json")
    assert code == 2 and out == "" and err.startswith("conv-map: ") and calls(bin_dir, "claude") == []


def test_no_git_with_a_repo_flag_is_blocked_and_runs_nothing(bin_dir, sample_repo, capsys):
    fake(bin_dir, "claude")
    (bin_dir / "git").unlink()
    code, out, _ = setup(capsys, "--client", "claude", "--repo", str(sample_repo), "--json")
    data = json.loads(out)
    assert (code, data["outcome"]) == (1, "blocked") and calls(bin_dir, "claude") == []
    assert str(sample_repo.resolve()) in data["line"]


def test_a_dry_run_prints_the_line_and_runs_nothing(bin_dir, capsys):
    fake(bin_dir, "claude")
    code, out, _ = setup(capsys, "--client", "claude", "--dry-run")
    assert code == 0 and "nothing changed" in out and "~/.claude.json" in out
    assert "line: claude mcp add --scope user conv-map -- conv-map serve" in out
    assert calls(bin_dir, "claude") == []


def test_a_dry_run_gives_the_exit_code_of_the_real_run(bin_dir, capsys):
    write_claude({"mcpServers": {"conv-map": {"command": "old-map", "args": []}}})
    assert setup(capsys, "--client", "claude", "--dry-run")[0] == 2
    home(".claude.json").unlink()
    assert setup(capsys, "--client", "claude", "--dry-run")[0] == 1  # no claude on the PATH


def test_cursor_prints_a_block_with_the_key_by_reference(bin_dir, capsys):
    code, out, _ = setup(capsys, "--client", "cursor", "--json")
    data = json.loads(out)
    block = json.loads(data["line"])["mcpServers"]["conv-map"]
    assert code == 1 and data["outcome"] == "printed" and data["reason"] == "print_only"
    assert block == {"command": "conv-map", "args": ["serve"], "env": {"OPENROUTER_API_KEY": "${env:OPENROUTER_API_KEY}"}}
    assert not home(".cursor").exists()


def test_vscode_prints_one_add_mcp_line(bin_dir, capsys):
    code, out, _ = setup(capsys, "--client", "vscode")
    line = next(line for line in out.splitlines() if line.startswith("line: "))
    argv = shlex.split(line.removeprefix("line: "))
    assert code == 1 and argv[:2] == ["code", "--add-mcp"]
    assert json.loads(argv[2]) == {"name": "conv-map", "type": "stdio", "command": "conv-map", "args": ["serve"]}


def test_json_prints_one_object_with_the_report(bin_dir, capsys):
    fake(bin_dir, "claude")
    code, out, _ = setup(capsys, "--client", "claude", "--json")
    data = json.loads(out)
    assert code == 0 and data["outcome"] == "registered" and data["client"] == "claude" and data["scope"] == "user"
    assert data["line"] == "claude mcp add --scope user conv-map -- conv-map serve"
    assert data["file"] == "~/.claude.json" and data["undo"] == "claude mcp remove --scope user conv-map"
    assert set(data["report"]) == {"version", "python", "repo", "checks", "next"}


def test_each_exit_1_case_names_its_outcome_reason_and_line(bin_dir, monkeypatch, capsys):
    expected = clients.plan("claude", None).line
    code, out, _ = setup(capsys, "--client", "claude", "--json")
    data = json.loads(out)
    assert (code, data["outcome"], data["reason"], data["line"]) == (1, "printed", "client_not_found", expected)
    fake(bin_dir, "claude")
    monkeypatch.setenv("FAKE_EXIT", "1")
    monkeypatch.setenv("FAKE_ERROR", "boom")
    code, out, _ = setup(capsys, "--client", "claude", "--json")
    data = json.loads(out)
    assert (code, data["outcome"], data["line"]) == (1, "client_failed", expected) and "boom" in data["error"]


@pytest.mark.parametrize(
    ("client", "config", "entry"),
    [
        ("claude", ".claude.json", {"mcpServers": {"conv-map": {"type": "stdio", "command": "conv-map", "args": ["serve"], "env": {}, "timeout": 600000}}}),
        ("codex", ".codex/config.toml", '[mcp_servers.conv-map]\ncommand = "conv-map"\nargs = ["serve"]\nenv_vars = ["OPENROUTER_API_KEY"]\ntool_timeout_sec = 6000\n'),
        ("grok", ".grok/config.toml", '[mcp_servers.conv-map]\ncommand = "conv-map"\nargs = ["serve"]\nenabled = true\ntool_timeout_sec = 6000\n'),
    ],
)
def test_the_same_entry_with_other_keys_is_already_registered(bin_dir, capsys, client, config, entry):
    fake(bin_dir, client)
    path = home(config)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(entry if isinstance(entry, str) else json.dumps(entry))
    code, out, _ = setup(capsys, "--client", client)
    assert code == 0 and "already registered" in out and calls(bin_dir, client) == []


def test_codex_home_moves_the_config_that_setup_reads(bin_dir, tmp_path, monkeypatch, capsys):
    fake(bin_dir, "codex")
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    (tmp_path / "codex-home").mkdir()
    (tmp_path / "codex-home/config.toml").write_text('[mcp_servers.conv-map]\ncommand = "other"\n')
    code, _, err = setup(capsys, "--client", "codex")
    assert code == 2 and "different conv-map entry" in err


def test_a_config_that_does_not_parse_exits_2_and_quotes_nothing(bin_dir, capsys):
    fake(bin_dir, "grok")
    path = home(".grok/config.toml")
    path.parent.mkdir()
    path.write_text(f'[mcp_servers.x]\ntoken = "{FAKE_SECRET}"\nthis is not toml\n')
    code, out, err = setup(capsys, "--client", "grok")
    assert code == 2 and out == "" and str(path) in err and clients.plan("grok", None).line in err
    assert FAKE_SECRET not in err and "remove" not in err and calls(bin_dir, "grok") == []


def test_an_entry_that_stores_the_key_is_different_and_no_value_prints(bin_dir, capsys):
    fake(bin_dir, "claude")
    write_claude(
        {
            "mcpServers": {
                "conv-map": {"command": "conv-map", "args": ["serve"], "env": {"OPENROUTER_API_KEY": FAKE_SECRET}},
                "other": {"command": "x", "env": {"TOKEN": "tok-fake-other-91"}},
            }
        }
    )
    code, out, err = setup(capsys, "--client", "claude", "--json")
    assert code == 2 and out == "" and "stores a value for OPENROUTER_API_KEY" in err
    assert FAKE_SECRET not in err and "tok-fake-other-91" not in err


def test_no_client_program_prints_the_report_and_the_line(bin_dir, capsys):
    code, out, _ = setup(capsys, "--client", "grok")
    assert code == 1 and "sqlite:" in out and clients.plan("grok", None).line in out


def test_no_git_blocks_the_registration(bin_dir, monkeypatch, capsys):
    fake(bin_dir, "claude")
    (bin_dir / "git").unlink(missing_ok=True)
    code, out, _ = setup(capsys, "--client", "claude", "--json")
    data = json.loads(out)
    assert code == 1 and data["outcome"] == "blocked" and data["line"] and calls(bin_dir, "claude") == []


def test_no_key_still_registers(bin_dir, capsys):
    fake(bin_dir, "claude")
    code, out, _ = setup(capsys, "--client", "claude", "--json")
    data = json.loads(out)
    key = next(check for check in data["report"]["checks"] if check["name"] == "key")
    assert code == 0 and data["outcome"] == "registered" and key["state"] == "missing"


def test_a_client_that_never_ends_is_stopped_at_the_time_limit(bin_dir, monkeypatch, capsys):
    fake(bin_dir, "claude")
    monkeypatch.setenv("FAKE_HANG", "1")
    monkeypatch.setattr(clients, "TIMEOUT", 1)
    started = time.monotonic()
    code, out, _ = setup(capsys, "--client", "claude")
    assert code == 1 and time.monotonic() - started < 20
    assert "did not finish" in out and "claude mcp add --scope user conv-map -- conv-map serve" in out


def readme_blocks():
    return re.findall(r"```(?:sh|json)\n(.*?)```", README.read_text(), re.S)


@pytest.mark.parametrize("client", ["claude", "codex", "grok", "cursor", "vscode"])
def test_the_readme_line_for_each_client_is_what_setup_prints(client):
    line = clients.plan(client, None).line
    assert any(line in block for block in readme_blocks()), client


def test_a_client_error_never_shows_the_key(bin_dir, monkeypatch, capsys):
    fake(bin_dir, "claude")
    monkeypatch.setenv(embed.KEY, FAKE_SECRET)
    monkeypatch.setenv("FAKE_EXIT", "1")
    monkeypatch.setenv("FAKE_ERROR", f"bad config: key={FAKE_SECRET}")
    code, out, err = setup(capsys, "--client", "claude", "--json")
    data = json.loads(out)
    assert code == 1 and data["outcome"] == "client_failed" and f"<{embed.KEY}>" in data["error"]
    assert FAKE_SECRET not in out + err
