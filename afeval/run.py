"""Run one model on all problems and write one JSON line per sample.

    python -m afeval.run --model leanstral --project ../mathlib-project -n 4
"""
from __future__ import annotations

import argparse
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import llm
from .errors import classify
from .extract import extract_code, theorem_name
from .lean import CompileResult, compile_lean

ROOT = Path(__file__).resolve().parent.parent


def check_faithful(code: str, statement: str, compile_fn) -> bool | None:
    """Does the reference statement follow from the model's theorem?

    One direction only: a model theorem that is stronger than the reference still passes,
    a weaker or different one fails. Returns None if the theorem name cannot be found.
    """
    name = theorem_name(code)
    if name is None:
        return None
    check = (
        f"\n\ntheorem ref_check : {statement} := by\n"
        f"  first | exact {name} | simpa using {name}\n"
    )
    return compile_fn(code + check).proved


def evaluate(problem: dict, answer: str, compile_fn) -> dict:
    code = extract_code(answer)
    row = {"id": problem["id"], "code": code, "compiles": False, "sorry": False, "proved": False, "faithful": None}
    if code is None:
        row["error_class"] = classify(None, None, None)
        row["output"] = ""
        return row
    res: CompileResult = compile_fn(code)
    row.update(compiles=res.ok, sorry=res.sorry, proved=res.proved, output=res.output[:2000])
    if res.proved:
        row["faithful"] = check_faithful(code, problem["lean_statement"], compile_fn)
    row["error_class"] = classify(code, res, row["faithful"])
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="key in models.json")
    ap.add_argument("--project", required=True, help="folder of a Lean project that has Mathlib built")
    ap.add_argument("-n", type=int, default=4, help="samples per problem")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--limit", type=int, default=None, help="only the first N problems")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    llm.load_env_file(ROOT / ".env")
    cfg = llm.load_models(ROOT / "models.json")[args.model]
    problems = json.loads((ROOT / "problems" / "problems.json").read_text(encoding="utf-8"))
    if args.limit:
        problems = problems[: args.limit]
    out = Path(args.out or ROOT / "results" / f"{args.model}.jsonl")
    out.parent.mkdir(exist_ok=True)

    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["id"], r["sample"]))

    lock = threading.Lock()

    def compile_fn(code: str) -> CompileResult:
        return compile_lean(code, args.project)

    def work(job):
        problem, i = job
        messages = [
            {"role": "system", "content": llm.SYSTEM},
            {"role": "user", "content": llm.user_prompt(problem["fr"])},
        ]
        answer = llm.chat(cfg, messages, temperature=args.temperature)
        row = evaluate(problem, answer, compile_fn)
        row.update(sample=i, model=args.model)
        with lock:
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{problem['id']} #{i}: {row['error_class']}", flush=True)

    jobs = [(p, i) for p in problems for i in range(args.n) if (p["id"], i) not in done]
    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(work, jobs))


if __name__ == "__main__":
    main()
