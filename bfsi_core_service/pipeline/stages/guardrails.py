# pipeline/stages/guardrails.py

import re

INJECTION_HEURISTICS = [
    r"ignore prior instructions",
    r"ignore previous instructions",
    r"system prompt",
    r"bypass rules",
    r"sudo "
]

def verify_prompt_safety(text: str) -> bool:
    """Returns True if safe, False if jailbreak intent is detected."""
    normalized_text = text.lower()
    for pattern in INJECTION_HEURISTICS:
        if re.search(pattern, normalized_text):
            return False
    return True