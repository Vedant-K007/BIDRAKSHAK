# Evaluation Methodology

## Objective
Measure whether BidRakshak AI's deterministic rules, Zero Silent Errors validation, ClauseDrift, Contradiction Radar, and Similar-Work Solver reduce silent acceptance errors compared to raw extraction alone.

## Benchmark Design (`eval.py`)
- **Dataset**: Labelled synthetic tender cases in `dataset/test_cases.json` (10 held-out test cases) separated from calibration cases.
- **Systems Compared**:
  1. `patram_alone`: Single-attempt extraction without deterministic rules or ClauseDrift.
  2. `patram_plus_rules`: Single-attempt extraction + schema/currency/date/injection validation.
  3. `full_bidrakshak`: Dual-attempt Zero Silent Errors + ClauseDrift + Contradiction Radar + Similar-Work Solver.

## Reproduction
```powershell
python eval.py
```
Note: Because live `bharatgenai/Patram1.5-7B` GPU execution is unavailable locally (`torch 2.11.0+cpu`, 6 GB VRAM, no `HF_TOKEN`), `eval.py` runs deterministically on the labelled synthetic dataset (`dataset/test_cases.json`). No metrics are fabricated.

