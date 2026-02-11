from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import Optional


@dataclass
class ExecutionResult:
    returncode: int
    stdout: str
    stderr: str


def execute_code(source: str, timeout: int = 30) -> ExecutionResult:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as handle:
        # Ensure Python can parse non-ASCII characters (em dashes, etc.)
        if not source.startswith("# -*- coding"):
            handle.write("# -*- coding: utf-8 -*-\n")
        handle.write(source)
        path = handle.name
    try:
        completed = subprocess.run(
            [sys.executable, path],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return ExecutionResult(
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
    except subprocess.TimeoutExpired:
        return ExecutionResult(
            returncode=1,
            stdout="",
            stderr=f"TimeoutError: Execution exceeded {timeout}s (possible infinite loop or recursion)",
        )
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
