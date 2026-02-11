from __future__ import annotations

from langgraph.graph import END, StateGraph

from agents.analyzer_agent import run_analyzer
from agents.diagnoser_agent import run_diagnoser
from agents.fix_generator_agent import run_fix_generator, run_select_proposal
from agents.intake_agent import run_intake
from agents.syntax_validator_agent import run_syntax_validator
from agents.test_generator_agent import run_test_generator
from agents.verifier_agent import run_verifier
from core.config import settings
from core.state import DebugState
from parsers.stack_trace_parser import parse_stack_trace
from utils.logger import get_logger

# Ignore this this is just for later
#  So ignore this comment

# Bottom Line
# ~15-20 runs per day with the 70B model on free tier
# ~30+ runs per day with the 8B model
# For open source users, that's reasonable for debugging work — most people won't debug more than 10-15 bugs in a day


logger = get_logger()


# ---------------------------------------------------------------------------
# Routing functions
# ---------------------------------------------------------------------------

def after_syntax_check(state: DebugState) -> str:
    """
    After syntax validation, decide what to do:
    - "verify"         : syntax was valid  -> proceed to verification
    - "retry_syntax"   : syntax failed but we have retries left -> try auto-format again
    - "next_proposal"  : syntax retries exhausted -> move to next proposal
    - "exhausted"      : no more proposals at all -> give up
    """
    proposals = state.fix_proposals
    idx = state.proposal_index
    retries = state.syntax_retry_count

    # If syntax_retry_count was NOT incremented by the validator, syntax passed
    # (validator only increments on failure)
    prev_retries = retries  # current value after validator ran

    # Syntax passed if patched_code is valid (validator doesn't bump retry on success)
    # We can detect this: if retry count didn't change from what select_proposal set (0)
    # OR the validator returned without bumping it.
    # Simpler: just re-check syntax here quickly
    # If patched_code is None (search/replace failed entirely), skip immediately
    # — no point burning syntax retries on nothing.
    if not state.patched_code:
        if idx + 1 < len(proposals):
            logger.info(f"Router: no patched code, skipping to proposal {idx + 2}/{len(proposals)}")
            return "next_proposal"
        logger.info("Router: no patched code and no proposals left")
        return "exhausted"

    from agents.syntax_validator_agent import validate_python_syntax
    is_valid, _ = validate_python_syntax(state.patched_code or "")

    if is_valid:
        logger.info("Router: syntax valid -> verify")
        return "verify"

    # Syntax failed — do we have retries left?
    if retries < state.max_syntax_retries:
        logger.info(f"Router: syntax retry {retries}/{state.max_syntax_retries} for proposal {idx + 1}")
        return "retry_syntax"

    # Syntax retries exhausted — try next proposal
    if idx + 1 < len(proposals):
        logger.info(f"Router: syntax retries exhausted, moving to proposal {idx + 2}/{len(proposals)}")
        return "next_proposal"

    # All proposals exhausted
    logger.info("Router: all proposals exhausted after syntax failures")
    return "exhausted"


def after_verification(state: DebugState) -> str:
    """
    After verification, decide what to do:
    - "success"        : fix works cleanly! -> generate tests
    - "reentry"        : error changed (original bug fixed but new error) -> re-enter pipeline
    - "next_proposal"  : fix didn't work -> try next proposal
    - "exhausted"      : no more proposals -> give up
    """
    note = (state.verification_result or {}).get("note")

    if state.success:
        # If the error just changed (not a clean pass), try re-entering the pipeline
        if note == "error_changed" and state.reentry_count < state.max_reentries:
            logger.info(
                f"Router: error changed -- re-entering pipeline to fix new error "
                f"(reentry {state.reentry_count + 1}/{state.max_reentries})"
            )
            return "reentry"
        logger.info("Router: verification passed!")
        return "success"

    proposals = state.fix_proposals
    idx = state.proposal_index

    if idx + 1 < len(proposals):
        logger.info(f"Router: verification failed, moving to proposal {idx + 2}/{len(proposals)}")
        return "next_proposal"

    logger.info("Router: all proposals exhausted after verification failures")
    return "exhausted"


def bump_proposal(state: DebugState) -> dict:
    """Move to the next proposal and reset syntax retry counter."""
    new_idx = state.proposal_index + 1
    logger.info(f"Bumping to proposal index {new_idx}")
    return {
        "proposal_index": new_idx,
        "syntax_retry_count": 0,
        "iteration_count": state.iteration_count + 1,
    }


def pipeline_retry(state: DebugState) -> dict:
    """
    Full pipeline retry: all proposals were exhausted and nothing worked.
    Reset fix-related state and go back through analyze → diagnose → fix
    to get completely fresh proposals from the LLM.
    """
    new_attempt = state.pipeline_attempt + 1
    logger.info(
        f"\n{'='*60}\n"
        f"🔄 PIPELINE RETRY {new_attempt}/{state.max_pipeline_retries}\n"
        f"   All proposals exhausted — requesting fresh LLM proposals...\n"
        f"{'='*60}"
    )
    return {
        # Keep: bug_report, full_code, error_type, file_path, line_number,
        #        stack_trace, code_context, imports (the original bug info stays)
        # Reset everything related to fix generation
        "fix_proposals": [],
        "selected_fix": None,
        "patched_code": None,
        "test_code": None,
        "verification_result": None,
        "root_cause": None,
        "function_name": None,
        "success": False,
        "proposal_index": 0,
        "syntax_retry_count": 0,
        "reentry_count": 0,
        "pipeline_attempt": new_attempt,
        "iteration_count": state.iteration_count + 1,
    }


