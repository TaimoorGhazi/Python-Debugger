"""
Professional output formatter for debugging results
"""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax
from rich.markdown import Markdown
from rich import box
from rich.text import Text


console = Console()


def format_debug_result(result: dict):
    """Format debugging results in a professional, readable way"""

    # Header
    console.print("\n")
    console.print("=" * 80, style="bold cyan")
    console.print("🔍 AUTONOMOUS DEBUGGING AGENT - ANALYSIS REPORT", style="bold cyan", justify="center")
    console.print("=" * 80, style="bold cyan")
    console.print()

    # 1. Bug Summary
    _print_bug_summary(result)

    # 2. Root Cause Analysis
    _print_root_cause(result)

    # 3. Fix Proposals
    _print_fix_proposals(result)

    # 4. Selected Fix
    _print_selected_fix(result)

    # 5. Verification Results
    _print_verification(result)

    # 6. Generated Tests
    _print_tests(result)

    # Footer
    _print_footer(result)


def _print_bug_summary(result: dict):
    """Print bug summary section"""
    console.print(Panel.fit(
        f"[bold red]{result.get('error_type', 'Unknown Error')}[/bold red]\n"
        f"📁 File: [cyan]{result.get('file_path', 'Unknown')}[/cyan]\n"
        f"📍 Line: [yellow]{result.get('line_number', 'Unknown')}[/yellow]\n"
        f"🔧 Function: [green]{result.get('function_name', 'Unknown')}[/green]",
        title="🐛 Bug Summary",
        border_style="red"
    ))
    console.print()


def _print_root_cause(result: dict):
    """Print root cause analysis"""
    root_cause = result.get('root_cause', 'No analysis available')
    console.print(Panel(
        Markdown(root_cause),
        title="🔎 Root Cause Analysis",
        border_style="yellow"
    ))
    console.print()


def _print_fix_proposals(result: dict):
    """Print all fix proposals in a table"""
    proposals = result.get('fix_proposals', [])

    if not proposals:
        return

    console.print("[bold]💡 Fix Proposals[/bold]\n", style="cyan")

    table = Table(show_header=True, header_style="bold magenta", box=box.ROUNDED)
    table.add_column("#", style="dim", width=3)
    table.add_column("Fix Name", style="cyan", width=25)
    table.add_column("Description", width=50)
    table.add_column("Confidence", justify="center", width=10)

    for idx, proposal in enumerate(proposals, 1):
        confidence = proposal.get('confidence', 0)
        confidence_str = f"{confidence:.0%}"

        # Color code confidence
        if confidence >= 0.8:
            conf_style = "green"
        elif confidence >= 0.6:
            conf_style = "yellow"
        else:
            conf_style = "red"

        table.add_row(
            str(idx),
            proposal.get('name', 'Unknown'),
            proposal.get('description', 'No description'),
            f"[{conf_style}]{confidence_str}[/{conf_style}]"
        )

    console.print(table)
    console.print()


def _print_selected_fix(result: dict):
    """Print the selected fix with code"""
    selected = result.get('selected_fix')
    patched_code = result.get('patched_code', '')

    if not selected:
        return

    console.print(Panel.fit(
        f"[bold green]✓ {selected.get('name', 'Unknown Fix')}[/bold green]\n"
        f"{selected.get('description', 'No description')}\n\n"
        f"[yellow]⚠️ Tradeoffs:[/yellow] {selected.get('tradeoffs', 'None')}\n"
        f"[cyan]Confidence:[/cyan] {selected.get('confidence', 0):.0%}",
        title="✨ Selected Fix",
        border_style="green"
    ))
    console.print()

    # Show the patched code
    if patched_code:
        console.print("[bold]📝 Patched Code:[/bold]", style="green")
        syntax = Syntax(patched_code, "python", theme="monokai", line_numbers=True)
        console.print(Panel(syntax, border_style="green"))
        console.print()


