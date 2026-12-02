"""Start an MCP server command, call its `status` tool once, and print the index state.

Usage: python scripts/mcp_status_check.py [--timeout SECONDS] -- COMMAND [ARGS...]

Exits 0 with `state: <state>` when the call answered, and 1 with the reason when it did not:
the server closed, printed a line that is not JSON, returned an error, or did not answer in time.
Standard library only, so a clean machine can run it with any Python.
"""

import argparse
import json
import queue
import subprocess
import sys
import threading
import time

PROTOCOL = "2025-11-25"


class Failed(Exception):
    pass


def _reader(stream, lines: queue.Queue) -> None:
    for raw in stream:
        lines.put(raw)
    lines.put(None)  # the server closed its output


def _answer(lines: queue.Queue, wanted: int, timeout: float) -> dict:
    """The response with id `wanted`. Notifications and other ids are passed over."""
    deadline = time.monotonic() + timeout  # one limit for the answer, however many notifications come first
    while True:
        try:
            raw = lines.get(timeout=max(0.0, deadline - time.monotonic()))
        except queue.Empty:
            raise Failed(f"the server did not answer in {timeout} seconds") from None
        if raw is None:
            raise Failed("the server closed before it answered")
        try:
            message = json.loads(raw)
        except ValueError:
            raise Failed(f"the server printed a line that is not JSON: {raw.strip()[:200]}") from None
        if isinstance(message, dict) and message.get("id") == wanted:
            return message


def check(command: list[str], timeout: float) -> str:
    """The state that `status` returned. Raise Failed with the reason otherwise."""
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    lines: queue.Queue = queue.Queue()
    threading.Thread(target=_reader, args=(proc.stdout, lines), daemon=True).start()

    def send(message: dict) -> None:
        try:
            proc.stdin.write(json.dumps(message) + "\n")
            proc.stdin.flush()
        except OSError:
            raise Failed("the server closed before it answered") from None

    try:
        send(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "mcp_status_check", "version": "0"}},
            }
        )
        reply = _answer(lines, 1, timeout)
        if "error" in reply:
            raise Failed(f"initialize failed: {reply['error'].get('message')}")
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "status", "arguments": {}}})
        reply = _answer(lines, 2, timeout)
        result = reply.get("result") or {}
        content = result.get("structuredContent") or {}
        if "error" in reply or result.get("isError"):
            raise Failed(f"status returned an error: {content.get('message') or reply.get('error')}")
        if "state" not in content:
            raise Failed("status answered without a state")
        return content["state"]
    finally:
        try:
            proc.stdin.close()
            proc.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            proc.kill()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Call the status tool of an MCP server command once.")
    parser.add_argument("--timeout", type=float, default=60, help="seconds to wait for each answer (default 60)")
    parser.add_argument("command", nargs="+", help="the server command, after --")
    args = parser.parse_args(argv)
    try:
        state = check(args.command, args.timeout)
    except Failed as error:
        print(f"mcp_status_check: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"mcp_status_check: the command did not start: {error}", file=sys.stderr)
        return 1
    print(f"state: {state}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
