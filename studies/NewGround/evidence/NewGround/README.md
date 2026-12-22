# NewGround: Breakthroughs vs. Stabilization in AI Pass-Rate Gains

Read this guide in [简体中文](README.zh-CN.md).

This standalone offline package decomposes how much of the 2025-to-2026 gain in AI benchmark pass rates came from tasks where no pre-2025 system succeeded versus making occasionally solved tasks more reliable. All computations rely strictly on the four provided public summary tables (`agents.csv`, `results.csv`, `people.csv`, `sources.csv`) extracted from METR Time Horizons 1.1, keep task IDs strictly anonymous (`Item 1..228`, `Family 1..79`), and execute offline using only the Python 3 standard library.

## Source Entry Points & Provenance

- **Benchmark entry points**: [METR Time Horizons](https://metr.org/time-horizons/) and [METR `task_results_1_1.yaml`](https://metr.org/assets/task_results_1_1.yaml).
- **Provided extract manifest (`sources.csv`)**: Records upstream byte counts, SHA-256 digests, and URLs for `runs.jsonl` (Time Horizon 1.1), `hist.jsonl` (Time Horizon 1.0), `task_results_1_1.yaml`, and `benchmark_results_1_1.yaml`.
- **Anonymity & scope**: Only anonymous task numbers (`1..228`), family numbers (`1..79`), suite labels (`HCAST`, `SWAA`, `RE-Bench`), duration estimates/baselines, and integer trial/success counts are used. Task prompts and problem texts are never reconstructed.

## Inclusion Rules & Out-of-Sample Grouping Design

1. **Out-of-sample historical grouping (`<= 2024-12-31`, models `1..9`)**:
   - Defining "zero-pass" on the `2025` scoring baseline itself introduces severe truncation and regression-to-the-mean bias (shrinking the apparent zero-pass contribution share from `53.5%` to `10.2%` while inflating the `>1/2` group to `73.0%`).
   - Instead, the `9` systems released through `2024-12-31` (`GPT-4 0314` through `o1 (Inspect)`) are used **solely** to assign fixed historical groups, and are excluded from scoring:
     - `zero_pass` (`40` items): Observed on all `9` pre-2025 systems with `0` total wins (`max(wins/runs) = 0`).
     - `occ_le_half` (`24` items): Observed on all `9` pre-2025 systems with `0 < max(wins/runs) <= 1/2` (`10` items strictly `< 1/2` plus `14` items peaking at **exact `1/2`**).
     - `maj_gt_half` (`146` items): Observed on all `9` pre-2025 systems with at least one system strictly `> 1/2`.
     - `hist_partial` (`18` items): Missing on `1` to `3` pre-2025 systems (`M01`, `M06`, `M07`, or `M08`; observed on `6..8` pre-2025 systems; `0` items have `0/9` history). Missing cells are **never** treated as failures.
2. **Scoring cohorts & exact hypergeometric `pass@k` (`2025` vs. `2026`)**:
   - `2025` cohort: `9` systems (`models 10..18`, `2025-02-24` to `2025-12-11`), equal weight `1/9` per system.
   - `2026` cohort: `5` systems (`models 19..23`, `2026-02-05` to `2026-04-07`), equal weight `1/5` per system.
   - Across all `14` post-2024 systems and all `228` tasks (`3,192` cells), there are **zero missing cells** and every cell has `runs >= 3`.
   - For attempt budget `k`, exact without-replacement success expectation is `pass@k(w, n) = 1 - comb(n - w, k) / comb(n, k)`, requiring `n >= k`:
     - **Primary (`k = 1`)** and **Supplement (`k = 2`)**: Fixed common panel of all `228` tasks × all `14` post-2024 systems.
     - **Supplement (`k = 4`)**: `8` cells in `2025` (`M10`, `M11`, `M13` across `8` distinct tasks) have `runs = 3 < 4`. Both fixed common panels are reported: **Panel A** (`220` common tasks × all `14` systems) and **Panel B** (all `228` tasks × `11` common systems with `runs >= 4`: `6` in `2025` vs. `5` in `2026`).

## Core Findings

- **Primary `pass@1` decomposition (`228` tasks, item-equal, `strict > 1/2`)**:
  - Overall mean `pass@1` rose **`+8.76 pp`** (`75.49%` in `2025` to `84.25%` in `2026`).
  - `zero_pass` (`40` items): **`+4.68 pp` (`53.5%` of total net gain)**, group mean `16.82% → 43.50%` (`3` items negative, drag `-0.04 pp`).
  - `occ_le_half` (`24` items): **`+1.72 pp` (`19.7%`)**, group mean `65.42% → 81.80%` (`4` items negative, drag `-0.20 pp`).
  - `maj_gt_half` (`146` items): **`+1.28 pp` (`14.6%`)**, group mean `95.96% → 97.96%` (`12` items negative, drag `-0.40 pp`).
  - `hist_partial` (`18` items): **`+1.08 pp` (`12.3%`)**, group mean `53.26% → 66.90%` (`3` items negative, drag `-0.07 pp`).
- **Crucial distinction — group stabilization vs. first-time 2026 solves**:
  - Within the `40` pre-2025 `zero_pass` items, **`23` had already been solved at least once in `2025`**; raising their reliability from `2025` to `2026` contributed **`+4.09 pp`** (`87.4%` of the group's `+4.68 pp` gain, or `46.7%` of the total `+8.76 pp` gain).
  - Only **`6`** of the `40` recorded their first-ever win in `2026`, contributing **`+0.59 pp`** (`6.8%` of total gain; `+0.90 pp` / `10.3%` when adding the `3` newly solved items in `hist_partial`).
- **Separate direct statistic — zero wins through end-2025 (`models 1..18`)**:
  - Kept strictly separate from the pre-2025 decomposition: **`22` tasks** had `0` wins across all observed systems through `2025-12-31`.
  - In `2026`, **`9` tasks** recorded a first success (`Items 48, 91, 96, 118, 130, 131, 166, 213, 220`), while **`13` tasks** remained at `0` wins across all `23` systems.

## Counterexamples, Fragility, and What Cannot Be Answered

- **Exact `1/2` threshold sensitivity**: Moving the `14` exact-`1/2` pre-2025 items from `occ_le_half` to `maj_ge_half` (`>= 1/2`) cuts the occasional group's share of total gain in more than half, from **`19.7%` (`+1.72 pp`) to `8.3%` (`+0.73 pp`)**, while `zero_pass` stays at `53.5%`.
- **Date-cutoff sensitivity**: Shifting the historical cutoff earlier to `2024-10-31` (`pre-o1`, models `1..8`, comparing `M9–14` vs. `M15–23`) lowers the pre-cutoff zero-pass share of gain to **`42.2%`** (`+5.08 pp` of `+12.04 pp`) and raises the occasional share to **`28.1%`**.
- **Human-baseline gap**: Measured human-baselined tasks (`baseline`, `162` items) gained only **`+6.02 pp`** (`88.27% → 94.30%`), whereas estimated-duration tasks (`estimate`, `66` items, `40` of which have `0` human trials in `people.csv`) jumped **`+15.47 pp`** (`44.12% → 59.59%`). Of the `9` tasks newly solved in `2026` after `0` wins through `2025`, **only `2` (`Items 130` and `131`, both in `Family 39`)** are measured human-solved baseline tasks.
- **Task-level regressions**: `22` of `228` tasks had lower expected `pass@1` in `2026` than in `2025` (`-0.70 pp` gross drag, led by `Item 75` at `-27.31 pp` and `Item 68` at `-17.78 pp`), and `Item 71` (`1` win in `2025`) dropped back to `0` wins in `2026`.
- **System & family leave-one-out bounds**: Dropping any single system (`23` checks) keeps net gain in `+7.40` to `+9.65 pp` (dropping `M23 Claude Mythos Preview (early)` cuts net gain from `+8.76` to `+7.40 pp`) and `zero_pass` share in `51.6%–57.5%`. Dropping any single family (`79` checks) keeps `zero_pass` share in `49.2%–58.6%` (`49.2%` when dropping 9-item `Family 29`). Family-equal weighting (`79` families) lifts total net gain to `+12.97 pp` (`55.6%` from `zero_pass`, `25.4%` from `occ_le_half`).
- **Cannot be answered**: These public summary counts across irregularly released models cannot establish causal drivers of model training, reasoning architectures, real-world workplace productivity, or general economic impact.

## Package Contents & Offline Reproduction

- **Raw public extract tables (`4`)**: `agents.csv`, `people.csv`, `results.csv`, `sources.csv`.
- **Standard-library scripts (`4`)**: `analyze_newground.py`, `build_newground.py`, `test_newground.py`, `rebuild_newground.py`.
- **Derived tables & report (`8`)**: `NewGround.html`, `newground_decomposition.csv` (`54` rows), `newground_items.csv` (`228` rows), `newground_2026_new_coverage.csv` (`22` rows), `newground_loso.csv` (`23` rows), `newground_lofo.csv` (`79` rows), `newground_date_cutoffs.csv` (`4` rows), and `newground_checks.csv` (`14 PASS, 0 FAIL`).

Unpack `NewGround-evidence.zip`, enter `NewGround/`, and run:

```bash
shasum -a 256 -c SHA256SUMS
python3 rebuild_newground.py
```
