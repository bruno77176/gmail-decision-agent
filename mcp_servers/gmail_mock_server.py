from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

# IMPORTANT: ne pas print() sur stdout en mode stdio
logging.basicConfig(level=logging.INFO)

mcp = FastMCP("gmail-mock")


def _load_inbox(inbox_path: str) -> list[dict[str, Any]]:
    p = Path(inbox_path)
    raw = json.loads(p.read_text(encoding="utf-8"))

    # Normalise: date -> ISO string, et tri décroissant
    for item in raw:
        # si jamais quelqu’un met un datetime non string dans le futur, on force string
        if isinstance(item.get("date"), datetime):
            item["date"] = item["date"].isoformat()
        # sinon on suppose ISO string (comme ton inbox.json)
    raw.sort(key=lambda x: x.get("date", ""), reverse=True)
    return raw


@mcp.tool()
async def list_recent_messages(limit: int = 10, inbox_path: str = "data/inbox.json") -> list[dict[str, Any]]:
    """List recent email messages from a mock inbox JSON file.

    Args:
        limit: Maximum number of messages to return
        inbox_path: Path to the mock inbox JSON file
    """
    inbox = _load_inbox(inbox_path)
    return inbox[:limit]


def main() -> None:
    # Lance le serveur MCP sur stdio
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
