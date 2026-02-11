from execution.code_executor import execute_code


def test_execute_code_success():
    result = execute_code("print('ok')")
    assert result.returncode == 0
    assert "ok" in result.stdout


def test_execute_code_failure():
    result = execute_code("raise ValueError('boom')")
    assert result.returncode != 0