def _print_verification(result: dict):
    """Print verification results"""
    verification = result.get('verification_result', {})

    if not verification:
        return

    original = verification.get('original', {})
    patched = verification.get('patched', {})

    table = Table(show_header=True, header_style="bold cyan", box=box.ROUNDED)
    table.add_column("Version", style="bold", width=15)
    table.add_column("Status", justify="center", width=10)
    table.add_column("Output", width=60)

    # Original code result
    orig_code = original.get('returncode', 1)
    orig_status = "❌ Failed" if orig_code != 0 else "✅ Passed"
    orig_style = "red" if orig_code != 0 else "green"
    orig_output = original.get('stderr', '') or original.get('stdout', '') or "No output"
    
    # Truncate output if too long
    if len(orig_output) > 200:
        orig_output = orig_output[:197] + "..."

    table.add_row(
        "Original Code",
        f"[{orig_style}]{orig_status}[/{orig_style}]",
        orig_output
    )

    # Patched code result
    note = verification.get('note')
    patch_code = patched.get('returncode', 1)
    if patch_code == 0:
        patch_status = "✅ Passed"
        patch_style = "green"
    elif note == "error_changed":
        patch_status = "⚠️ Fixed*"
        patch_style = "yellow"
    elif note == "environment_issue":
        patch_status = "⚠️ Env*"
        patch_style = "yellow"
    else:
        patch_status = "❌ Failed"
        patch_style = "red"
    patch_output = patched.get('stderr', '') or patched.get('stdout', '') or "No errors - Fix successful!"

    if len(patch_output) > 200:
        patch_output = patch_output[:197] + "..."

    table.add_row(
        "Patched Code",
        f"[{patch_style}]{patch_status}[/{patch_style}]",
        patch_output
    )

    console.print("[bold]🧪 Verification Results[/bold]\n", style="cyan")
    console.print(table)
    if note == "error_changed":
        console.print("  [yellow]*[/yellow] [dim]Original bug was fixed. A different (unrelated) error remains in the code.[/dim]")
    elif note == "environment_issue":
        console.print("  [yellow]*[/yellow] [dim]Both versions fail with the same import error (environment issue, not code problem).[/dim]")
    console.print()


def _print_tests(result: dict):
    """Print generated tests"""
    test_code = result.get('test_code', '')

    if not test_code:
        return

    console.print("[bold]📋 Generated Test Suite[/bold]\n", style="cyan")

    # Clean up the test code (remove language markers)
    clean_test = test_code.replace('python\n', '').replace('```python', '').replace('```', '').strip()

    syntax = Syntax(clean_test, "python", theme="monokai", line_numbers=True)
    console.print(Panel(syntax, title="Test Cases", border_style="cyan"))
    console.print()


def _print_footer(result: dict):
    """Print footer with summary"""
    success = result.get('success', False)
    iterations = result.get('iteration_count', 0)
    reentries = result.get('reentry_count', 0)
    pipeline_attempt = result.get('pipeline_attempt', 0)

    if success:
        status_text = Text()
        status_text.append("✅ ", style="bold green")
        status_text.append("DEBUGGING SUCCESSFUL", style="bold green")
        detail = f" (Completed in {iterations} iteration{'s' if iterations != 1 else ''}"
        if pipeline_attempt:
            detail += f", {pipeline_attempt} pipeline retr{'ies' if pipeline_attempt != 1 else 'y'}"
        if reentries:
            detail += f", {reentries} re-entr{'ies' if reentries != 1 else 'y'}"
        detail += ")"
        status_text.append(detail, style="dim")
        
        console.print(Panel(status_text, border_style="green"))
    else:
        status_text = Text()
        status_text.append("❌ ", style="bold red")
        status_text.append("DEBUGGING FAILED", style="bold red")
        detail = f" (Stopped after {iterations} iterations"
        if pipeline_attempt:
            detail += f", {pipeline_attempt} pipeline retr{'ies' if pipeline_attempt != 1 else 'y'}"
        if reentries:
            detail += f", {reentries} re-entr{'ies' if reentries != 1 else 'y'}"
        detail += ")"
        status_text.append(detail, style="dim")
        
        console.print(Panel(status_text, border_style="red"))
    
    console.print("\n")
