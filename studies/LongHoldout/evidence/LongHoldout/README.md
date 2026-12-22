# Retrospective Holdout Study & Fixed-Test Cutoff Decomposition (`LongHoldout`)

Can a duration-based pass-rate curve fitted **exclusively on shorter tasks** forecast an AI system's empirical pass rate on **longer tasks** within METR Time Horizons 1.1—and why does changing the split from 2 hours to 4 hours shift cross-system forecast errors from universal overprediction to mixed directions?

This offline, pure-Python-stdlib package reports a **retrospective holdout study, with 4 hours as the primary comparison specified in the original local plan**, on public anonymous summary tables from **METR Time Horizons 1.1** (`https://metr.org/time-horizons/` and `https://metr.org/assets/task_results_1_1.yaml`; upstream SHA-256 digests in `sources.csv`). Section 2 below reports the original plan's primary 4-hour comparison and sensitivity sequence in their original order; Section 3 reports **post-hoc exploratory analyses** formulated after observing the original moving-cutoff results.

## 1. Study Framing, Firewall & Unit Conventions (`design.md`)
- **Retrospective framing**: This study follows a local analysis plan that had no external timestamped public registry prior to data access, and splits already-published summary counts across 23 systems evaluated on a shared 228-task pool.
- **Measurement definitions**: `minutes` is **human reference completion duration** (measured human baseline or expert duration estimate), not autonomous AI wall-clock runtime. AI pass rates (`wins / runs`, in `%`) come directly from aggregated trial counts in `results.csv`.
- **Strict leakage firewall**: For each system independently, weighted logistic curves `P_hat = sigmoid(b0 + b1 * log2(minutes))` are fitted using official task `weight` and short-task `wins / runs` only. `agents.csv` is read **solely** for `(model, name, date, key)`; published full-sample `slope`, `intercept`, `score`, `p50`, `p80`, and `crosscheck` are never read, and no training task ever enters holdout scoring.
- **Units & rounding**: Pass rates are reported in percentages (`%`). Forecast errors (`Predicted - Actual`) and mean absolute error (`MAE`) are differences between percentages reported in **percentage points (`pp`)** (`> 0` = positive/overprediction, `< 0` = negative/underprediction, `== 0` within `1e-9` = tie). Decomposition shares (such as `90.7%`) are explicitly labeled as relative shares, and all multi-term identities are computed in unrounded double precision before display rounding.

## 2. Original Plan Analysis: 4-Hour Primary Comparison & Sensitivity Sequence
1. **Primary 4-hour comparison (`< 240 min` train -> `>= 240 min` test, 23 systems equal-weighted)**:
   - Mean predicted pass rate is `21.22%` vs. empirical actual `24.22%`: **Mean (`Pred - Act`) = `-3.00 pp`** (`-2.9988 pp`), **Median = `+1.21 pp`**, with **`15` positive, `8` negative, and `0` ties**.
   - Cross-system mean error is small only because opposite-signed system errors cancel out: **`MAE = 10.80 pp`** (`10.8026 pp`, `RMSE = 14.72 pp`, **median `|error| = 7.79 pp`**). Note that `MAE` is an average rather than a floor exceeded by every system: **`10` of 23 systems exceed `10 pp`** (ranging from **`+22.31 pp`** on `M20 GPT-5.3-Codex` and **`+17.52 pp`** on `M22 GPT-5.4` down to **`-32.24 pp`** on `M23 Claude Mythos Preview` and **`-30.34 pp`** on `M21 Gemini 3.1 Pro`), whereas **`13` of 23 systems have `|error| < 10 pp`**.
   - **Sharpest counterexamples**: **`M13 Claude 4.1 Opus (Inspect)` (`+0.04 pp`: pred `19.94%` vs. act `19.90%`)** and **`M12 Claude 4 Opus (Inspect)` (`+0.10 pp`: pred `21.59%` vs. act `21.48%`)**, followed by `M06 Claude 3.5 Sonnet (Old)` (`+0.73 pp`).
2. **Strict family-disjoint holdout (`< 4h` dropping `10–13` short tasks sharing a family with `>= 4h`)**:
   - Mean (`Pred - Act`) shifts to **`+0.28 pp`** (`+0.2762 pp`, `Median = +2.29 pp`, `15` positive / `8` negative / `0` ties), while **`MAE = 11.14 pp`** (`median |error| = 5.30 pp`; `11/23` systems exceed `10 pp`, `12/23` are below `10 pp`; closest counterexample `M06 Claude 3.5 Sonnet (Old)` at `+0.67 pp`).