def after_pipeline_retry(state: DebugState) -> str:
    """
    After the pipeline_retry node, decide whether to actually retry
    or give up for good.
    """
    if state.pipeline_attempt <= state.max_pipeline_retries:
        logger.info(f"Router: pipeline retry {state.pipeline_attempt}/{state.max_pipeline_retries} → re-analyzing")
        return "retry"
    logger.info("Router: max pipeline retries exhausted — giving up")
    return "give_up"


def reentry_with_patched(state: DebugState) -> dict:
    """
    Re-entry: the original bug was fixed but the patched code has a NEW error.
    Take the patched code, extract the new error info, and reset the pipeline
    so it goes through analyze -> diagnose -> fix again on the patched code.
    """
    verification = state.verification_result or {}
    patched_result = verification.get("patched", {})
    new_stderr = patched_result.get("stderr", "")

    # Parse the new error from the patched code's stderr
    trace_info = parse_stack_trace(new_stderr)
    new_line = trace_info.get("line_number")
    if new_line and new_line > 1:
        new_line -= 1  # Adjust for coding header prepended by code_executor

    new_count = state.reentry_count + 1
    logger.info(
        f"=== RE-ENTRY #{new_count}/{state.max_reentries} === "
        f"New error: {trace_info.get('error_type', 'unknown')}. Re-fixing..."
    )

    return {
        "bug_report": (
            f"Re-entry fix (attempt #{new_count}): The previous fix resolved the original error "
            f"but introduced a new error.\n\n"
            f"New error type: {trace_info.get('error_type', 'Unknown')}\n"
            f"New error line: {new_line or 'unknown'}\n\n"
            f"Full traceback:\n{new_stderr}\n\n"
            f"IMPORTANT: The full source code is provided. You must fix ALL occurrences of this "
            f"bug pattern, not just one location. If the same key/attribute access pattern appears "
            f"in multiple functions, fix every single one using the search/replace array format."
        ),
        "full_code": state.patched_code,
        "error_type": trace_info.get("error_type"),
        "line_number": new_line,
        "stack_trace": new_stderr,
        "code_context": None,
        "function_name": None,
        "root_cause": None,
        "fix_proposals": [],
        "selected_fix": None,
        "patched_code": None,
        "test_code": None,
        "verification_result": None,
        "success": False,
        "proposal_index": 0,
        "syntax_retry_count": 0,
        "reentry_count": new_count,
        "iteration_count": state.iteration_count + 1,
    }


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def create_debug_graph():
    graph = StateGraph(DebugState)

    # Nodes
    graph.add_node("intake", run_intake)
    graph.add_node("analyze", run_analyzer)
    graph.add_node("diagnose", run_diagnoser)
    graph.add_node("fix", run_fix_generator)           # LLM call (only first time)
    graph.add_node("select_proposal", run_select_proposal)  # Pick proposal[idx]
    graph.add_node("syntax_validator", run_syntax_validator)
    graph.add_node("verify", run_verifier)
    graph.add_node("test", run_test_generator)
    graph.add_node("bump_proposal", bump_proposal)      # Move to next proposal
    graph.add_node("reentry", reentry_with_patched)       # Re-enter pipeline for cascading errors
    graph.add_node("pipeline_retry", pipeline_retry)      # Full pipeline retry with fresh proposals

    # Linear chain: intake -> analyze -> diagnose -> fix -> select_proposal
    graph.set_entry_point("intake")
    graph.add_edge("intake", "analyze")
    graph.add_edge("analyze", "diagnose")
    graph.add_edge("diagnose", "fix")
    graph.add_edge("fix", "select_proposal")

    # select_proposal -> syntax_validator
    graph.add_edge("select_proposal", "syntax_validator")

    # After syntax validation: verify / retry syntax / next proposal / pipeline retry
    graph.add_conditional_edges(
        "syntax_validator",
        after_syntax_check,
        {
            "verify": "verify",
            "retry_syntax": "syntax_validator",   # Re-run auto-format + check
            "next_proposal": "bump_proposal",
            "exhausted": "pipeline_retry",        # → pipeline retry gate instead of END
        },
    )

    # After verification: success / reentry (error changed) / next proposal / pipeline retry
    graph.add_conditional_edges(
        "verify",
        after_verification,
        {
            "success": "test",
            "reentry": "reentry",
            "next_proposal": "bump_proposal",
            "exhausted": "pipeline_retry",        # → pipeline retry gate instead of END
        },
    )

    # pipeline_retry → conditional: retry or give up
    graph.add_conditional_edges(
        "pipeline_retry",
        after_pipeline_retry,
        {
            "retry": "analyze",    # Fresh analysis → diagnosis → new proposals
            "give_up": END,        # All retries exhausted, truly done
        },
    )

    # bump_proposal -> select_proposal (try the next one)
    graph.add_edge("bump_proposal", "select_proposal")

    # reentry -> analyze (skip intake, we already extracted error info)
    graph.add_edge("reentry", "analyze")

    # test -> done
    graph.add_edge("test", END)

    return graph.compile()


debug_workflow = create_debug_graph()
