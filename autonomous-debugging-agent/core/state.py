from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class FixProposal(BaseModel):
    name: str
    description: str
    patch: str  # legacy — kept for display
    search: Any = ""   # exact original code to find (str or List[str] for multi-location)
    replace: Any = ""  # replacement code (str or List[str] for multi-location)
    tradeoffs: str
    confidence: float


class DebugState(BaseModel):
    bug_report: Optional[str] = None
    error_type: Optional[str] = None
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    stack_trace: Optional[str] = None
    code_context: Optional[str] = None
    full_code: Optional[str] = None
    function_name: Optional[str] = None
    imports: List[str] = Field(default_factory=list)
    root_cause: Optional[str] = None
    fix_proposals: List[FixProposal] = Field(default_factory=list)
    selected_fix: Optional[FixProposal] = None
    patched_code: Optional[str] = None
    test_code: Optional[str] = None
    verification_result: Optional[Dict[str, Any]] = None
    iteration_count: int = 0
    proposal_index: int = 0          # Which proposal we're currently trying
    syntax_retry_count: int = 0      # Syntax retries for current proposal
    max_syntax_retries: int = 3      # Max syntax retries per proposal
    reentry_count: int = 0           # How many times we've re-entered to fix cascading errors
    max_reentries: int = 3           # Max re-entry passes (so up to 4 total fix rounds)
    pipeline_attempt: int = 0        # Which full pipeline retry we're on (0 = first attempt)
    max_pipeline_retries: int = 2    # How many times to retry the whole pipeline with fresh proposals
    success: bool = False
    messages: List[str] = Field(default_factory=list)
