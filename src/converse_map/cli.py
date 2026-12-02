"""The `conv-map` command."""

import argparse
import json
import shutil
import sqlite3
import sys
from importlib.metadata import version
from pathlib import Path

from converse_map import MapError, clients, doctor, exact, index, search, walk


def _print_json(data: dict) -> None:
    print(json.dumps(data, indent=2))


def _counts(counts: dict) -> str:
    total = sum(counts.values())
    if not total:
        return "0"
    return f"{total} ({', '.join(f'{name}: {count}' for name, count in counts.items())})"


def _unknown(value: float | None, shape: str = "{}") -> str:
    """A value the API may not report: "unknown" when it did not, never zero."""
    return "unknown" if value is None else shape.format(value)


def format_index(report: dict) -> str:
    """A complete run. A stopped run prints its error on stderr, and the report with --json when the error carries one."""
    files, chunks = report["files"], report["chunks"]
    return "\n".join(
        [
            f"repo: {report['repo']}",
            f"index: {report['index']}",
            "files: " + ", ".join(f"{key}: {count}" for key, count in files.items()),
            f"skipped: {_counts(report['skipped'])}",
            f"denied: {_counts(report['denied'])}",
            f"chunks: total: {chunks['total']}, written: {chunks['written']}",
            f"embedded: {report['chunks_embedded']}",
            f"tokens: {_unknown(report['tokens'])}",
            f"cost: {index.summary_cost(report['cost_usd'])}",
            f"time: {report['seconds']} s",
        ]
    )


def format_status(report: dict) -> str:
    lines = [f"state: {report['state']}"]
    if report["reason"]:
        lines.append(f"reason: {report['reason']}")
    lines += [f"repo: {report['repo']}", f"index: {report['index']}"]
    if report["schema_version"] is not None:
        lines += [
            f"schema version: {report['schema_version']}",
            f"model: {report['model']}",
            f"vector length: {report['dimensions'] or 'none yet'}",
            f"last indexed: {report['last_indexed_at'] or 'never'}",
            f"files indexed: {report['files_indexed']}",
            f"chunks: {report['chunks']}",
            f"skipped: {_counts(report['skipped'])}",
        ]
    for lens in report["lenses"]:
        if lens["available"]:
            state = f"available, {lens['command']}" if lens.get("command") else "available"
        elif lens["reason"] == report["reason"]:
            state = "unavailable"  # the reason line above says why
        else:
            state = f"unavailable, {lens['reason']}"
        lines.append(f"lens {lens['name']}: {state}")
    return "\n".join(lines)


def cmd_index(args: argparse.Namespace) -> int:
    try:
        report = index.run(args.repo, rebuild=args.rebuild, progress=lambda line: print(line, file=sys.stderr))
    except MapError as error:
        if args.json and error.report is not None:
            _print_json(error.report)
        raise
    if args.json:
        _print_json(report)
    else:
        print(format_index(report))
    return 0


def format_result(result: dict) -> str:
    """The shared text for a lens result: problems and notes first, then each hit with its snippet."""
    lines = []
    for lens in result["lenses"]:
        if lens["status"] != "answered":
            lines.append(f"{lens['name']} {lens['status']}: {lens['reason']}")
        elif lens.get("note"):
            lines.append(f"{lens['name']}: {lens['note']}")
    for n, hit in enumerate(result["hits"]):
        if n:
            lines.append("")  # a blank line between hits
        start, end = hit["start_line"], hit["end_line"]
        lines.append(f"{hit['path']}:{start}" if start == end else f"{hit['path']}:{start}-{end}")
        lines += [f"  {line}" if line else "" for line in hit["snippet"].split("\n")]
        if hit["truncated"]:
            covers = f"is line {start}" if start == end else f"covers lines {start} to {end}"
            lines.append(f"(snippet cut; the hit {covers})")
    if not result["hits"]:
        lines.append("no hits")
    return "\n".join(lines)


