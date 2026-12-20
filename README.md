# autoformalization-eval-fr

Can an LLM turn a French high-school maths statement into a Lean 4 theorem and prove it?

The benchmark has 30 statements written in French ("Pour tout entier naturel n, n² + n est pair."). For each one the model has to write the Lean statement and the proof. The Lean compiler decides whether the result is accepted.

## How a sample is judged

1. The model's answer is cut down to its last ```lean block.
2. The code is compiled with `lake env lean` against Mathlib.
3. If it compiles without `sorry`, the proof is accepted.
4. A second check tests the **statement**: the reference formalisation is appended as `theorem ref_check : <reference> := by first | exact <model theorem> | simpa using <model theorem>`. If that compiles, the model proved what was asked. If not, the sample is `wrong_statement`.

The check goes one way only. A theorem that is stronger than the reference passes, one that is weaker or different fails. It can also reject a correct formalisation that is stated in an unusual form.

A sample is **correct** when the proof is accepted and the statement check passes. That is the number behind `pass@k`, computed with the unbiased estimator from the Codex paper.

Failed samples get one class from the compiler output: `syntax_error`, `unknown_identifier` (a lemma that does not exist), `type_error`, `tactic_failed`, `incomplete` (uses `sorry`), `timeout`, `no_code`, or `other_error`. The classification is regex-based, so treat the split as a rough guide.

## Problems

`problems/problems.json` holds 30 problems (19 easy, 10 medium, 1 hard; topics include parity, divisibility, induction, inequalities and analysis). Each has a reference Lean statement and a hand-written proof. `Reference/All.lean` is generated from it, and the CI builds that file, so every reference statement is known to compile and be provable.

## Run it

You need a Lean project with Mathlib already built (for example [lean-lycee-proofs](https://github.com/MousJB/lean-lycee-proofs) after `lake exe cache get`) and API keys.

```
pip install -e ".[dev]"
cp .env.example .env              # then put your keys in .env
python -m afeval.run --model leanstral --project ../lean-lycee-proofs -n 4
python -m afeval.run --model deepseek  --project ../lean-lycee-proofs -n 4
python -m afeval.report           # writes results/summary.md
```

`models.json` maps a short name to any OpenAI-compatible endpoint. The Leanstral id in it is a guess: check the Mistral docs and edit it. Runs resume where they stopped.

Model output is untrusted, and Lean can run code while it elaborates. `afeval/lean.py` refuses `#eval`, `run_cmd`, `elab`, `macro`, extra imports and similar commands before compiling. It is a blocklist, not a sandbox, so run the benchmark in a container if you do not trust the model.

## Results

Not run yet. The pipeline is tested without Lean or an API (`pytest`: pass@k, answer extraction, error classes, the statement check against a fake compiler). `results/summary.md` will appear after the first real run.
