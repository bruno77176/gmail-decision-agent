from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict


class StyleProfile(TypedDict):
    default_language: str
    tone: str
    signature: str


def load_style(path: str = "data/style.json") -> StyleProfile:
    p = Path(path)
    if not p.exists():
        return {"default_language": "fr", "tone": "pro-friendly", "signature": "Bruno"}
    return json.loads(p.read_text(encoding="utf-8"))