def _print_result(args: argparse.Namespace, result: dict) -> int:
    """Print a lens result. Exit 1 when no lens answered, so a failed search never reads as an empty one."""
    if args.json:
        _print_json(result)
    else:
        print(format_result(result))
    return 0 if any(lens["status"] == "answered" for lens in result["lenses"]) else 1


def cmd_search(args: argparse.Namespace) -> int:
    return _print_result(args, search.search(args.repo, " ".join(args.question), args.limit))


def cmd_exact(args: argparse.Namespace) -> int:
    return _print_result(args, exact.search(args.repo, args.text, args.limit))


def cmd_status(args: argparse.Namespace) -> int:
    report = index.status(args.repo)
    if args.json:
        _print_json(report)
    else:
        print(format_status(report))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    """Start the MCP server. A bad `--repo` exits 2. No `--repo` keeps a failed resolution and still starts.

    Each tool can name another repo. The startup folder is only the default.
    """
    from converse_map import server  # the MCP SDK loads only for serve

    if args.repo is not None:
        repo = str(walk.repo_root(args.repo))
    else:
        try:
            repo = str(walk.repo_root("."))
        except (MapError, OSError) as error:  # OSError: for example, the current folder was deleted
            message = error.message if isinstance(error, MapError) else str(error)
            problem = server.outside(message) if isinstance(error, walk.NotARepo) else message
            server.run_stdio(server.build_server(None, problem), f"{message}; the tools will return an error")
            return 0
    server.run_stdio(server.build_server(repo), f"serving {repo}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    root, problem = doctor.resolve(args.repo)  # a bad --repo exits 2 before the report
    report = doctor.report(root, problem)
    if args.json:
        _print_json(report)
    else:
        print(doctor.format_report(report))
    return doctor.exit_code(report)


# The sentence for each outcome of `setup`, and its exit code.
SETUP_OUTCOMES = {
    "registered": (0, "registered: {label} now starts conv-map"),
    "already_registered": (0, "already registered: {label} has this conv-map entry; nothing changed"),
    "dry_run": (0, "dry run: setup would run the line below; nothing changed"),
    "printed": (1, "not registered: run the line below yourself ({reason}); nothing changed"),
    "blocked": (1, "not registered: git or SQLite does not pass, so the server cannot answer status; nothing changed"),
    "client_failed": (1, "not registered: {error}; nothing changed by setup, run the line below yourself"),
    "timed_out": (1, "not registered: {error}; run the line below yourself"),
}
REASONS = {"print_only": "setup does not run this client's command", "client_not_found": "the client program is not on the PATH: install the client or add it to the PATH first"}


def cmd_setup(args: argparse.Namespace) -> int:
    """Register the server with one client. Bad use and a different existing entry exit 2 before any output."""
    root = None
    if args.repo is not None:  # without git the folder cannot be checked; setup then ends `blocked` (exit 1)
        root = walk.repo_root(args.repo) if shutil.which("git") else Path(args.repo).resolve()
    plan = clients.plan(args.client, root)
    entry = clients.existing(plan) if plan.argv else None
    if entry is not None:
        clients.compare(plan, entry, root)  # exit 2 when it differs
    report = doctor.report(*doctor.resolve(str(root) if root else None))
    reason = error = None
    if entry is not None:
        outcome = "already_registered"
    elif plan.argv is None:
        outcome, reason = "printed", "print_only"
    elif not clients.program_found(plan):
        outcome, reason = "printed", "client_not_found"
    elif any(c["name"] in ("git", "sqlite") and c["state"] != "ok" for c in report["checks"]):
        outcome = "blocked"
    elif args.dry_run:
        outcome = "dry_run"
    else:
        if not args.json:
            print(doctor.format_report(report, with_next=False))
            print(f"setup: runs `{plan.line}`, which changes {plan.file} ({plan.label}, {plan.scope} scope)", flush=True)
        outcome, error = clients.run(plan)
    code, sentence = SETUP_OUTCOMES[outcome]
    nxt = plan.next  # the steps that stay with the person, whatever the outcome
    if args.json:
        _print_json(
            {
                "outcome": outcome, "reason": reason, "client": args.client, "scope": plan.scope, "line": plan.line,
                "file": plan.file, "undo": plan.undo, "next": nxt, "error": error, "report": report,
            }
        )
        return code
    if outcome not in ("registered", "client_failed", "timed_out"):  # those printed the report before the run
        print(doctor.format_report(report, with_next=False))
    print(sentence.format(label=plan.label, reason=REASONS.get(reason), error=error))
    print(f"client: {plan.label}" + (f", {plan.scope} scope" if plan.scope else ""))
    if plan.file:
        print(f"file: {plan.file}")
    print("line:" + ("\n" + plan.line if "\n" in plan.line else f" {plan.line}"))
    print(f"undo: {plan.undo}")
    for step in nxt:
        print(f"next: {step}")
    return code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="conv-map",
        description="Find the right place in a repo: an index of the code and docs in one checkout.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('converse-map')}")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")

    repo = argparse.ArgumentParser(add_help=False)
    repo.add_argument("--repo", default=".", help="a folder inside the git repo (default: the current folder)")
    repo.add_argument("--json", action="store_true", help="print one JSON object")

    index_cmd = commands.add_parser(
        "index",
        parents=[repo],
        help="build or refresh the index; sends the code to OpenRouter and needs OPENROUTER_API_KEY",
        description="Build or refresh the index. It sends the text of each new or changed file to OpenRouter, "
        "which costs money, and it needs OPENROUTER_API_KEY.",
        epilog="Exits 0 when the run finished, 1 when it stopped early (run it again to resume), "
        "and 2 for bad use or bad setup, such as no key. When a run stops partway on exit 2, "
        "the message says what it spent.",
    )
    index_cmd.add_argument(
        "--rebuild", action="store_true", help="delete the index and build it again, re-embedding every chunk (a paid call)"
    )
    index_cmd.set_defaults(handler=cmd_index)

    status_cmd = commands.add_parser(
        "status",
        parents=[repo],
        help="report the index state; never changes the index",
        description="Report the state of the index, and whether each lens can be asked. "
        "It never changes the index and calls no network.",
        epilog="Exits 0 in every state, and 2 only for bad setup.",
    )
    status_cmd.set_defaults(handler=cmd_status)

    search_cmd = commands.add_parser(
        "search",
        parents=[repo],
        help="find the places that answer a question; never changes the index",
        description="Find the places that answer a question, from the keyword and vector lenses. "
        "The vector lens sends the question, and only the question, to OpenRouter, and needs OPENROUTER_API_KEY; "
        "without the key, or when the vector length does not match the index, keyword hits still come back. "
        "It never changes the index.",
        epilog="Exits 0 when a lens answered, 1 when none did, and 2 for bad use or bad setup.",
    )
    search_cmd.add_argument(
        "question", nargs="+", help="the question, in plain words; quote it, or put -- before it, when a word starts with -"
    )
    search_cmd.add_argument(
        "--limit", type=int, default=search.LIMIT, help=f"the most hits to return, 1 to {search.MAX_LIMIT} (default {search.LIMIT})"
    )
    search_cmd.set_defaults(handler=cmd_search)

    exact_cmd = commands.add_parser(
        "exact",
        parents=[repo],
        help="find a literal string with ripgrep; needs no index and no key",
        description="Find the lines that hold a literal, case-sensitive string, with ripgrep. "
        "It searches the repo, hidden files too, and never the files on the deny list, "
        "the .git folder, gitignored files, symlinks, or files that ripgrep finds to be binary. "
        "It needs no index and no OPENROUTER_API_KEY, "
        "and it writes nothing.",
        epilog="Exits 0 when ripgrep ran, even with no hits, 1 when ripgrep failed or timed out, "
        "and 2 for bad use or bad setup, such as no ripgrep on the PATH.",
    )
    exact_cmd.add_argument(
        "text", help="the exact string, on one line; quote it, and put -- before it when it starts with -"
    )
    exact_cmd.add_argument(
        "--limit", type=int, default=exact.LIMIT, help=f"the most hits to return, 1 to {exact.MAX_LIMIT} (default {exact.LIMIT})"
    )
    exact_cmd.set_defaults(handler=cmd_exact)

    serve_cmd = commands.add_parser(
        "serve",
        help="run the local MCP server",
        description="Run a local MCP server over standard input and output. "
        "Its index, search, exact, and status tools each take an optional repo folder. "
        "With no repo argument, a tool uses the repo resolved at startup. "
        "With --repo, a bad folder exits 2. Without --repo, the server still starts. "
        "A folder that is not a git repo makes a tool that omits repo name that folder. "
        "Any other failure to resolve the current folder is returned as its own message.",
        epilog="Stdout carries only the protocol. The process exits 0 when the client closes the input, "
        "and 2 when --repo is bad use.",
    )
    serve_cmd.add_argument(
        "--repo",
        default=None,
        help="the default repo when a tool omits repo (default: the current folder; outside a repo the server still starts)",
    )
    serve_cmd.set_defaults(handler=cmd_serve)

    # doctor and setup declare --repo with no default, as serve does: without it, outside a repo is normal.
    own_repo = argparse.ArgumentParser(add_help=False)
    own_repo.add_argument("--repo", default=None, help="a folder inside the git repo; a folder that is not one exits 2")
    own_repo.add_argument("--json", action="store_true", help="print one JSON object")

    doctor_cmd = commands.add_parser(
        "doctor",
        parents=[own_repo],
        help="report what this machine has and lacks; never changes the index",
        description="Report Python, SQLite, git, ripgrep, the key, the index, the conv-map command on the PATH, "
        "the global git excludes file, and each agent client, with the next step for each one that does not pass. "
        "It never prints the key, only whether OPENROUTER_API_KEY is set. "
        "It never changes the index or a config and calls no network. SQLite may add its side files next to an index.",
        epilog="Exits 0 when SQLite, git, ripgrep, and the key pass, 1 when one of them is missing or unusable "
        "(the report still prints), and 2 for bad use, such as a --repo that is not a git repo.",
    )
    doctor_cmd.set_defaults(handler=cmd_doctor)

    setup_cmd = commands.add_parser(
        "setup",
        parents=[own_repo],
        help="register the MCP server with an agent client; changes that tool's settings",
        description="Register conv-map serve with one agent client. This changes another tool's settings: "
        "for claude, codex, and grok it runs the client's own `mcp add` command; for cursor and vscode it prints "
        "the block or the line and changes nothing. It prints the machine report first, and the undo line after. "
        "It never stores OPENROUTER_API_KEY and starts no index. With --repo, the entry runs serve --repo with that repo root. "
        "Use --dry-run to see the line and the file without a change.",
        epilog="Exits 0 when the entry is registered, was already there, or a dry run would register it; "
        "1 when it printed the line and registered nothing; and 2 for bad use, a different existing entry, "
        "or a client config that does not parse.",
    )
    setup_cmd.add_argument("--client", required=True, choices=list(doctor.CLIENT_PROGRAMS), help="the client to register with")
    setup_cmd.add_argument("--dry-run", action="store_true", help="make every check, print the line and the file, and change nothing")
    setup_cmd.set_defaults(handler=cmd_setup)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exit_:
        # argparse exits for --version, --help, and its own usage errors.
        return exit_.code if isinstance(exit_.code, int) else 0
    if args.command is None:
        parser.print_usage(sys.stderr)
        return 2
    try:
        return args.handler(args)
    except MapError as error:
        print(f"conv-map: {error.message}", file=sys.stderr)
        return error.exit_code
    except (OSError, sqlite3.Error) as error:
        # Bad setup, such as a read-only checkout: nothing ran.
        print(f"conv-map: {error}", file=sys.stderr)
        return 2
