# Retrospective Investigation Design: Horizon Doubling Pace & Task-Subset Sensitivity (`HorizonPace`)

## 1. Question, Scope & Strict Non-Claims
1. **Core questions**:
   - Using the published 50% time horizons (`p50`, with `p80` as a parallel control) and release dates of the 23 systems in this local public extract of **METR Time Horizons 1.1** (`https://metr.org/time-horizons/`, `https://metr.org/assets/task_results_1_1.yaml`; file digests in `sources.csv`), does retrospective regression yield a stable doubling time—and does a pre- vs. post-`2025-01-01` comparison stably show acceleration?
   - In a separate prior holdout study (truncating training at `< 4h` to extrapolate `>= 4h`), the 7 tasks in `[120, 240)` minutes (`2` to `< 4` hours) strongly bent truncated slopes. Do those same 7 tasks—or any single task family, or restricting to measured human baselines (`timing == "baseline"`)—exert a comparably large effect on **full-suite** time horizons, overall doubling pace, or pre/post-2025 acceleration?
2. **Framing & strict boundaries**:
   - **Retrospective investigation**: Motivated by prior findings on already-published data; **not** pre-registered, **not** a blind test, **not** an official institutional growth-rate estimate, and **not** claimed to reflect live updates on METR's website beyond this frozen 1.1 extract.
   - **Construct limit**: `p50` (and `p80`) denotes only the **human reference task duration** at which a system's fitted benchmark logistic curve predicts a 50% (or 80%) pass rate. It is **not** autonomous continuous AI working time, wall-clock runtime, or economic productivity, and earlier truncated-curve extrapolation errors do **not** mean published full-suite horizons are miscalculated.

## 2. Step 1: Published-Horizon Doubling Pace & Piecewise Slope Specification (`agents.csv`)
- **Primary specification (`primary_all23`)**:
  - Sample: All `N = 23` systems in `agents.csv` (`2023-03-14` to `2026-04-07`), weighted equally (`w_m = 1`).
  - Trend model: Weighted least squares (OLS under equal weights) of `y_m = log2(p50_m)` on continuous elapsed days `t_m = (date_m - 2023-03-14).days`:
    `log2(p50_m) = alpha + beta * t_m + e_m`.
  - **Doubling time (days)**: `D = 1 / beta` reported **only** when `beta > 0` (marked `NO_POSITIVE_DOUBLING` whenever `beta <= 0`). Parallel control repeats all calculations on `log2(p80_m)`.
- **Continuous piecewise-linear acceleration test at fixed knot `2025-01-01`**:
  - Let `u_m = (date_m - 2025-01-01).days`. Fit the continuous broken-stick (linear spline) regression joined at `u = 0`:
    `log2(H_m) = alpha_k + beta_pre * min(u_m, 0) + beta_post * max(u_m, 0) + e_m`.
  - Slope difference `Delta_beta = beta_post - beta_pre` (`log2` horizon units per day): `Delta_beta > 0` indicates faster post-`2025-01-01` growth (shorter doubling time), `Delta_beta < 0` indicates slower growth. Always report `(N_pre, span_days_pre)` and `(N_post, span_days_post)`, noting uneven pre/post counts and non-random release selection; withhold strong claims on short or sparse windows.
- **Secondary sample/weighting sensitivity grid** (none promoted over `primary_all23`):
  1. `exclude_previews`: Drop preview releases (`o1-preview`, `Claude Mythos Preview (early)`).
  2. `record_frontier`: Keep only release-date running record highs (on tied dates, keep the date maximum if it strictly exceeds all earlier dates' maxima; defined on `p50` for `p50` fits and on `p80` for `p80` fits, plus cross-checked with fixed `p50`-frontier membership).
  3. `month_balanced`: Equal total weight per distinct release month (`YYYY-MM`), split equally across systems in that month.
  4. `from_2024_onward`: Systems released on or after `2024-01-01`.
  5. `exclude_last_date`: Drop the final release date (`2026-04-07`).
  6. `leave_one_system_out`: Drop each system `M01..M23` individually.
  - Whenever reasonable variants flip the sign of `Delta_beta`, surface a minimal concrete specification pair that readers can audit directly.

## 3. Step 2: Item-Level Full-Suite Replication, Deletion Sensitivity & Synchronized Bootstrap (`results.csv`)
1. **Full-suite curve replication & reconciliation**:
   - For each system `m`, independently fit `P_m(i) = sigmoid(b0 + b1 * log2(minutes_i))` on all evaluated items in `results.csv` via weighted Bernoulli MLE using official CSV `weight` and `wins / runs`; derive `p50_hat = 2**(-b0 / b1)` and `p80_hat = 2**((ln(4) - b0) / b1)`.
   - Reconcile `(b1, b0, weighted_score, p50_hat, p80_hat)` against published `agents.csv` columns `(slope, intercept, score, p50, p80)`; document exact tolerances and downgrade any non-exact match transparently.
2. **Task & family deletion sensitivity (fixing system dates)**:
   - Recompute all 23 systems' full-suite horizons, overall doubling days `D`, and `2025-01-01` hinge `Delta_beta` under:
     - **Drop 7 tasks in `[120, 240)` min (`2` to `< 4` hours)**: both keeping remaining tasks' `results.csv` weights fixed (`fixed_weight`) and recomputing task-family weights as `1 / sqrt(N_fam_remaining)` (`recomputed_weight`).
     - **Leave-one-task-family-out (`LOFO`)**: drop each task family in `results.csv` one at a time.
   - Surface concrete **system-vs-trend counterexamples** where an individual system's `p50` shifts noticeably while the 23-system doubling pace stays stable or shifts in the opposite direction.
3. **Measured-timing-only (`timing == "baseline"`) diagnostic fit**:
   - Refit on `timing == "baseline"` tasks only (both `fixed_weight` and `recomputed_weight`). Explicitly flag **out-of-support extrapolation** whenever `p50_hat > max(minutes_baseline)` and flag fit degradation (`SE(b1) >= 0.30`, sparse failures/wins `< 5.0`, or `b1 >= 0`); never substitute these diagnostics for published `p50`.
4. **Synchronized family-cluster bootstrap (`B = 1,000`, `seed = 20261222`)**:
   - Resample task families with replacement simultaneously across all 23 systems (preserving cross-system task sharing and within-family dependence) to report 95% task-sampling intervals alongside system-selection sensitivity.
