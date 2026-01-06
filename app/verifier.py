from __future__ import annotations

from typing import Set

from .schemas import TriageResponseLLM


def verify_response(r: TriageResponseLLM, known_email_ids: Set[str]) -> None:
    # 1) Every triage item must reference a known email id
    for item in r.triage:
        if item.email_id not in known_email_ids:
            raise ValueError(f"LLM returned unknown email_id: {item.email_id}")

    # 2) Must not exceed 1 draft for IGNORE (usually none)
    for item in r.triage:
        if item.category == "ignore" and item.draft_reply:
            raise ValueError("draft_reply should not be provided for ignore category")

    # 3) Basic: at least one step in plan
    if not r.plan.steps:
        raise ValueError("Plan must contain at least one step")
