"""UDFs for the arborist hazard memos app: pure Python, no table imports."""

import re

import pixeltable as pxt

# Defect words an arborist says in a memo, mapped to the label vocabulary of the Excel sheet.
DEFECT_PATTERNS = {
    'cavity': r'\bcavit(y|ies)\b|\bhollow\b',
    'dead limb': r'\bdead (limb|branch)\b|\bdeadwood\b',
    'crack': r'\bcrack(s|ed)?\b|\bsplit\b',
    'included bark': r'\bincluded bark\b',
    'lean': r'\blean(s|ing)?\b',
    'decay': r'\bdecay\b|\brot\b|\bfung(us|i)\b',
    'root damage': r'\broots?\b.*\blift',
}


@pxt.udf
def suggest_defects(text: str) -> list[str]:
    """Pre-label for the reviewer: the defect words the memo mentions (negations like 'no visible decay' skipped)."""
    low = text.lower()
    found = []
    for name, pat in DEFECT_PATTERNS.items():
        m = re.search(pat, low)
        if m and not re.search(r'\bno (visible )?$', low[max(0, m.start() - 12) : m.start()]):
            found.append(name)
    return found
