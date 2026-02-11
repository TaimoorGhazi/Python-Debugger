from __future__ import annotations

import ast
from typing import List, Optional


def parse_imports(source: str) -> List[str]:
    imports: List[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return imports
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                imports.append(f"{module}.{alias.name}".strip("."))
    return sorted(set(imports))


def get_function_at_line(source: str, line_number: int) -> Optional[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.lineno <= line_number <= getattr(node, "end_lineno", node.lineno):
                return node.name
    return None
