from __future__ import annotations

import re
from typing import Any, Dict, List

from core.state import DebugState, FixProposal
from core.prompts.fix_prompts import get_fix_prompt
from llm.groq_client import groq_client
from utils.logger import get_logger

logger = get_logger()


def _fuzzy_line_match(source_line: str, target_line: str) -> bool:
    """Check if two code lines match, allowing for minor differences."""
    if source_line == target_line:
        return True
    # Remove inline comments for comparison
    s = source_line.split('#')[0].rstrip()
    t = target_line.split('#')[0].rstrip()
    if s and t and s == t:
        return True
    # Containment for longer lines (handles truncation / extra chars)
    if len(t) > 15 and t in source_line:
        return True
    if len(s) > 15 and s in target_line:
        return True
    return False


def _indent_align(source_first_line: str, replace_text: str) -> list:
    """
    Align replacement text indentation to match the source code's indentation.
    Computes the offset between the source's indent and the replacement's indent,
    then shifts every replacement line by that offset.
    """
    source_indent = len(source_first_line) - len(source_first_line.lstrip())
    replace_lines = replace_text.splitlines()
    # Find the indentation of the first non-blank replacement line
    replace_indent = 0
    for rl in replace_lines:
        if rl.strip():
            replace_indent = len(rl) - len(rl.lstrip())
            break
    offset = source_indent - replace_indent
    if offset == 0:
        return replace_lines
    adjusted = []
    for rl in replace_lines:
        if rl.strip():
            current = len(rl) - len(rl.lstrip())
            new_indent = max(0, current + offset)
            adjusted.append(" " * new_indent + rl.lstrip())
        else:
            adjusted.append("")
    return adjusted


def _match_by_anchors(code_lines: list, search: str, replace: str) -> str | None:
    """
    Anchor-based fuzzy matching: find the first and last lines of the search
    text in the source, then replace everything between them (inclusive).
    Handles LLM omitting comments, wrong indentation, minor typos.
    """
    search_lines = [l.strip() for l in search.splitlines() if l.strip()]
    if len(search_lines) < 2:
        return None

    first_target = search_lines[0]
    last_target = search_lines[-1]

    # Find first anchor in source
    start_idx = None
    for i, line in enumerate(code_lines):
        if _fuzzy_line_match(line.strip(), first_target):
            start_idx = i
            break
    if start_idx is None:
        return None

    # Find last anchor in source (searching forward from start)
    end_idx = None
    for i in range(len(code_lines) - 1, start_idx - 1, -1):
        if _fuzzy_line_match(code_lines[i].strip(), last_target):
            end_idx = i + 1  # exclusive
            break
    if end_idx is None or end_idx <= start_idx:
        return None

    # Calculate indentation offset between source and replacement
    source_indent = len(code_lines[start_idx]) - len(code_lines[start_idx].lstrip())
    replace_lines = replace.splitlines()
    replace_indent = 0
    for rl in replace_lines:
        if rl.strip():
            replace_indent = len(rl) - len(rl.lstrip())
            break
    indent_offset = source_indent - replace_indent

    # Apply indentation offset to all replacement lines
    adjusted = []
    for rl in replace_lines:
        if rl.strip():
            current = len(rl) - len(rl.lstrip())
            new_indent = max(0, current + indent_offset)
            adjusted.append(" " * new_indent + rl.lstrip())
        else:
            adjusted.append("")

    logger.info(f"Anchor match: replacing source lines {start_idx + 1}-{end_idx} with {len(adjusted)} replacement lines")
    patched = code_lines[:start_idx] + adjusted + code_lines[end_idx:]
    return "\n".join(patched)


