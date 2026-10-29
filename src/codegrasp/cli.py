"""The `codegrasp` command."""

import argparse
import json
import sqlite3
import sys
from importlib.metadata import version

from codegrasp import CodegraspError, corpus, index, search, walk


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
            f"model: {report['model']}",
            f"vector length: {report['dimensions'] or 'none yet'}",
            f"last indexed: {report['last_indexed_at'] or 'never'}",
            f"files indexed: {report['files_indexed']}",
            f"chunks: {report['chunks']}",
            f"skipped: {_counts(report['skipped'])}",
        ]
    for lens in report["lenses"]:
        if lens["available"]:
            state = "available"
        elif lens["reason"] == report["reason"]:
            state = "unavailable"  # the reason line above says why
        else:
            state = f"unavailable, {lens['reason']}"
        lines.append(f"lens {lens['name']}: {state}")
    return "\n".join(lines)


def cmd_index(args: argparse.Namespace) -> int:
    try:
        report = index.run(args.repo, rebuild=args.rebuild, progress=lambda line: print(line, file=sys.stderr),
                           keyword_only=args.keyword_only)
    except CodegraspError as error:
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
            lines.append(f"(snippet cut; the hit covers lines {start} to {end})")
    if not result["hits"]:
        lines.append("no hits")
    return "\n".join(lines)


def cmd_search(args: argparse.Namespace) -> int:
    result = search.search(args.repo, " ".join(args.question), args.limit,
                           keyword_only=args.keyword_only, profile=args.profile, path_prefix=args.path)
    if args.json:
        _print_json(result)
    else:
        print(format_result(result))
    # Exit 1 when no lens answered, so a failed search never reads as an empty one.
    return 0 if any(lens["status"] == "answered" for lens in result["lenses"]) else 1


def cmd_status(args: argparse.Namespace) -> int:
    report = index.status(args.repo)
    if args.json:
        _print_json(report)
    else:
        print(format_status(report))
    return 0


def cmd_map(args: argparse.Namespace) -> int:
    report = corpus.map(args.repo, prefix=args.path, limit=args.limit, offset=args.offset)
    if args.json:
        _print_json(report)
    else:
        print(f"repo: {report['repo']}\npath: {report['prefix'] or '.'}\nstate: {report['state']}")
        coverage = report["coverage"]
        print(f"files: {coverage['indexed_files']} indexed; {coverage['skipped_files']} skipped; "
              f"{coverage['unindexed_files']} not indexed; {_counts(coverage['denied'])} denied")
        for entry in report["entries"]:
            suffix = "/" if entry["kind"] == "directory" else ""
            print(f"{entry['path']}{suffix} ({entry['indexed_files']} indexed)")
            for heading in entry["headings"]:
                print(f"  {heading['start_line']}: {heading['heading']}")
        if report["pagination"]["next_offset"] is not None:
            print(f"next offset: {report['pagination']['next_offset']}")
    return 0


def cmd_read(args: argparse.Namespace) -> int:
    report = corpus.read(args.repo, args.path, start_line=args.start_line, end_line=args.end_line,
                         max_chars=args.max_chars)
    if args.json:
        _print_json(report)
    else:
        print(f"{report['path']}:{report['start_line']}-{report['end_line']} (sha256 {report['sha256']})")
        print(report["content"], end="" if report["content"].endswith("\n") else "\n")
        if report["truncated"]:
            print(f"(range cut; next start line: {report['next_start_line']})")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    """Start the MCP server. A bad `--repo` exits 2. No `--repo` keeps a failed resolution and still starts."""
    from codegrasp import server  # the MCP SDK loads only for serve

    if args.repo is not None:
        repo = str(walk.repo_root(args.repo))
    else:
        try:
            repo = str(walk.repo_root("."))
        except (CodegraspError, OSError) as error:  # OSError: for example, the current folder was deleted
            message = error.message if isinstance(error, CodegraspError) else str(error)
            problem = server.outside(message) if isinstance(error, walk.NotARepo) else message
            server.run_stdio(server.build_server(None, problem), f"{message}; the tools will return an error")
            return 0
    server.run_stdio(server.build_server(repo), f"serving {repo}")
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

    index_cmd = commands.add_parser(
        "index",
        parents=[repo],
        help="build or refresh the index; sends the code to OpenRouter and needs OPENROUTER_API_KEY",
        description="Build or refresh the index. It sends the text of each new or changed file to OpenRouter, "
        "which costs money, and it needs OPENROUTER_API_KEY. "
        "Use --keyword-only to build a local index without an API key or network calls.",
        epilog="Exits 0 when the run finished, 1 when it stopped early (run it again to resume), "
        "and 2 for bad use or bad setup, such as no key. When a run stops partway on exit 2, "
        "the message says what it spent.",
    )
    index_cmd.add_argument(
        "--rebuild", action="store_true", help="delete the index and build it again, re-embedding every chunk (a paid call)"
    )
    index_cmd.add_argument("--keyword-only", action="store_true", help="index locally without calling the embedding API")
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
    search_cmd.add_argument("--keyword-only", action="store_true", help="use only the local keyword lens, even if a key exists")
    search_cmd.add_argument("--profile", choices=("code", "documents"), default="code",
                            help="ranking profile; documents gives code and notes equal weight")
    search_cmd.add_argument("--path", default=None, help="limit results to this relative file or folder prefix")
    search_cmd.set_defaults(handler=cmd_search)

    map_cmd = commands.add_parser(
        "map", parents=[repo], help="show a bounded folder and heading map from the existing index",
        description="Show paths, observed headings, hashes, and coverage. Calls no network and never updates the index.")
    map_cmd.add_argument("--path", default="", help="relative file or folder prefix (default: the Git root)")
    map_cmd.add_argument("--limit", type=int, default=corpus.MAP_LIMIT, help=f"entries per page, 1 to {corpus.MAX_MAP_LIMIT}")
    map_cmd.add_argument("--offset", type=int, default=0, help="number of entries to skip (default: 0)")
    map_cmd.set_defaults(handler=cmd_map)

    read_cmd = commands.add_parser(
        "read", parents=[repo], help="read a bounded source range after checking its indexed hash",
        description="Read an indexed file without following links. Refuses changed or excluded sources. "
        "Calls no network and never updates the index.")
    read_cmd.add_argument("path", help="literal source path relative to the Git root")
    read_cmd.add_argument("--start-line", type=int, default=1, help="first line, counted from 1")
    read_cmd.add_argument("--end-line", type=int, default=None,
                         help=f"last line (default: {corpus.READ_LINES} lines; capped at {corpus.MAX_READ_LINES})")
    read_cmd.add_argument("--max-chars", type=int, default=corpus.READ_CHARS,
                         help=f"character cap, 1 to {corpus.MAX_READ_CHARS}")
    read_cmd.set_defaults(handler=cmd_read)

    serve_cmd = commands.add_parser(
        "serve",
        help="run the local MCP server for one repo",
        description="Run a local MCP server over standard input and output. "
        "Its index, search, status, map, and read tools return the same JSON as the commands. "
        "With --repo, a bad folder exits 2. Without --repo, the server still starts. "
        "A folder that is not a git repo makes every tool name that folder. "
        "Any other failure to resolve the current folder is returned as its own message.",
        epilog="Stdout carries only the protocol. The process exits 0 when the client closes the input, "
        "and 2 when --repo is bad use.",
    )
    serve_cmd.add_argument(
        "--repo",
        default=None,
        help="a folder inside the git repo (default: the current folder; outside a repo the server still starts)",
    )
    serve_cmd.set_defaults(handler=cmd_serve)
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
