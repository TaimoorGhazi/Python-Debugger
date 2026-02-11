from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from core.config import settings
from utils.logger import get_logger


logger = get_logger()


def _repair_json(text: str) -> Any:
    """
    Attempt to repair common LLM JSON issues:
    - Unescaped newlines inside strings
    - Trailing commas
    - Single quotes instead of double
    """
    # Strip markdown fencing
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()

    # Extract outermost JSON structure
    match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
    if not match:
        raise ValueError("No JSON found in response")
    text = match.group(1)

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Fix trailing commas before } or ]
    text = re.sub(r",\s*([}\]])", r"\1", text)

    # Try again
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Last resort: try to fix unescaped newlines inside strings
    # This is tricky, so we do a character-by-character scan
    try:
        fixed = _fix_unescaped_newlines(text)
        return json.loads(fixed)
    except (json.JSONDecodeError, Exception):
        pass

    raise ValueError(f"Could not parse JSON from LLM response (first 500 chars): {text[:500]}")


def _fix_unescaped_newlines(text: str) -> str:
    """Fix unescaped newlines inside JSON string values."""
    result = []
    in_string = False
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == '\\' and in_string:
            # Escaped character — keep as-is
            result.append(ch)
            if i + 1 < len(text):
                result.append(text[i + 1])
                i += 2
            else:
                i += 1
            continue
        if ch == '"':
            in_string = not in_string
            result.append(ch)
        elif ch == '\n' and in_string:
            result.append('\\n')
        elif ch == '\r' and in_string:
            result.append('\\r')
        elif ch == '\t' and in_string:
            result.append('\\t')
        else:
            result.append(ch)
        i += 1
    return ''.join(result)


class GroqClient:
    def __init__(self):
        self.client = None

    def chat_completion(self, messages: List[Dict[str, str]], json_mode: bool = False) -> str:
        if self.client is None:
            if not settings.groq_api_key:
                raise ValueError("GROQ_API_KEY is not set")
            self.client = ChatGroq(
                api_key=settings.groq_api_key,
                model=settings.groq_model,
                temperature=0,
            )
        lc_messages = []
        for message in messages:
            role = message.get("role")
            content = message.get("content", "")
            if role == "system":
                lc_messages.append(SystemMessage(content=content))
            else:
                lc_messages.append(HumanMessage(content=content))

        model = self.client
        if json_mode:
            model = self.client.bind(
                response_format={"type": "json_object"}
            )

        try:
            response = model.invoke(lc_messages)
        except Exception as e:
            error_msg = str(e)
            if "rate_limit" in error_msg.lower() or "429" in error_msg:
                logger.error(f"GROQ rate limit hit: {error_msg[:200]}")
                raise RuntimeError(
                    "GROQ API rate limit reached. Wait a few minutes and try again, "
                    "or upgrade your plan at https://console.groq.com/settings/billing"
                ) from e
            raise
        return response.content

    def parse_json_response(self, response_text: str) -> Any:
        return _repair_json(response_text)


groq_client = GroqClient()
