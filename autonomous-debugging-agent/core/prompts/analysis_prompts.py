def get_analysis_prompt(error_type: str, line_number: int, code_context: str, imports: list[str]):
    system_prompt = (
        "You analyze Python code bugs with technical precision. "
        "Explain what the code does, where the error occurs, and why it fails."
    )
    imports_text = "\n".join(imports)
    user_prompt = (
        f"Error type: {error_type}\n"
        f"Line number: {line_number}\n"
        f"Imports:\n{imports_text}\n\n"
        f"Code context:\n{code_context}"
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
