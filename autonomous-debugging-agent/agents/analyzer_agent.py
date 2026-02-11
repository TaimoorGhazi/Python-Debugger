from __future__ import annotations

from typing import Dict, Any

from core.state import DebugState
from core.prompts.analysis_prompts import get_analysis_prompt
from llm.groq_client import groq_client
from parsers.code_extractor import extract_context, read_file
from parsers.python_parser import get_function_at_line, parse_imports


def run_analyzer(state: DebugState) -> Dict[str, Any]:
    # On reentry, full_code is already set (patched code from previous pass).
    # On first pass, full_code is None — read from disk.
    if state.full_code:
        source = state.full_code
    elif state.file_path:
        source = read_file(state.file_path)
    else:
        return {}

    if not source:
        return {}

    line_number = state.line_number
    if line_number:
        context, _, _ = extract_context(source, line_number)
        function_name = get_function_at_line(source, line_number)
    else:
        # No line number (e.g., reentry couldn't parse it) — use full source as context
        context = source
        function_name = state.function_name

    imports = parse_imports(source)
    messages = get_analysis_prompt(
        error_type=state.error_type or "Error",
        line_number=line_number or 0,
        code_context=context,
        imports=imports,
    )
    analysis = groq_client.chat_completion(messages)

    result = {
        "code_context": context,
        "function_name": function_name,
        "imports": imports,
        "messages": state.messages + [analysis],
    }
    # Only set full_code if we just read it from disk (don't overwrite reentry's full_code)
    if not state.full_code:
        result["full_code"] = source

    return result
