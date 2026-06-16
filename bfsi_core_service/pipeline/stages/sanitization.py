# pipeline/stages/sanitization.py

import re

def strip_unsafe_content(text: str) -> str:
    """Strips HTML tags and normalizes whitespace."""
    clean_text = re.sub(r'<[^>]+>', '', text)
    clean_text = re.sub(r'\s+', ' ', clean_text).strip()
    return clean_text