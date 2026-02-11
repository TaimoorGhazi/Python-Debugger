"""
Syntax Validator Agent - Validates Python syntax before verification
"""
from __future__ import annotations

import ast
import textwrap
from typing import Dict, Any

from core.state import DebugState
from utils.logger import get_logger


logger = get_logger()


def validate_python_syntax(code: str) -> tuple[bool, str]:
    """
    Validate Python syntax using AST parsing

    Returns:
        (is_valid, error_message)
    """
    if not code or not code.strip():
        return False, "Empty code provided"

    try:
        # Try to parse the code as Python AST
        ast.parse(code)
        return True, ""
    except SyntaxError as e:
        error_msg = f"SyntaxError at line {e.lineno}: {e.msg}"
        return False, error_msg
    except Exception as e:
        return False, f"Parse error: {str(e)}"


def format_python_code(code: str) -> str:
    """
    Attempt to format Python code by:
    1. Removing common formatting issues
    2. Properly indenting
    3. Fixing single-line if/else statements
    """
    # Remove extra whitespace
    code = code.strip()

    # Fix common single-line if/else pattern
    # Pattern: "if condition: statement else: statement"
    if "if " in code and " else:" in code and "\n" not in code:
        # This is likely a malformed single-line if/else
        # Split it into proper multi-line format
        parts = code.split("else:")
        if len(parts) == 2:
            if_part = parts[0].strip()
            else_part = parts[1].strip()

            # Extract condition and statement
            if ":" in if_part:
                condition_and_stmt = if_part.split(":", 1)
                condition = condition_and_stmt[0].strip()
                if_stmt = condition_and_stmt[1].strip()

                # Reconstruct as multi-line
                code = f"{condition}:\n    {if_stmt}\nelse:\n    {else_part}"

    # Try to dedent if over-indented
    try:
        code = textwrap.dedent(code)
    except:
        pass

    # Remove consecutive duplicate lines (common LLM search/replace artifact)
    lines = code.split("\n")
    deduped = [lines[0]] if lines else []
    for i in range(1, len(lines)):
        stripped = lines[i].strip()
        prev_stripped = lines[i - 1].strip()
        # Keep blank lines, only dedup non-blank identical consecutive lines
        if not stripped or stripped != prev_stripped:
            deduped.append(lines[i])
        else:
            logger.debug(f"Removed duplicate line {i + 1}: {stripped!r}")
    code = "\n".join(deduped)

    # Remove dangling duplicate block statements at patch boundaries
    # Pattern: "if X:" followed by blank lines then same "if X:" again.
    # The first (bodyless) one is a dangling artifact from search/replace overlap.
    lines = code.split("\n")
    block_kws = ("if ", "elif ", "else:", "for ", "while ", "def ", "class ",
                 "try:", "except", "finally:", "with ")
    to_remove: set[int] = set()
    for i in range(len(lines)):
        stripped = lines[i].strip()
        if not stripped or not stripped.endswith(":"):
            continue
        if not any(stripped.startswith(kw) for kw in block_kws):
            continue
        # Look ahead past blank lines for an identical line
        j = i + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j < len(lines) and j > i + 1 and lines[j].rstrip() == lines[i].rstrip():
            # Mark the dangling first copy and intervening blanks for removal
            for k in range(i, j):
                to_remove.add(k)
            logger.debug(f"Removed dangling duplicate block at lines {i+1}-{j}: {stripped!r}")
    if to_remove:
        lines = [line for idx, line in enumerate(lines) if idx not in to_remove]
        code = "\n".join(lines)
    else:
        code = "\n".join(lines)

    # Fix empty blocks: if a block-starting line (if/for/while/def/else/elif/try/except/with)
    # is followed by another block-starting line at the same or lower indent, add `pass`
    lines = code.split("\n")
    fixed = []
    block_starters = ("if ", "elif ", "else:", "for ", "while ", "def ", "class ", "try:", "except", "finally:", "with ")
    for i, line in enumerate(lines):
        fixed.append(line)
        stripped = line.strip()
        if stripped and any(stripped.startswith(bs) for bs in block_starters) and stripped.endswith(":"):
            # Check if next non-blank line is at same or lower indent (empty block)
            indent = len(line) - len(line.lstrip())
            for j in range(i + 1, len(lines)):
                next_stripped = lines[j].strip()
                if not next_stripped:
                    continue  # skip blanks
                next_indent = len(lines[j]) - len(lines[j].lstrip())
                if next_indent <= indent:
                    # Next code line is at same/lower indent — this block is empty, add pass
                    fixed.append(" " * (indent + 4) + "pass")
                break
    code = "\n".join(fixed)

    return code


def run_syntax_validator(state: DebugState) -> Dict[str, Any]:
    """
    Validate the patched code syntax.

    Outcomes:
    - syntax valid   -> proceed (don't touch success flag)
    - syntax invalid -> increment syntax_retry_count, let router decide retry vs next proposal
    """
    patched_code = state.patched_code
    proposal_idx = state.proposal_index
    retry_num = state.syntax_retry_count

    if not patched_code:
        logger.warning("No patched code to validate")
        return {
            "syntax_retry_count": retry_num + 1,
            "messages": state.messages + [
                f"[Proposal {proposal_idx + 1}] Syntax validation failed: No patched code provided"
            ],
        }

    logger.info(
        f"Validating syntax for proposal {proposal_idx + 1} (syntax attempt {retry_num + 1}/{state.max_syntax_retries})..."
    )

    # First, try to auto-format common issues
    formatted_code = format_python_code(patched_code)

    # Validate the formatted code
    is_valid, error_msg = validate_python_syntax(formatted_code)

    if is_valid:
        logger.info(f"[OK] Proposal {proposal_idx + 1} syntax validation passed")
        return {
            "patched_code": formatted_code,
            "messages": state.messages + [
                f"[Proposal {proposal_idx + 1}] Syntax validation: PASS"
            ],
        }

    logger.warning(
        f"[FAIL] Proposal {proposal_idx + 1} syntax attempt {retry_num + 1} failed: {error_msg}"
    )

    # Try to extract code from markdown blocks
    if '```python' in patched_code or '```' in patched_code:
        lines = patched_code.strip().split('\n')
        in_code_block = False
        code_lines = []
        for line in lines:
            if '```python' in line or line.strip() == '```':
                in_code_block = not in_code_block
                continue
            if in_code_block:
                code_lines.append(line)

        if code_lines:
            cleaned_code = '\n'.join(code_lines)
            is_valid, _ = validate_python_syntax(cleaned_code)
            if is_valid:
                logger.info(f"[OK] Proposal {proposal_idx + 1} - extracted valid Python from code block")
                return {
                    "patched_code": cleaned_code,
                    "messages": state.messages + [
                        f"[Proposal {proposal_idx + 1}] Syntax validation: PASS (extracted from code block)"
                    ],
                }

    # Syntax failed - increment retry counter (router will decide what to do)
    return {
        "syntax_retry_count": retry_num + 1,
        "messages": state.messages + [
            f"[Proposal {proposal_idx + 1}] Syntax attempt {retry_num + 1}/{state.max_syntax_retries} FAILED: {error_msg}"
        ],
    }
