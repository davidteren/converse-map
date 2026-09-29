"""The `codegrasp` command."""

import argparse
import json
import sqlite3
import sys
from importlib.metadata import version

from codegrasp import CodegraspError, index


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
    """A complete run. A stopped run prints only its error on stderr (and the report with --json)."""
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
            f"cost: {_unknown(report['cost_usd'], '${:.6f}')}",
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
            f"last indexed: {report['last_indexed_at'] or 'never'}",
            f"files indexed: {report['files_indexed']}",
            f"chunks: {report['chunks']}",
            f"skipped: {_counts(report['skipped'])}",
        ]
    return "\n".join(lines)


def cmd_index(args: argparse.Namespace) -> int:
    try:
        report = index.run(args.repo, rebuild=args.rebuild, progress=lambda line: print(line, file=sys.stderr))
    except CodegraspError as error:
        if args.json and error.report is not None:
            _print_json(error.report)
        raise
    if args.json:
        _print_json(report)
    else:
        print(format_index(report))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    report = index.status(args.repo)
    if args.json:
        _print_json(report)
    else:
        print(format_status(report))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codegrasp",
        description="Find the right place in a repo: an index of the code and docs in one checkout.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('codegrasp')}")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")

    repo = argparse.ArgumentParser(add_help=False)
    repo.add_argument("--repo", default=".", help="a folder inside the git repo (default: the current folder)")
    repo.add_argument("--json", action="store_true", help="print one JSON object")

    index_cmd = commands.add_parser("index", parents=[repo], help="build or refresh the index")
    index_cmd.add_argument("--rebuild", action="store_true", help="delete the index and build it again")
    index_cmd.set_defaults(handler=cmd_index)

    status_cmd = commands.add_parser("status", parents=[repo], help="report the index state; never changes the index")
    status_cmd.set_defaults(handler=cmd_status)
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
    except CodegraspError as error:
        print(f"codegrasp: {error.message}", file=sys.stderr)
        return error.exit_code
    except (OSError, sqlite3.Error) as error:
        # Bad setup, such as a read-only checkout: nothing ran.
        print(f"codegrasp: {error}", file=sys.stderr)
        return 2
