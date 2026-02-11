def get_fix_prompt(root_cause: str, code_context: str, full_code: str = ""):
    system_prompt = (
        "You are an expert Python debugger. You will be given a buggy Python source file, "
        "the root cause analysis, and relevant code context.\n\n"
        "Generate 2-3 different fix approaches.\n\n"
        "Return a JSON object with a 'fixes' key containing an array. "
        "Each element MUST have these fields:\n"
        "- name: short name for the fix\n"
        "- description: what the fix does\n"
        "- search: the EXACT original lines from the source file that need to be replaced "
        "(copy them character-for-character, preserving indentation)\n"
        "- replace: the replacement lines that fix the bug "
        "(must be syntactically valid Python with correct indentation)\n"
        "- tradeoffs: any downsides or considerations\n"
        "- confidence: float 0.0-1.0\n\n"
        "CRITICAL RULES:\n"
        "1. 'search' must be an EXACT substring of the original source file\n"
        "2. 'replace' must be valid Python code with correct indentation\n"
        "3. Include enough context in 'search' to be unique (2-5 lines)\n"
        "4. Newlines in search/replace should be encoded as \\n in the JSON string\n"
        "5. Return ONLY the JSON object, no other text\n"
        "6. If the same bug pattern appears in MULTIPLE separate functions/locations, "
        "provide 'search' and 'replace' as ARRAYS of strings (one element per location). "
        "Each search[i] pairs with replace[i]. Example:\n"
        '   "search": ["def foo():\\n    x.attr", "def bar():\\n    y.attr"],\n'
        '   "replace": ["def foo():\\n    if x:\\n        x.attr", "def bar():\\n    if y:\\n        y.attr"]\n'
        "   This ensures each location is fixed independently without deleting surrounding code.\n"
        "7. NEVER merge two separate functions into one search/replace block — that deletes code. "
        "Use arrays (Rule 6) instead.\n"
        "8. CRITICAL: Before generating fixes, SCAN the entire source file for ALL locations "
        "that have the same bug pattern (e.g., same unsafe key access, same missing None check). "
        "Your HIGHEST confidence proposal MUST fix ALL affected locations using search/replace arrays. "
        "If you only fix the one line in the traceback, the same error will just move to the next function."
    )
    user_prompt = (
        f"Root cause:\n{root_cause}\n\n"
        f"Code context:\n{code_context}\n\n"
    )
    if full_code:
        user_prompt += f"Full source file:\n{full_code}\n\n"
    user_prompt += "Return JSON only."
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
