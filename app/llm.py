from __future__ import annotations

import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

def get_client() -> OpenAI:
    return OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def get_model() -> str:
    return os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
