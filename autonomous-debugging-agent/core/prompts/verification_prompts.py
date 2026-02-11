def get_verification_prompt(patched_code: str, test_code: str | None):
    system_prompt = "Summarize verification results and potential remaining risks."
    tests_section = test_code or ""
    user_prompt = f"Patched code:\n{patched_code}\n\nTests:\n{tests_section}"
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
