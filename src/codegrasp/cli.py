"""The `codegrasp` command."""

import argparse
import sys
from importlib.metadata import version

from codegrasp import CodegraspError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="codegrasp",
        description="Find the right place in a repo: an index of the code and docs in one checkout.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('codegrasp')}")
    parser.add_subparsers(dest="command", metavar="COMMAND")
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
