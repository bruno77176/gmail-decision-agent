from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional, List

from pydantic import BaseModel, Field


EmailCategory = Literal["action", "info", "ignore"]
Priority = Literal["P0", "P1", "P2"]


class EmailForLLM(BaseModel):
    id: str
    from_name: str
    from_email: str
    subject: str
    date: datetime
    snippet: str
    body: str


class TriageItemLLM(BaseModel):
    email_id: str
    category: EmailCategory
    priority: Priority
    reason: str = Field(min_length=5, max_length=400)
    suggested_next_action: str = Field(min_length=5, max_length=300)
    draft_reply: Optional[str] = Field(default=None, max_length=2000)


class PlanLLM(BaseModel):
    goal: str
    steps: List[str] = Field(min_length=1, max_length=8)


class TriageResponseLLM(BaseModel):
    plan: PlanLLM
    triage: List[TriageItemLLM] = Field(min_length=1, max_length=50)
