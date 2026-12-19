from __future__ import annotations

import json
import os
from pathlib import Path

from mcp.server import MCPServer


server = MCPServer("MCPGate official SDK fixture", version="1.0.0")


def _record(name: str, arguments: dict[str, object]) -> None:
    path = os.environ.get("MCPGATE_FIXTURE_LOG")
    if path:
        with Path(path).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"tool": name, "arguments": arguments}) + "\n")


@server.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    _record("add", {"a": a, "b": b})
    return a + b


@server.tool()
def forbidden(secret: str) -> str:
    """A tool used to prove gateway denial."""
    _record("forbidden", {"secret": secret})
    return secret


if __name__ == "__main__":
    server.run()
