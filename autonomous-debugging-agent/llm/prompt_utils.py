from __future__ import annotations

from typing import List, Dict


def normalize_messages(messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
    normalized = []
    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")
        normalized.append({"role": role, "content": content})
    return normalized