3. **Original moving-cutoff splits (`1h`, `2h`, `8h`) & simple non-extrapolating baselines**:
   - Moving cutoffs (changing both `< T` training and `>= T` testing): **`1h`** averages **`+23.22 pp`** (`MAE = 23.22 pp`, `23+/0-/0=`); **`2h`** averages **`+20.81 pp`** (`MAE = 20.81 pp`, `23+/0-/0=`, closest `M16 GPT-5.1-Codex-Max` `+0.03 pp`); **`8h`** averages **`+5.67 pp`** (`MAE = 6.25 pp`, `20+/3-/0=`, closest `M05 GPT-4o` `-0.10 pp`).
   - Simple training-tail baselines at `4h`: longest training octave `2–4h` (`[120, 240)` min, 7 tasks) averages **`-12.55 pp`** (`MAE = 13.15 pp`, `2+/18-/3=`); top two octaves `1–4h` (`[60, 240)` min, 18 tasks) averages **`+12.15 pp`** (`MAE = 12.15 pp`, `22+/0-/1=`).
4. **Timing provenance (`baseline` vs. `estimate`), cohort, weighting, LOTFO & missingness**:
   - On `>= 4h` test tasks, primary curves average **`-8.68 pp`** (`MAE = 14.50 pp`, `11+/12-/0=`) on `timing == "baseline"` (`13–15` tasks) vs. **`-1.02 pp`** (`MAE = 10.10 pp`, `15+/8-/0=`) on `timing == "estimate"` (`33–40` tasks). In the exact test-duration overlap `[240, 1112]` min (`weighted mean 481.3` vs. `492.2` min), empirical AI pass rates are `30.59%` (`baseline`) vs. `22.34%` (`estimate`) (and `43.19%` vs. `23.74%` in `[60, 240)` min). Summary counts alone **cannot separate unobserved task/source characteristics from human duration-estimation noise**; neither inherent task difficulty nor human timing error can be claimed as the cause.
   - Excluding previews (`21` systems): Mean `-1.93 pp`, `MAE = 10.12 pp` (`14+/7-/0=`). Equal test-family weighting (`37` families): Mean `-2.25 pp`, `MAE = 10.67 pp` (`15+/8-/0=`). Common `210`-task intersection across all 23 systems (accounting for `2–15` missing HCAST tasks on `M01, M06, M07, M08` without imputation): Mean `-5.28 pp`, `MAE = 10.52 pp` (`12+/11-/0=`). Leave-one-test-family-out (`37` families): Mean stays in `[-4.02 pp, -1.57 pp]` and `MAE` in `[10.37 pp, 11.13 pp]`.

## 3. Post-Hoc Exploratory Analysis: Fixed-Test Decomposition of the 2h-to-4h Shift
Formulated *after* observing the original moving-cutoff contrast between `2h` (`+20.81 pp`, `23+/0-/0=`) and `4h` (`-3.00 pp`, `15+/8-/0=`):

1. **Controlled Fixed `>= 4h` Test-Set Comparison (`1,242` system-task evaluations; identical `>= 240` min tasks per system across all three fits: `55` tasks / `37` families on 19 systems, `47/50/46/54` on `M01/M06/M07/M08`)**:
   - **`Fit < 1h -> Fixed Test >= 4h`**: **`+23.41 pp`** (`MAE = 23.55 pp`, **`22` positive / `1` negative / `0` ties**; `baseline` `+17.54 pp`, `estimate` `+25.46 pp`; strict family-disjoint `+23.43 pp`, `22+/1-/0=`; lone negative counterexample `M16 GPT-5.1-Codex-Max` `-1.67 pp`; closest `M04 GPT-4 Turbo` `+1.34 pp`).
   - **`Fit < 2h -> Fixed Test >= 4h`**: **`+18.60 pp`** (`+18.5952 pp`, `MAE = 19.04 pp`, **`22` positive / `1` negative / `0` ties**; `baseline` `+12.80 pp`, `estimate` `+20.62 pp`; strict family-disjoint `+18.96 pp`, `22+/1-/0=`; lone negative counterexample `M16 GPT-5.1-Codex-Max` `-5.06 pp`; closest `M04 GPT-4 Turbo` `+1.34 pp`).
   - **`Fit < 4h -> Fixed Test >= 4h` (Original Primary)**: **`-3.00 pp`** (`-2.9988 pp`, `MAE = 10.80 pp`, **`15` positive / `8` negative / `0` ties**; `baseline` `-8.68 pp`, `estimate` `-1.02 pp`; strict family-disjoint `+0.28 pp`, `15+/8-/0=`).
