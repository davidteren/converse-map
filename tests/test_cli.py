import argparse
import socket
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import pytest

from codegrasp import CodegraspError, cli
from conftest import NetworkBlocked

VERSION_LINE = f"codegrasp {version('codegrasp')}"


def test_version_prints_the_package_version(capsys):
    assert cli.main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == VERSION_LINE


def test_no_subcommand_prints_usage_to_stderr_and_returns_2(capsys):
    assert cli.main([]) == 2
    captured = capsys.readouterr()
    assert captured.err.startswith("usage: codegrasp")
    assert captured.out == ""


def test_unknown_subcommand_exits_2_through_argparse(capsys):
    assert cli.main(["no-such-command"]) == 2
    assert "invalid choice" in capsys.readouterr().err


def test_an_error_prints_the_prefixed_message_and_returns_its_code(monkeypatch, capsys):
    def failing(args):
        raise CodegraspError("disk full", exit_code=1)

    def parser_with_a_failing_command():
        parser = argparse.ArgumentParser(prog="codegrasp")
        sub = parser.add_subparsers(dest="command")
        sub.add_parser("fail").set_defaults(handler=failing)
        return parser

    monkeypatch.setattr(cli, "build_parser", parser_with_a_failing_command)
    assert cli.main(["fail"]) == 1
    captured = capsys.readouterr()
    assert captured.err == "codegrasp: disk full\n"
    assert captured.out == ""


def test_the_installed_console_script_runs():
    script = Path(sys.executable).with_name("codegrasp")
    result = subprocess.run([str(script), "--version"], capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout.strip() == VERSION_LINE


def test_python_dash_m_runs_the_same_command():
    result = subprocess.run(
        [sys.executable, "-m", "codegrasp", "--version"], capture_output=True, text=True
    )
    assert result.returncode == 0
    assert result.stdout.strip() == VERSION_LINE


def test_the_guard_blocks_socket_connects():
    with socket.socket() as sock, pytest.raises(NetworkBlocked):
        sock.connect(("127.0.0.1", 9))


def test_the_guard_blocks_name_lookups():
    with pytest.raises(NetworkBlocked):
        socket.getaddrinfo("openrouter.ai", 443)
    with pytest.raises(NetworkBlocked):
        socket.create_connection(("openrouter.ai", 443))


def test_empty_counts_print_as_zero():
    assert cli._counts({}) == "0"
    assert cli._counts({"binary": 1, "lockfile": 2}) == "3 (binary: 1, lockfile: 2)"


@pytest.mark.parametrize(
    ("command", "phrases"),
    [
        ("index", ["OPENROUTER_API_KEY", "costs money", "Exits 0 when the run finished"]),
        ("status", ["never changes the index", "Exits 0 in every state"]),
        ("search", ["put -- before it", "Exits 0 when a lens answered", "only the question, to OpenRouter"]),
        ("exact", ["put -- before it", "Exits 0 when ripgrep ran", "needs no index and no OPENROUTER_API_KEY"]),
    ],
)
def test_each_command_help_names_its_needs_and_its_exit_codes(capsys, command, phrases):
    with pytest.raises(SystemExit) as exited:
        cli.build_parser().parse_args([command, "--help"])
    text = " ".join(capsys.readouterr().out.split())  # argparse wraps its lines
    assert exited.value.code == 0 and all(phrase in text for phrase in phrases)
