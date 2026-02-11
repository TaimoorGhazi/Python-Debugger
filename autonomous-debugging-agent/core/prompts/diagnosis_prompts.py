def get_diagnosis_prompt(analysis: str):
    system_prompt = (
        "Identify the root cause of the bug. "
        "Provide a concise 2-3 sentence explanation and a category label."
    )
    user_prompt = f"Analysis:\n{analysis}\n\nReturn: <category> - <explanation>"
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
