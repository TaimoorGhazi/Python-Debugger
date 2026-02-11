from parsers.code_extractor import extract_context
from parsers.stack_trace_parser import parse_stack_trace


def test_extract_context_window():
    source = "\n".join([f"line {i}" for i in range(1, 101)])
    context, start, end = extract_context(source, 50, window=5)
    lines = context.splitlines()
    assert lines[0] == "line 45"
    assert lines[-1] == "line 55"
    assert start == 45
    assert end == 55


def test_stack_trace_parser():
    trace = 'Traceback (most recent call last):\n  File "app.py", line 12, in <module>\nValueError: bad'
    result = parse_stack_trace(trace)
    assert result["file_path"] == "app.py"
    assert result["line_number"] == 12
    assert result["error_type"] == "ValueError"
