from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


@dataclass(frozen=True)
class EmailMessage:
    id: str
    from_name: str
    from_email: str
    subject: str
    date: datetime
    snippet: str
    body: str


class EmailCategory(str, Enum):
    ACTION = "action"
    INFO = "info"
    IGNORE = "ignore"


class Priority(str, Enum):
    P0 = "P0"  # urgent / important
    P1 = "P1"
    P2 = "P2"


@dataclass(frozen=True)
class TriageItem:
    email_id: str
    category: EmailCategory
    priority: Priority
    reason: str
    suggested_next_action: str
    draft_reply: Optional[str] = None
