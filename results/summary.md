# Results

| Model | Problems | Samples/problem | Compiles | Proof accepted | Correct statement + proof |
|---|---|---|---|---|---|
| deepseek | 30 | 4 | 49.2% | 49.2% | 41.7% |

## pass@k (correct statement and proof)

| Model | pass@1 | pass@2 | pass@4 |
|---|---|---|---|
| deepseek | 41.7% | 53.3% | 63.3% |

## pass@1 by level

| Model | easy | hard | medium |
|---|---|---|---|
| deepseek | 61.8% (19) | 0.0% (1) | 7.5% (10) |

## Where the samples fail

Share of all samples per outcome.

| Outcome | deepseek |
|---|---|
| correct | 41.7% |
| wrong_statement | 7.5% |
| incomplete | 0.0% |
| syntax_error | 10.0% |
| unknown_identifier | 5.0% |
| type_error | 10.0% |
| tactic_failed | 14.2% |
| timeout | 0.0% |
| refused | 0.0% |
| no_code | 10.8% |
| other_error | 0.8% |
