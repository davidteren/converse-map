"""A stdio server with one tool that prints. The buffering test drives it by hand."""

from mcp_types import CallToolResult, TextContent

from converse_map import walk
from converse_map.server import build_server, run_stdio


def main() -> None:
    repo = str(walk.repo_root("."))
    server = build_server(repo)

    @server.tool()
    def stray() -> CallToolResult:
        print("stray")
        return CallToolResult(content=[TextContent(type="text", text="ok")])

    run_stdio(server, f"serving {repo}")


if __name__ == "__main__":
    main()
