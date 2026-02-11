from __future__ import annotations

import re
from typing import Dict, Optional


TRACE_RE = re.compile(r'File "(?P<file>[^"]+)", line (?P<line>\d+)')
ERROR_RE = re.compile(r"(?P<error>[A-Za-z]+Error):\s*(?P<message>.+)?")


def parse_stack_trace(trace: str) -> Dict[str, Optional[str]]:
    file_path = None
    line_number = None
    error_type = None
    lines = trace.strip().splitlines()
    for line in lines:
        match = TRACE_RE.search(line)
        if match:
            file_path = match.group("file")
            line_number = match.group("line")
    for line in reversed(lines):
        match = ERROR_RE.search(line)
        if match:
            error_type = match.group("error")
            break
    return {
        "file_path": file_path,
        "line_number": int(line_number) if line_number else None,
        "error_type": error_type,
    }
