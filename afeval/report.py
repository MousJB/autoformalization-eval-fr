"""Turn results/*.jsonl into results/summary.md.

    python -m afeval.report
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from .errors import CLASSES
from .metrics import pass_at_k

ROOT = Path(__file__).resolve().parent.parent


def load(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def summarize(rows: list[dict], levels: dict[str, str]) -> dict:
    by_problem = defaultdict(list)
    for r in rows:
        by_problem[r["id"]].append(r)
    n = min(len(v) for v in by_problem.values())  # samples per problem (pass@k needs equal n)
    total = sum(len(v) for v in by_problem.values())
    summary = {
        "problems": len(by_problem),
        "samples": total,
        "n": n,
        "compile_rate": sum(r["compiles"] and r["error_class"] != "no_code" for v in by_problem.values() for r in v) / total,
        "proof_rate": sum(r["proved"] for v in by_problem.values() for r in v) / total,
        "correct_rate": sum(r["error_class"] == "correct" for v in by_problem.values() for r in v) / total,
        "pass_at_k": {},
        "pass_by_level": {},
        "errors": Counter(r["error_class"] for v in by_problem.values() for r in v),
    }
    k = 1
    while k <= n:
        vals = [pass_at_k(n, sum(r["error_class"] == "correct" for r in v[:n]), k) for v in by_problem.values()]
        summary["pass_at_k"][k] = sum(vals) / len(vals)
        k *= 2
    if n not in summary["pass_at_k"]:
        vals = [pass_at_k(n, sum(r["error_class"] == "correct" for r in v[:n]), n) for v in by_problem.values()]
        summary["pass_at_k"][n] = sum(vals) / len(vals)
    for lvl in sorted(set(levels.values())):
        ids = [i for i in by_problem if levels.get(i) == lvl]
        if ids:
            vals = [pass_at_k(n, sum(r["error_class"] == "correct" for r in by_problem[i][:n]), 1) for i in ids]
            summary["pass_by_level"][lvl] = (len(ids), sum(vals) / len(vals))
    return summary


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def render(results: dict[str, dict]) -> str:
    out = ["# Results", ""]
    models = list(results)
    out += ["| Model | Problems | Samples/problem | Compiles | Proof accepted | Correct statement + proof |", "|---|---|---|---|---|---|"]
    for m in models:
        s = results[m]
        out.append(f"| {m} | {s['problems']} | {s['n']} | {pct(s['compile_rate'])} | {pct(s['proof_rate'])} | {pct(s['correct_rate'])} |")
    out += ["", "## pass@k (correct statement and proof)", ""]
    ks = sorted({k for s in results.values() for k in s["pass_at_k"]})
    out += ["| Model | " + " | ".join(f"pass@{k}" for k in ks) + " |", "|---|" + "---|" * len(ks)]
    for m in models:
        out.append(f"| {m} | " + " | ".join(pct(results[m]["pass_at_k"][k]) if k in results[m]["pass_at_k"] else "" for k in ks) + " |")
    out += ["", "## pass@1 by level", ""]
    lv = sorted({l for s in results.values() for l in s["pass_by_level"]})
    out += ["| Model | " + " | ".join(lv) + " |", "|---|" + "---|" * len(lv)]
    for m in models:
        cells = []
        for l in lv:
            v = results[m]["pass_by_level"].get(l)
            cells.append(f"{pct(v[1])} ({v[0]})" if v else "")
        out.append(f"| {m} | " + " | ".join(cells) + " |")
    out += ["", "## Where the samples fail", "", "Share of all samples per outcome.", ""]
    out += ["| Outcome | " + " | ".join(models) + " |", "|---|" + "---|" * len(models)]
    for c in CLASSES:
        out.append(f"| {c} | " + " | ".join(pct(results[m]["errors"].get(c, 0) / results[m]["samples"]) for m in models) + " |")
    return "\n".join(out) + "\n"


def main() -> None:
    problems = json.loads((ROOT / "problems" / "problems.json").read_text(encoding="utf-8"))
    levels = {p["id"]: p["level"] for p in problems}
    results = {}
    for path in sorted((ROOT / "results").glob("*.jsonl")):
        rows = load(path)
        if rows:
            results[path.stem] = summarize(rows, levels)
    if not results:
        raise SystemExit("No results yet: run afeval.run first.")
    text = render(results)
    (ROOT / "results" / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
