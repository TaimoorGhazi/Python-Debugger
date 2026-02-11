def get_test_prompt(root_cause: str, patched_code: str):
    system_prompt = (
        "Write a complete pytest test file. "
        "Tests must fail on buggy code and pass on fixed code. "
        "Return Python code only."
    )
    user_prompt = f"Root cause:\n{root_cause}\n\nFixed code:\n{patched_code}"
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
