from __future__ import annotations

from typing import Any, Dict

from core.state import DebugState
from core.prompts.test_prompts import get_test_prompt
from llm.groq_client import groq_client


def run_test_generator(state: DebugState) -> Dict[str, Any]:
    if not state.root_cause or not state.patched_code:
        return {}
    messages = get_test_prompt(state.root_cause, state.patched_code)
    response = groq_client.chat_completion(messages)
    test_code = response.strip()
    if test_code.startswith("```"):
        lines = test_code.split("\n")
        # Remove opening fence (```python or ```)
        lines = lines[1:]
        # Remove closing fence
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        test_code = "\n".join(lines)
    return {"test_code": test_code}
