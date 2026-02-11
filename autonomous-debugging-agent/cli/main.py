from __future__ import annotations

import json
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel

from cli.formatter import format_debug_result
from core.config import settings
from core.graph import debug_workflow
from core.state import DebugState


console = Console()


def _load_bug_report(text: str | None, file_path: str | None) -> str:
    if text:
        return text
    if file_path:
        return Path(file_path).read_text(encoding="utf-8")
    raise click.UsageError("Provide --bug-report or --bug-report-file")


@click.command()
@click.option("--bug-report", type=str, help="Bug report text")
@click.option("--bug-report-file", type=click.Path(exists=True), help="File with bug report")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON instead of formatted report")
def cli(bug_report: str | None, bug_report_file: str | None, output_json: bool = False):
    report = _load_bug_report(bug_report, bug_report_file)
    state = DebugState(
        bug_report=report,
        max_pipeline_retries=settings.max_pipeline_retries,
    )
    result = debug_workflow.invoke(state)

    # Convert result to JSON-serializable format
    result_dict = result
    if hasattr(result, 'model_dump'):
        result_dict = result.model_dump()
    elif isinstance(result, dict):
        # Convert any Pydantic models in the dict to dicts
        result_dict = {}
        for key, value in result.items():
            if hasattr(value, 'model_dump'):
                result_dict[key] = value.model_dump()
            elif isinstance(value, list):
                result_dict[key] = [
                    item.model_dump() if hasattr(item, 'model_dump') else item
                    for item in value
                ]
            else:
                result_dict[key] = value

    # Use the new professional formatter
    format_debug_result(result_dict)


if __name__ == "__main__":
    cli()
