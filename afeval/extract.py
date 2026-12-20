"""Pull Lean code and the theorem name out of a model answer."""
from __future__ import annotations

import re

FENCE = re.compile(r"```[ \t]*(?:lean4?|Lean4?)?[ \t]*\n(.*?)```", re.S)
OPEN_FENCE = re.compile(r"```[ \t]*(?:lean4?|Lean4?)[ \t]*\n(.*)", re.S)
THEOREM = re.compile(r"^[ \t]*(?:theorem|lemma)[ \t]+([^\s:(\[{]+)", re.M)


def extract_code(text: str) -> str | None:
    """Last fenced block. If the fence was never closed (cut-off answer), take the rest."""
    blocks = FENCE.findall(text)
    if blocks:
        return blocks[-1].strip()
    m = OPEN_FENCE.search(text)
    return m.group(1).strip() if m else None


def theorem_name(code: str) -> str | None:
    names = THEOREM.findall(code)
    return names[-1] if names else None
