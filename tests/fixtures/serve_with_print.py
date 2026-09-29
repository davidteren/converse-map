"""A stdio server with one tool that prints. The buffering test drives it by hand."""

from mcp_types import CallToolResult, TextContent

from codegrasp import walk
from codegrasp.server import build_server, run_stdio


def main() -> None:
    server = build_server(str(walk.repo_root(".")))

    @server.tool()
    def stray() -> CallToolResult:
        print("stray")
        return CallToolResult(content=[TextContent(type="text", text="ok")])

    run_stdio(server)


if __name__ == "__main__":
    main()
