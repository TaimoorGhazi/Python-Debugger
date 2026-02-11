from __future__ import annotations

from typing import Dict, Any

from core.state import DebugState
from core.prompts.intake_prompts import get_intake_prompt
from llm.groq_client import groq_client
from parsers.stack_trace_parser import parse_stack_trace
from utils.logger import get_logger

logger = get_logger()


def run_intake(state: DebugState) -> Dict[str, Any]:
    if not state.bug_report:
        return {}
    messages = get_intake_prompt(state.bug_report)
    response = groq_client.chat_completion(messages, json_mode=True)
    try:
        payload = groq_client.parse_json_response(response)
    except (ValueError, Exception) as e:
        logger.warning(f"Failed to parse intake response: {e}")
        return {}
    parsed = {
        "error_type": payload.get("error_type"),
        "file_path": payload.get("file_path"),
        "line_number": payload.get("line_number"),
        "stack_trace": payload.get("stack_trace"),
    }
    if parsed.get("stack_trace"):
        trace_data = parse_stack_trace(parsed["stack_trace"])
        parsed["error_type"] = parsed["error_type"] or trace_data.get("error_type")
        parsed["file_path"] = parsed["file_path"] or trace_data.get("file_path")
        parsed["line_number"] = parsed["line_number"] or trace_data.get("line_number")
    return parsed
