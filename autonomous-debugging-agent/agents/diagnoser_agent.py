from __future__ import annotations

from typing import Dict, Any

from core.state import DebugState
from core.prompts.diagnosis_prompts import get_diagnosis_prompt
from llm.groq_client import groq_client


def run_diagnoser(state: DebugState) -> Dict[str, Any]:
    analysis = state.messages[-1] if state.messages else ""
    messages = get_diagnosis_prompt(analysis)
    response = groq_client.chat_completion(messages)
    return {"root_cause": response}
