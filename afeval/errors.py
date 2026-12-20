"""Sort a failed attempt into one error class, from Lean's output."""
from __future__ import annotations

import re

CLASSES = [
    "correct",
    "wrong_statement",  # compiles and proves something, but not what was asked
    "incomplete",  # compiles with sorry
    "syntax_error",
    "unknown_identifier",  # hallucinated lemma, constant or namespace
    "type_error",
    "tactic_failed",
    "timeout",
    "refused",  # forbidden command in the code
    "no_code",
    "other_error",
]

SYNTAX = re.compile(r"unexpected (token|identifier|end of input)|expected '|expected term|parse error|unterminated", re.I)
UNKNOWN = re.compile(r"unknown (identifier|constant|namespace|declaration)|invalid field|unknown (tactic|attribute)|deprecated.*removed", re.I)
TYPE = re.compile(r"type mismatch|failed to synthesize|application type mismatch|function expected|ambiguous, possible interpretations|typeclass instance", re.I)
TACTIC = re.compile(
    r"unsolved goals|linarith failed|nlinarith failed|omega could not|omega.*failed|simp made no progress|"
    r"simp failed|ring failed|ring_nf failed|decide failed|tactic .* failed|failed to|The rfl tactic|"
    r"no goals|did not find instance of the pattern|motive is not type correct|maximum recursion|"
    r"norm_num failed|positivity failed|could not|Try this",
    re.I,
)


def classify(code: str | None, compiled, faithful: bool | None) -> str:
    """`compiled` is a CompileResult or None. `faithful` is None when it was not checked."""
    if code is None:
        return "no_code"
    if compiled.refused:
        return "refused"
    if compiled.timed_out:
        return "timeout"
    if compiled.proved:
        return "correct" if faithful is not False else "wrong_statement"
    if compiled.ok and compiled.sorry:
        return "incomplete"
    text = compiled.output
    # Parse errors come first: they usually cascade into other errors.
    if SYNTAX.search(text):
        return "syntax_error"
    if UNKNOWN.search(text):
        return "unknown_identifier"
    if TYPE.search(text):
        return "type_error"
    if TACTIC.search(text):
        return "tactic_failed"
    return "other_error"
