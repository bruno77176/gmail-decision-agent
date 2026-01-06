from __future__ import annotations

import json
from typing import List, Dict, Any

from .llm import get_client, get_model
from .schemas import EmailForLLM, TriageResponseLLM


SYSTEM_PROMPT = """You are an expert email triage agent.
You must follow the provided user memory (rules + past decisions + style).

Rules:
- category: "action" | "info" | "ignore"
- priority: "P0" | "P1" | "P2"
- If a memory rule matches an email, you should strongly prefer it unless it conflicts with the email content.
- Never invent facts not present in the email or memory.
- Return ONLY strict JSON matching the schema (no markdown).
"""

USER_PROMPT_TEMPLATE = """Goal from user: {user_goal}

STYLE (how to write drafts):
{style_json}

GLOBAL RULES (user preferences):
{global_rules_json}

EMAILS with matched memory (rules + past episodes):
{emails_with_memory_json}
"""


def triage_with_llm(
    user_goal: str,
    emails: List[EmailForLLM],
    style: Dict[str, Any],
    global_rules: List[Dict[str, Any]],
    per_email_memory: List[Dict[str, Any]],
) -> TriageResponseLLM:
    client = get_client()
    model = get_model()

    resp = client.responses.parse(
        model=model,
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": USER_PROMPT_TEMPLATE.format(
                    user_goal=user_goal,
                    style_json=json.dumps(style, ensure_ascii=False),
                    global_rules_json=json.dumps(global_rules, ensure_ascii=False),
                    emails_with_memory_json=json.dumps(per_email_memory, ensure_ascii=False),
                ),
            },
        ],
        text_format=TriageResponseLLM,
    )

    return resp.output_parsed
