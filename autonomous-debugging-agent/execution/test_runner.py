from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass


@dataclass
class TestResult:
    returncode: int
    stdout: str
    stderr: str


def run_pytest(test_code: str, timeout: int = 30) -> TestResult:
    with tempfile.TemporaryDirectory() as temp_dir:
        test_path = f"{temp_dir}/test_generated.py"
        with open(test_path, "w", encoding="utf-8") as handle:
            handle.write(test_code)
        completed = subprocess.run(
            ["pytest", "-q", test_path],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return TestResult(
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
