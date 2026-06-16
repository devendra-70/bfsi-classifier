# pipeline/stages/anonymization.py

import re
from typing import Tuple


def mask_pii_entities(text: str) -> Tuple[str, bool]:
    """Replaces sensitive numeric artifacts with safe tokens."""
    masked_text = text
    mask_occurred = False

    # Aadhaar (12 digits, optional formatting)
    aadhaar_pattern = re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}\b')
    if aadhaar_pattern.search(masked_text):
        masked_text = aadhaar_pattern.sub('[AADHAAR_MASKED]', masked_text)
        mask_occurred = True

    # Account Numbers (9-18 digits)
    account_pattern = re.compile(r'\b\d{9,18}\b')
    if account_pattern.search(masked_text):
        masked_text = account_pattern.sub('[ACCOUNT_MASKED]', masked_text)
        mask_occurred = True

    return masked_text, mask_occurred