def _apply_search_replace(full_code: str, search: str, replace: str) -> str | None:
    """
    Apply a search-and-replace fix to the full source code.
    Uses multiple strategies with increasing fuzziness.
    """
    if not search or not full_code:
        return None

    # Strategy 1: Direct substring match (best case — indentation already correct)
    if search in full_code:
        return full_code.replace(search, replace, 1)

    code_lines = full_code.splitlines()

    # Strategy 2: Line-by-line match stripping trailing whitespace
    search_lines = [line.rstrip() for line in search.splitlines()]
    for start in range(len(code_lines)):
        window = [line.rstrip() for line in code_lines[start : start + len(search_lines)]]
        if window == search_lines:
            replace_lines = _indent_align(code_lines[start], replace)
            patched = code_lines[:start] + replace_lines + code_lines[start + len(search_lines):]
            return "\n".join(patched)

    # Strategy 3: Strip all whitespace, skip blank lines
    search_stripped = [line.strip() for line in search.splitlines() if line.strip()]
    for start in range(len(code_lines)):
        window = [line.strip() for line in code_lines[start : start + len(search_stripped) + 5] if line.strip()]
        if len(window) >= len(search_stripped):
            window_slice = window[:len(search_stripped)]
            if window_slice == search_stripped:
                end = start
                matched = 0
                while end < len(code_lines) and matched < len(search_stripped):
                    if code_lines[end].strip():
                        matched += 1
                    end += 1
                # Use first non-blank source line for indentation reference
                ref_line = code_lines[start]
                for k in range(start, end):
                    if code_lines[k].strip():
                        ref_line = code_lines[k]
                        break
                replace_lines = _indent_align(ref_line, replace)
                patched = code_lines[:start] + replace_lines + code_lines[end:]
                return "\n".join(patched)

    # Strategy 4: Anchor-based matching (first + last line fuzzy)
    result = _match_by_anchors(code_lines, search, replace)
    if result:
        return result

    logger.warning(f"Could not find search text in source code. Search text (first 100 chars): {search[:100]!r}")
    return None


def run_fix_generator(state: DebugState) -> Dict[str, Any]:
    """Generate fix proposals - calls LLM ONLY once (when fix_proposals is empty)."""

    # If we already have proposals, skip the LLM call entirely
    if state.fix_proposals:
        logger.info(f"Reusing existing {len(state.fix_proposals)} proposals (no LLM call)")
        return {}

    if not state.root_cause or not state.code_context:
        return {}

    logger.info("Generating fix proposals via LLM...")
    messages = get_fix_prompt(state.root_cause, state.code_context, state.full_code or "")
    response = groq_client.chat_completion(messages, json_mode=True)
    try:
        payload = groq_client.parse_json_response(response)
    except (ValueError, Exception) as e:
        logger.warning(f"Failed to parse LLM fix response: {e}")
        return {"fix_proposals": []}

    # Handle both formats: direct list or wrapped in a dict key
    if isinstance(payload, dict):
        items = []
        for value in payload.values():
            if isinstance(value, list):
                items = value
                break
        if not items:
            items = [payload]
    elif isinstance(payload, list):
        items = payload
    else:
        items = []

    proposals: List[FixProposal] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        raw_search = item.get("search", "")
        raw_replace = item.get("replace", item.get("patch", ""))
        # patch field is str-only (display); join arrays for display
        if isinstance(raw_replace, list):
            patch_display = "\n".join(raw_replace)
        else:
            patch_display = raw_replace
        proposals.append(
            FixProposal(
                name=item.get("name", "Fix"),
                description=item.get("description", ""),
                patch=patch_display,
                search=raw_search,
                replace=raw_replace,
                tradeoffs=item.get("tradeoffs", ""),
                confidence=float(item.get("confidence", 0.5)),
            )
        )
    proposals.sort(key=lambda p: p.confidence, reverse=True)
    logger.info(f"Generated {len(proposals)} fix proposals")

    return {
        "fix_proposals": proposals,
    }


def run_select_proposal(state: DebugState) -> Dict[str, Any]:
    """Select the current proposal based on proposal_index. No LLM call."""
    proposals = state.fix_proposals
    idx = state.proposal_index

    if not proposals or idx >= len(proposals):
        logger.warning(f"No more proposals to try (index {idx} / {len(proposals)})")
        return {"success": False, "patched_code": None}

    selected = proposals[idx]
    logger.info(
        f"Trying proposal {idx + 1}/{len(proposals)}: '{selected.name}' (confidence: {selected.confidence * 100:.0f}%)"
    )

    patched_code = None
    if state.full_code and selected.search and selected.replace:
        # Normalize to lists for uniform handling (supports multi-location patches)
        searches = selected.search if isinstance(selected.search, list) else [selected.search]
        replaces = selected.replace if isinstance(selected.replace, list) else [selected.replace]

        if len(searches) != len(replaces):
            logger.warning(f"search/replace array length mismatch ({len(searches)} vs {len(replaces)}). Skipping.")
        else:
            patched_code = state.full_code
            for i, (s, r) in enumerate(zip(searches, replaces)):
                result = _apply_search_replace(patched_code, s, r)
                if result:
                    patched_code = result
                    logger.info(f"Applied search/replace pair {i+1}/{len(searches)} ({len(patched_code)} chars)")
                else:
                    logger.warning(f"Search/replace pair {i+1}/{len(searches)} failed — text not found. Keeping partial patch.")
                    # Keep whatever we've patched so far (partial fix may still help)
                    break


    return {
        "selected_fix": selected,
        "patched_code": patched_code,
        "syntax_retry_count": 0,
    }
