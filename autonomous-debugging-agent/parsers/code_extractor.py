from __future__ import annotations

from typing import Tuple


def read_file(file_path: str) -> str:
    try:
        with open(file_path, "r", encoding="utf-8") as handle:
            return handle.read()
    except (FileNotFoundError, PermissionError, OSError):
        return ""


def extract_context(source: str, line_number: int, window: int = 25) -> Tuple[str, int, int]:
    lines = source.splitlines()
    total = len(lines)
    start = max(0, line_number - window - 1)
    end = min(total, line_number + window)
    context = "\n".join(lines[start:end])
    return context, start + 1, end