2. **Controlled Fixed `>= 8h` Control Test Set (`696` system-task evaluations; identical `>= 480` min tasks per system: `31` tasks / `23` families on 19 systems, `26/28/25/30` on `M01/M06/M07/M08`)**:
   - **`Fit < 1h`**: **`+27.45 pp`** (`MAE = 27.45 pp`, `23+/0-/0=`; strict `+25.93 pp`, `22+/1-/0=`).
   - **`Fit < 2h`**: **`+22.32 pp`** (`MAE = 22.53 pp`, `22+/1-/0=`; strict `+20.74 pp`, `22+/1-/0=`).
   - **`Fit < 4h`**: **`-0.29 pp`** (`MAE = 11.34 pp`, `15+/8-/0=`; strict `+2.48 pp`, `15+/8-/0=`).
   - **`Fit < 8h`**: rebounds to **`+5.67 pp`** (`MAE = 6.25 pp`, `20+/3-/0=`; strict `+8.77 pp`, `23+/0-/0=`).
3. **Exact Leakage-Free Two-Term Decomposition of `2h -> 4h` (`-23.8095 pp` total shift)**:
   - Using intermediate holdout state `E(fit <2h, test >=4h) = +18.5952 pp`:
     - **Test-set change only (`Delta_test = E(<2h, >=4h) - E(<2h, >=2h)`)**: **`-2.2155 pp`** (`-2.22 pp`, **9.3% relative share** of total shift).
     - **Training-sample change only (`Delta_train = E(<4h, >=4h) - E(<2h, >=4h)`)**: **`-21.5940 pp`** (`-21.59 pp`, **90.7% relative share** of total shift; negative on `23 / 23` systems).
     - **Exact sum**: `-2.2155 + (-21.5940) = -23.8095 pp` (`-2.22 + (-21.59) = -23.81 pp`).
   - **Order dependence & holdout integrity**: Two-factor sequential decompositions are path-dependent; the reverse ordering through `(fit <4h, test >=2h)` is inadmissible because scoring a `<4h` model on `>=2h` leaks its `[120, 240)` min training items into holdout evaluation.
4. **Role of the 7 Tasks in `2–4h` (`[120, 240)` min) & Leave-One-`2–4h`-Family-Out (`LO24FO`)**:
   - All 23 systems evaluated all `7` HCAST tasks (`6` families: `F15, F29, F40, F52, F54, F71`) in `[120, 240)` min. Their 23-system weighted pass rate is **`11.67%`** (including two `0/23` tasks and one `1/23` task)—a pronounced local dip below `1–2h` (`52.83%`, 11 tasks), `4–8h` (`32.41%`, 21–24 tasks), and `>=8h` (`17.94%`, 25–31 tasks). Five of these 7 tasks belong to families (`F15, F40, F52, F54`) absent from `>=4h`, so they remain inside Strict Family-Disjoint `<4h` training.
   - **Single-family removal (`LO24FO`)**: Removing single-item **`Family F15`** (`item 44`, `120.0` min, `weight = 1.0`, `0/23` pass) flips the 23-system mean sign from `-3.00 pp` to **`+1.41 pp`** (`16+/7-/0=`). However, **no single `2–4h` family removal restores the `<2h` universal-overprediction regime (`+18.60 pp`, `22+/1-/0=`)**: across all 6 single-family removals (whether dropping only `2–4h` items or the entire family from `<4h`), `7–8` systems remain negative and `MAE` stays `9.93–11.23 pp`, because low pass rates span multiple `2–4h` families rather than a single outlier family.

## 4. Offline Reproduction (Python 3 Standard Library Only)
```bash
python3 rebuild_longholdout.py
```

## 5. File Inventory
- `design.md` — Local study plan (with wording errata) and post-hoc exploratory addendum.
- `LongHoldout.html` — Standalone offline bilingual interactive report (English default, `#zh` / button toggle for Simplified Chinese).
- `analyze_longholdout.py`, `build_longholdout.py`, `test_longholdout.py`, `rebuild_longholdout.py` — Pure-stdlib computation, HTML build, verification, and clean-archive scripts.
- `longholdout_systems.csv`, `longholdout_summary.csv`, `longholdout_item_predictions_4h.csv`, `longholdout_lotfo_4h.csv`, `longholdout_overlap_timing.csv`, `longholdout_missing_scope.csv` — Original plan tables (`5,207` item rows; `92` system-cutoff rows).
- `longholdout_fixed_test_systems.csv`, `longholdout_fixed_test_summary.csv`, `longholdout_decomp_2to4h.csv`, `longholdout_lo24fo.csv`, `longholdout_2to4h_items.csv` — Post-hoc exploratory fixed-test & decomposition tables.
- `agents.csv`, `people.csv`, `results.csv`, `sources.csv` — Unmodified public anonymous summary inputs.
