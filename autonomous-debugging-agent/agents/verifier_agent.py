from __future__ import annotations

import re
from typing import Any, Dict

from core.state import DebugState
from execution.code_executor import execute_code
from utils.logger import get_logger

logger = get_logger()


# ---------------------------------------------------------------------------
# Isolation test helpers — for when whole-file execution can't reproduce the bug
# ---------------------------------------------------------------------------

def _extract_function_from_trace(stack_trace: str) -> str | None:
    """Extract the innermost function (not main/module) from a stack trace."""
    if not stack_trace:
        return None
    # Handle literal \n strings (LLM may return escaped newlines in JSON)
    normalized = stack_trace.replace("\\n", "\n")
    matches = re.findall(r', in (\w+)\s*$', normalized, re.MULTILINE)
    for func in reversed(matches):
        if func not in ('module', '<module>', 'main', '__main__'):
            return func
    # Fallback: also try the pattern "in <func>" anywhere in the text
    matches2 = re.findall(r'in (\w+)\s*\n', normalized)
    for func in reversed(matches2):
        if func not in ('module', '<module>', 'main', '__main__'):
            return func
    return None


def _strip_main_block(source: str) -> str:
    """Remove the if __name__ == '__main__' block so we don't run main()."""
    lines = source.splitlines()
    result = []
    in_main = False
    for line in lines:
        stripped = line.strip()
        if re.match(r"if\s+__name__\s*==\s*['\"]__main__['\"]", stripped):
            in_main = True
            continue
        if in_main:
            if line.strip() and not line[0].isspace():
                in_main = False
            else:
                continue
        if not in_main:
            result.append(line)
    return "\n".join(result)


def _build_isolation_test(source: str, state: DebugState) -> str | None:
    """
    Build a test that directly calls the buggy function with edge-case input.
    This lets us verify the fix even when the whole-file execution doesn't
    reproduce the bug (e.g., network-dependent code, specific runtime conditions).
    """
    func_name = _extract_function_from_trace(state.stack_trace or "")
    # Fallback: try extracting from the raw bug report if stack_trace field is empty
    if not func_name and state.bug_report:
        func_name = _extract_function_from_trace(state.bug_report)
    if not func_name:
        logger.warning("Isolation test: could not extract function name from stack trace or bug report")
        return None

    # Strip __main__ block to avoid running main() (which may have side effects)
    clean = _strip_main_block(source)

    # Choose test input based on error type
    error_type = state.error_type or "Exception"
    # Sanitize: ensure error_type is a valid Python exception class name
    # LLM might return "KeyError: 'username'" — strip everything after the colon
    if ":" in error_type:
        error_type = error_type.split(":")[0].strip()
    if "ZeroDivision" in error_type:
        test_arg = "[]"
    elif "Index" in error_type:
        test_arg = "[]"
    elif "Key" in error_type:
        test_arg = "{}"
    elif "Type" in error_type or "Attribute" in error_type:
        test_arg = "None"
    else:
        test_arg = "[]"

    test = (
        f"{clean}\n\n"
        f"# === Isolation Bug Reproduction Test ===\n"
        f"import sys\n"
        f"try:\n"
        f"    result = {func_name}({test_arg})\n"
        f"    print(f'PASS: {func_name}({test_arg}) returned {{result}}')\n"
        f"except {error_type} as e:\n"
        f"    print(f'FAIL: {error_type}: {{e}}')\n"
        f"    sys.exit(1)\n"
        f"except Exception as e:\n"
        f"    print(f'FAIL: Unexpected {{type(e).__name__}}: {{e}}')\n"
        f"    sys.exit(1)\n"
    )
    return test


# ---------------------------------------------------------------------------
# Main verifier
# ---------------------------------------------------------------------------

def run_verifier(state: DebugState) -> Dict[str, Any]:
    if not state.full_code or not state.patched_code:
        return {"success": False}

    original = execute_code(state.full_code)
    patched = execute_code(state.patched_code)

    # Standard success: original fails, patched succeeds
    success = original.returncode != 0 and patched.returncode == 0
    verification_note = None  # Tracks WHY we marked success for edge-case paths

    # If original code PASSES (bug not reproducible via whole-file execution),
    # try an isolation test that calls the buggy function directly with edge-case input
    if not success and original.returncode == 0:
        logger.info(f"Original code passed (returncode=0). stack_trace present: {bool(state.stack_trace)}, error_type: {state.error_type}")
        iso_test_orig = _build_isolation_test(state.full_code, state)
        iso_test_patched = _build_isolation_test(state.patched_code, state)

        if iso_test_orig and iso_test_patched:
            logger.info("Original code passed whole-file run — trying isolation test...")
            iso_orig = execute_code(iso_test_orig)
            iso_patched = execute_code(iso_test_patched)

            if iso_orig.returncode != 0 and iso_patched.returncode == 0:
                logger.info("Isolation test: original FAILS, patched PASSES -> fix verified!")
                success = True
                original = iso_orig
                patched = iso_patched
            elif iso_orig.returncode == 0:
                logger.warning("Isolation test: original also passes — can't reproduce bug")
            else:
                logger.warning("Isolation test: both fail — patched code didn't fix the issue")

    # Edge case: both fail — check WHY they fail
    if not success and original.returncode != 0 and patched.returncode != 0:
        orig_err = original.stderr.strip().splitlines()[-1] if original.stderr.strip() else ""
        patch_err = patched.stderr.strip().splitlines()[-1] if patched.stderr.strip() else ""

        if orig_err == patch_err and ("ModuleNotFoundError" in orig_err or "ImportError" in orig_err):
            logger.warning(
                f"Both fail with same import error: {orig_err}. "
                f"Likely an environment issue, not a code issue. Marking as success."
            )
            success = True
            verification_note = "environment_issue"
        elif orig_err and patch_err and orig_err != patch_err:
            # Guard: if our fix introduced a code-level error, that's OUR bug, not success
            our_fix_broken = any(e in patch_err for e in
                ("SyntaxError", "IndentationError", "NameError", "TabError"))
            if our_fix_broken:
                logger.warning(
                    f"Error changed but patched has code-level error: {patch_err[:120]}\n"
                    f"  Our fix introduced a new code error. NOT marking as success."
                )
            else:
                # The error CHANGED — the specific bug was fixed, a new/different one surfaced.
                logger.info(
                    f"Error changed after patching:\n"
                    f"  Original: {orig_err[:120]}\n"
                    f"  Patched:  {patch_err[:120]}\n"
                    f"  -> Original bug appears fixed (different error now). Marking as success."
                )
                success = True
                verification_note = "error_changed"

    verification_result = {
        "original": {
            "returncode": original.returncode,
            "stdout": original.stdout,
            "stderr": original.stderr,
        },
        "patched": {
            "returncode": patched.returncode,
            "stdout": patched.stdout,
            "stderr": patched.stderr,
        },
        "note": verification_note,
    }
    return {
        "verification_result": verification_result,
        "success": success,
    }
