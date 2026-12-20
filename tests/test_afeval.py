import json
import subprocess
import sys
from pathlib import Path

import pytest

from afeval.errors import classify
from afeval.extract import extract_code, theorem_name
from afeval.lean import CompileResult, is_safe
from afeval.metrics import pass_at_k
from afeval.report import summarize
from afeval.run import evaluate

ROOT = Path(__file__).resolve().parent.parent


def test_pass_at_k_basics():
    assert pass_at_k(4, 0, 1) == 0.0
    assert pass_at_k(4, 4, 1) == 1.0
    assert pass_at_k(4, 1, 1) == pytest.approx(0.25)
    assert pass_at_k(4, 1, 4) == 1.0
    assert pass_at_k(10, 2, 2) == pytest.approx(1 - (8 * 7) / (10 * 9))


def test_pass_at_k_rejects_big_k():
    with pytest.raises(ValueError):
        pass_at_k(2, 1, 3)


def test_extract_code():
    text = "Here:\n```lean\nimport Mathlib\ntheorem a : True := trivial\n```\nDone"
    assert extract_code(text).startswith("import Mathlib")
    assert extract_code("no code here") is None
    assert extract_code("```lean4\ntheorem b : True := trivial") == "theorem b : True := trivial"
    two = "```lean\ntheorem a : True := trivial\n```\n```lean\ntheorem b : True := trivial\n```"
    assert theorem_name(extract_code(two)) == "b"


def test_theorem_name():
    assert theorem_name("theorem foo_bar (n : ℕ) : n = n := rfl") == "foo_bar"
    assert theorem_name("lemma baz : True := trivial") == "baz"
    assert theorem_name("example : True := trivial") is None


def test_is_safe():
    assert is_safe("import Mathlib\ntheorem a : 1 = 1 := by norm_num")
    assert not is_safe("#eval IO.println 1")
    assert not is_safe("run_cmd Lean.logInfo \"x\"")
    assert not is_safe("import Lean\ntheorem a : True := trivial")
    assert is_safe("import Mathlib.Tactic\ntheorem a : True := trivial")


def res(ok, sorry=False, output="", **kw):
    return CompileResult(ok, sorry, output, **kw)


@pytest.mark.parametrize(
    "code,compiled,faithful,expected",
    [
        (None, None, None, "no_code"),
        ("x", res(True), True, "correct"),
        ("x", res(True), False, "wrong_statement"),
        ("x", res(True, sorry=True), None, "incomplete"),
        ("x", res(False, output="error: unknown constant 'Nat.foo'"), None, "unknown_identifier"),
        ("x", res(False, output="error: unknown identifier 'foo'"), None, "unknown_identifier"),
        ("x", res(False, output="error: unsolved goals\n⊢ False"), None, "tactic_failed"),
        ("x", res(False, output="error: linarith failed to find a contradiction"), None, "tactic_failed"),
        ("x", res(False, output="error: type mismatch\n  h\nhas type"), None, "type_error"),
        ("x", res(False, output="error: unexpected token 'at'; expected term"), None, "syntax_error"),
        ("x", res(False, output="timeout", timed_out=True), None, "timeout"),
        ("x", res(False, output="refused", refused=True), None, "refused"),
        ("x", res(False, output="error: weird"), None, "other_error"),
    ],
)
def test_classify(code, compiled, faithful, expected):
    assert classify(code, compiled, faithful) == expected


PROBLEM = {"id": "P0", "lean_statement": "∀ n : ℕ, n = n"}


def test_evaluate_correct_and_wrong_statement():
    answer = "```lean\ntheorem t : ∀ n : ℕ, n = n := fun n => rfl\n```"
    calls = []

    def ok(code):
        calls.append(code)
        return res(True)

    row = evaluate(PROBLEM, answer, ok)
    assert row["error_class"] == "correct" and row["faithful"] is True
    assert "ref_check" in calls[1] and "exact t" in calls[1]

    def fail_check(code):
        return res("ref_check" not in code)

    assert evaluate(PROBLEM, answer, fail_check)["error_class"] == "wrong_statement"


def test_evaluate_no_code_and_failure():
    assert evaluate(PROBLEM, "sorry, I cannot", lambda c: res(True))["error_class"] == "no_code"
    answer = "```lean\ntheorem t : ∀ n : ℕ, n = n := by simp\n```"
    row = evaluate(PROBLEM, answer, lambda c: res(False, output="error: unsolved goals"))
    assert row["error_class"] == "tactic_failed" and row["faithful"] is None


def test_summarize():
    rows = []
    for pid, correct in [("A", [1, 0]), ("B", [0, 0])]:
        for i, c in enumerate(correct):
            rows.append(
                {"id": pid, "sample": i, "compiles": bool(c), "proved": bool(c), "error_class": "correct" if c else "tactic_failed"}
            )
    s = summarize(rows, {"A": "easy", "B": "hard"})
    assert s["n"] == 2
    assert s["correct_rate"] == pytest.approx(0.25)
    assert s["pass_at_k"][1] == pytest.approx(0.25)
    assert s["pass_at_k"][2] == pytest.approx(0.5)
    assert s["pass_by_level"]["easy"] == (1, 0.5)


def test_problems_are_well_formed():
    problems = json.loads((ROOT / "problems" / "problems.json").read_text(encoding="utf-8"))
    ids = [p["id"] for p in problems]
    assert len(ids) == len(set(ids)) >= 30
    for p in problems:
        assert {"id", "fr", "level", "lean_statement", "lean_proof"} <= p.keys()
        assert "sorry" not in p["lean_proof"]
        assert p["level"] in {"easy", "medium", "hard"}


def test_reference_file_is_in_sync():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_reference.py"), "--check"], check=True)
