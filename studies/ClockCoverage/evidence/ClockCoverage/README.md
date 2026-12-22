# ClockCoverage: Direct Observational Support Around METR 50% Time Horizons

Read this guide in [简体中文](README.zh-CN.md).

This standalone offline investigation audits how much direct observational task data supports published 50% time horizons (`p50`) as AI systems stretch into multi-hour reference durations in METR Time Horizons 1.1. All computations run offline with the Python 3 standard library on the four provided public extract tables (`agents.csv`, `results.csv`, `people.csv`, `sources.csv`) while keeping all `228` task prompts strictly anonymized (`Item 1..228`, `Family 1..79`).

## Provenance, Units, and Conceptual Distinctions

- **Public entry points**: [METR Time Horizons](https://metr.org/time-horizons/) and [METR `task_results_1_1.yaml`](https://metr.org/assets/task_results_1_1.yaml) (upstream digests recorded in `sources.csv`).
- **Units & definition of `p50`**: `minutes` in `results.csv` and `p50`/`p80` in `agents.csv` are **human reference task durations in minutes** (also shown in hours `= minutes / 60`). A `50%` time horizon (`p50`) is the human reference duration at which a family-weighted logistic regression `logit(P) = intercept + slope * log2(minutes)` predicts a `50%` pass rate (`p50 = 2^(-intercept / slope)`). It is **not** uninterrupted machine wall-clock runtime.
- **Missing cells**: Missing historical evaluations (`M01` and `M07` have `213` tasks, `M06` has `223`, `M08` has `226`, and the remaining `19` systems have all `228`) are omitted from those systems' denominators and never treated as failures.
- **Three distinct human-evidence concepts (do NOT conflate)**:
  1. **Measured human reference timing (`timing == "baseline"`, `162` tasks)**: Reference duration (`0.020` to `1,111.887` min `= 18.53` h) comes from measured human baseline runs. In `people.csv`, **all `162` measured-baseline tasks also have `>= 1` human pass** (`162/162`).
  2. **Estimated human reference duration (`timing == "estimate"`, `66` tasks)**: Reference duration (`1.0` to `1,800.0` min `= 30.00` h) is an expert/author duration estimate. **Not all estimated tasks lack human attempts**: `26` of the `66` have human trial logs in `people.csv` (`3` RE-Bench `8.0` h tasks [`Items 5, 6, 7`] have human passes; `23` tasks have `1–8` human trials with `0` passes), while `40` have `0` recorded human trials.
  3. **Human ever passed (`positives > 0` in `people.csv`, `165` tasks)**: Consists of all `162` `baseline` tasks plus the `3` `estimate` RE-Bench tasks (`Items 5, 6, 7`).

## Core Findings: Exact Curve Reproducibility vs. Sparse High-End Measured Support

1. **Full-sample official curve reproduces cleanly (`23 / 23` systems)**:
   - Using exact family weights `1 / sqrt(N_family)` (stored rounded to `3` decimals in `results.csv`) on `log2(minutes)`, weighted logistic maximum likelihood reproduces every official `score` in `agents.csv` to `6` decimal places, `slope` and `intercept` within `<= 0.001`, and `p50` within **`<= 0.18` minutes (`0.017%`)** across all `23` systems. (Note: `crosscheck` in `agents.csv` is `0` for the three newest 2026 rows `M21–M23`, but all `228` task records are present in `results.csv` and reproduce their published parameters.)
   - **Editorial distinction**: Thin direct empirical support at ultra-long durations is a **benchmark coverage boundary**, not a fitting error or data fabrication.
2. **`[p50/2, 2*p50]` neighborhood audit & range exceedance (`clockcoverage_neighborhood.csv`)**:
   - Benchmark duration ceilings are **`18.53` h (`1,111.887` min, `Item 130`)** for measured human baselines and **`30.00` h (`1,800.0` min, `Item 204`)** across all tasks. No system's `p50` itself exceeds `18.53` h, so `0` systems fall completely outside the task range at `p50`.
   - However, the upper neighborhood bound `2 * p50` exceeds the `18.53` h measured-baseline ceiling for **`2` systems**:
     - **Highest non-preview system — `M19 Claude Opus 4.6 (Inspect)` (`p50 = 718.81` min `= 11.98` h, band `[5.99 h, 23.96 h]`)**: Contains `40` total tasks (`29` families, `24.8%` weight share), of which only **`9` are measured baselines** (`7` families, `5.5%` weight share). Only **`2` measured tasks** in the entire benchmark (`Item 1` at `14.62` h and `Item 130` at `18.53` h) lie above its `p50`, and `0` measured tasks lie above `2 * p50`.
     - **Early preview system — `M23 Claude Mythos Preview (early)` (`p50 = 1,044.78` min `= 17.41` h, band `[8.71 h, 34.83 h]`)**: `2 * p50` exceeds both the `18.53` h measured ceiling and the `30.00` h all-task ceiling. Its `[p50/2, 2*p50]` band holds `16` total tasks (`13` families, `10.4%` weight share) and only **`2` measured baselines** (`2` families, `1.3%` weight share), with just **`1` measured task (`Item 130`)** above `p50` (`4` total tasks above `p50`).
3. **Fixed `1, 4, 8, 16, 24`-hour slices (`clockcoverage_slices.csv`)**:
   - Disjoint brackets across all `228` tasks: `<1 h` (`155` all / `135` measured, `36` measured families), `1–4 h` (`18` / `12`, `9`F), `4–8 h` (`24` / `10`, `8`F), `8–16 h` (`26` / `4`, `4`F), `16–24 h` (`4` / `1`, `1`F), and `>=24 h` (`1` estimated task `Item 204` at `30.0` h / **`0` measured tasks**).
   - Because measured-baseline count at `>= 24` h is **`0`**, direct measured-baseline pass rates at `>= 24` h are **indeterminate (`NA`)** for every system.

## Strongest Counterexample & Sensitivity Checks (Never Replacing Official `p50`)

- **Removing estimated-duration tasks RAISES `p50` rather than lowering it (`clockcoverage_sensitivity.csv`)**:
  - Within every `>= 1` h bracket, `estimate` tasks are substantially harder for AI systems than `baseline` tasks of comparable reference length (e.g., in `8–16` h, `M19 Opus 4.6` scores `58.3%` on the `4` measured tasks vs. `47.7%` on the `22` estimated tasks; `M23 Mythos Preview` scores `91.7%` vs. `61.8%`).
  - Because `baseline` tasks are both shorter (median `5.55` min vs. `300.0` min for `estimate`) and higher-scoring at long durations, fitting a **separate sensitivity model** on the `162` measured-baseline tasks alone (never replacing official `p50`) yields a **higher** `p50` for all `23` systems (`1.11x` to `5.51x` official `p50`), pushing `M19 Opus 4.6` from `11.98` h to `48.57` h and `M23` from `17.41` h to `96.03` h — pure curve extrapolation far beyond the `18.53` h measured ceiling.
- **Leave-one-family-out (`LOFO`, `79` families, `clockcoverage_lofo.csv`)**:
  - Including the `66` estimated tasks actually **stabilizes** the upper tail of the official fit: dropping any single family shifts full-sample `p50` by at most `-14.0%` to `+18.4%` on `M19` (`10.30` h to `14.19` h) and `-15.1%` to `+19.9%` on `M23` (`14.78` h to `20.89` h), whereas the separate `162`-task measured-only model swings wildly under LOFO (`27.4` h to `269.8` h on `M19`).
- **Excluding preview systems (`M07 o1-preview`, `M23 Claude Mythos Preview early`) & band thresholds**:
  - Dropping preview systems caps the highest published `p50` at `11.98` h (`M19 Opus 4.6`, followed by `M21 Gemini 3.1 Pro` at `6.40` h with `13` measured tasks in `[p50/2, 2*p50]`). At the `80%` threshold (`p80`, max `1.50` h non-preview on `M21`, `3.10` h on preview `M23`), `[p80/2, 2*p80]` retains `20–25` measured tasks for `M18–M22` and `12` for `M23`.

## File Inventory & Offline Verification

- **Raw public extract tables (`4`)**: `agents.csv`, `people.csv`, `results.csv`, `sources.csv`.
- **Standard-library scripts (`4`)**: `analyze_clockcoverage.py`, `build_clockcoverage.py`, `test_clockcoverage.py`, `rebuild_clockcoverage.py`.
- **Derived report & tables (`7`)**: `ClockCoverage.html`, `clockcoverage_neighborhood.csv` (`23` rows), `clockcoverage_slices.csv` (`253` rows), `clockcoverage_sensitivity.csv` (`23` rows), `clockcoverage_lofo.csv` (`1,801` rows), `clockcoverage_high_end_items.csv` (`31` rows), and `clockcoverage_checks.csv` (`13 PASS, 0 FAIL`).

Unpack `ClockCoverage-evidence.zip`, enter `ClockCoverage/`, and run:

```bash
shasum -a 256 -c SHA256SUMS
python3 rebuild_clockcoverage.py
```
