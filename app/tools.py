from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import List

from .models import EmailMessage


class GmailToolMock:
    """
    Mock 'Gmail tool' that reads messages from a local JSON file.
    This lets us learn agentic concepts without OAuth/API complexity.
    """

    def __init__(self, inbox_path: str = "data/inbox.json") -> None:
        self.inbox_path = Path(inbox_path)

    def list_recent_messages(self, limit: int = 10) -> List[EmailMessage]:
        raw = json.loads(self.inbox_path.read_text(encoding="utf-8"))
        msgs: List[EmailMessage] = []
        for item in raw[:limit]:
            msgs.append(
                EmailMessage(
                    id=item["id"],
                    from_name=item["from_name"],
                    from_email=item["from_email"],
                    subject=item["subject"],
                    date=datetime.fromisoformat(item["date"]),
                    snippet=item.get("snippet", ""),
                    body=item.get("body", ""),
                )
            )
        # Sort newest first
        msgs.sort(key=lambda m: m.date, reverse=True)
        return msgs
