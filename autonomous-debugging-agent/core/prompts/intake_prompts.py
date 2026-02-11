def get_intake_prompt(bug_report: str):
    system_prompt = (
        "You extract structured error information from bug reports. "
        "Return strict JSON with keys: error_type, file_path, line_number, stack_trace."
    )
    user_prompt = f"Bug report:\n{bug_report}\n\nReturn JSON only."
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
