# app/__main__.py
from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from .schemas import EmailForLLM
from .planner import triage_with_llm
from .verifier import verify_response
from .memory import MemoryStore
from .style import load_style
from .models import EmailMessage
from .mcp_tools import MCPToolClient


# -----------------------------
# MCP parsing helpers (FIXED)
# -----------------------------
def _messages_from_mcp_payload(payload: list[dict[str, Any]]) -> list[EmailMessage]:
    """
    Convert MCP tool payload (list of JSON-serializable dicts)
    into our internal EmailMessage dataclass list.
    """
    msgs: list[EmailMessage] = []
    for item in payload:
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
    msgs.sort(key=lambda m: m.date, reverse=True)
    return msgs


def _parse_mcp_tool_payload(result_content: Any) -> list[dict[str, Any]]:
    """
    MCP tool results can come back in different shapes depending on versions/adapters:
    - content = [TextBlock(text='[ ... ]')]  -> JSON list
    - content = [TextBlock(text='{...}'), TextBlock(text='{...}'), ...] -> one JSON object per block
    - content = {'...': ...} or [{'...': ...}] -> already parsed
    """
    # Case A: already a python list of dicts
    if isinstance(result_content, list) and result_content and isinstance(result_content[0], dict):
        return result_content

    # Case B: already a single dict
    if isinstance(result_content, dict):
        return [result_content]

    # Case C: list of blocks with .text (most common)
    if isinstance(result_content, list) and result_content and hasattr(result_content[0], "text"):
        all_items: list[dict[str, Any]] = []

        for block in result_content:
            text = getattr(block, "text", None)
            if not text:
                continue

            parsed = json.loads(text)

            if isinstance(parsed, list):
                # If any block contains the full list, return it immediately (best case)
                if not parsed:
                    continue
                if isinstance(parsed[0], dict):
                    return parsed
            elif isinstance(parsed, dict):
                all_items.append(parsed)

        if all_items:
            return all_items

        raise TypeError(f"Could not parse MCP blocks into emails. Blocks: {result_content}")

    # Case D: single block with .text
    if hasattr(result_content, "text") and getattr(result_content, "text", None):
        parsed = json.loads(result_content.text)
        if isinstance(parsed, list):
            return parsed
        if isinstance(parsed, dict):
            return [parsed]

    raise TypeError(f"Unsupported MCP tool content format: {type(result_content)} -> {result_content}")


async def _fetch_messages_via_mcp(limit: int = 10) -> list[EmailMessage]:
    """
    Start the local MCP server as a subprocess (stdio),
    discover tools, then call list_recent_messages.
    """
    server_path = str(Path("mcp_servers/gmail_mock_server.py").resolve())

    async with MCPToolClient(server_path) as mcp:
        tools = await mcp.list_tools()
        if "list_recent_messages" not in tools:
            raise RuntimeError(f"Outil list_recent_messages introuvable. Tools disponibles: {tools}")

        result = await mcp.call_tool(
            "list_recent_messages",
            {"limit": limit, "inbox_path": "data/inbox.json"},
        )

        payload = _parse_mcp_tool_payload(result.content)
        return _messages_from_mcp_payload(payload)


def main() -> int:
    # -----------------------------
    # CLI: record episode shortcut
    # -----------------------------
    if len(sys.argv) >= 6 and sys.argv[1] == "--record":
        _, _, email_id, cat, prio, *note_parts = sys.argv
        note = " ".join(note_parts).strip()

        store = MemoryStore("data/memory.sqlite")

        messages = asyncio.run(_fetch_messages_via_mcp(limit=50))
        msg = next((m for m in messages if m.id == email_id), None)
        if not msg:
            raise SystemExit(f"Email id introuvable: {email_id}")

        store.record_episode(
            email_id=email_id,
            from_email=msg.from_email,
            subject=msg.subject,
            decided_category=cat,
            decided_priority=prio,
            decision_note=note or "Decision recorded",
        )
        print("✅ Episode enregistré.")
        return 0

    user_goal = " ".join(sys.argv[1:]).strip() or "Que dois-je traiter aujourd’hui ?"

    # -----------------------------
    # Fetch emails via MCP
    # -----------------------------
    messages = asyncio.run(_fetch_messages_via_mcp(limit=10))

    # Convert to LLM input schema
    emails_for_llm = [
        EmailForLLM(
            id=m.id,
            from_name=m.from_name,
            from_email=m.from_email,
            subject=m.subject,
            date=m.date,
            snippet=m.snippet,
            body=m.body,
        )
        for m in messages
    ]

    # ---- Memory retrieval ----
    store = MemoryStore("data/memory.sqlite")
    style = load_style("data/style.json")

    global_rules = [r.__dict__ for r in store.list_rules(enabled_only=True)]

    per_email_memory: List[Dict[str, Any]] = []
    for e in emails_for_llm:
        matched = store.match_rules(e.from_email, e.subject, e.body)
        recent_eps = store.find_recent_episodes(e.from_email, limit=3)
        per_email_memory.append(
            {
                "email": e.model_dump(mode="json"),  # json-safe (datetime -> ISO)
                "matched_rules": [m.__dict__ for m in matched],
                "recent_episodes": [
                    {
                        "subject": ep.subject,
                        "decided_category": ep.decided_category,
                        "decided_priority": ep.decided_priority,
                        "decision_note": ep.decision_note,
                        "created_at": ep.created_at.isoformat(timespec="seconds"),
                    }
                    for ep in recent_eps
                ],
            }
        )

    # LLM triage WITH memory
    result = triage_with_llm(
        user_goal=user_goal,
        emails=emails_for_llm,
        style=style,
        global_rules=global_rules,
        per_email_memory=per_email_memory,
    )

    verify_response(result, known_email_ids={m.id for m in messages})

    # ---- Display ----
    print(f"\n🎯 Demande: {user_goal}\n")
    print("🧠 Plan:")
    for i, step in enumerate(result.plan.steps, start=1):
        print(f"  {i}. {step}")

    print("\n📥 Triage:")
    prio_rank = {"P0": 0, "P1": 1, "P2": 2}
    triage_sorted = sorted(result.triage, key=lambda x: prio_rank[x.priority])

    for item in triage_sorted:
        print(f"- [{item.priority}] {item.category.upper()}  email_id={item.email_id}")
        print(f"  raison: {item.reason}")
        print(f"  next:   {item.suggested_next_action}")
        if item.draft_reply:
            print("  draft:")
            print("  " + "\n  ".join(item.draft_reply.splitlines()))
        print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
