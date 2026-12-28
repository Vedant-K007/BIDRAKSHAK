# Evaluation Results (`python eval.py`)

Executed on the 10 held-out synthetic cases in `dataset/test_cases.json`:

| System | Cases | Decision Accuracy | Evidence Grounding Accuracy | Unsupported ACCEPTs | Silent Error Rate | Stale ACCEPT After Amendments | Contradiction Detection Accuracy | Similar-Work Correctness | Processing Failures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `patram_alone` | 10 | 0.40 | 0.90 | 2 | 0.60 | 2 | 0.00 | 0.00 | 1 |
| `patram_plus_rules` | 10 | 0.80 | 0.90 | 0 | 0.20 | 2 | 0.00 | 0.00 | 1 |
| `full_bidrakshak` | 10 | 1.00 | 0.90 | 0 | 0.00 | 0 | 1.00 | 1.00 | 1 |

## Interpretation & Limitations
- Results are **preliminary** and measured on a small 10-case synthetic benchmark rather than a large-scale live Patram GPU corpus.
- `full_bidrakshak` eliminated unsupported `ACCEPT` decisions (`0`) and stale `ACCEPT` decisions after amendments (`0`) on the benchmark while honestly recording the 1 unreadable/corrupt page processing failure (`1`).

