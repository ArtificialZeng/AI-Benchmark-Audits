# Retrospective Holdout Study Design & Post-Hoc Exploratory Addendum (`LongHoldout`)

## Editorial Wording Errata Note
This study follows a local analysis plan that had no verifiable timestamped public registry prior to data access. Accordingly, all documentation and outputs describe this work strictly as a **retrospective holdout study, with 4 hours as the primary comparison specified in the original plan** (回顾性留出研究，4 小时为原方案指定主比较). All original primary specifications and original sensitivity checks are preserved below in their original order (Sections 1–3). Section 4 records **post-hoc exploratory analyses** formulated *after* observing the original moving-cutoff results to decompose why forecast direction shifted between the 2-hour and 4-hour splits; 1-hour and 2-hour splits remain secondary/exploratory comparisons and do not replace 4 hours as the primary comparison.

## 1. Research Question & Scope (Original Plan)
Can a duration-based pass-rate curve fitted **exclusively** on shorter tasks (`minutes < T_cut`) forecast a system's empirical AI pass rate on longer tasks (`minutes >= T_cut`) within METR Time Horizons 1.1?

- **Study type & scope boundary**: Retrospective out-of-range holdout evaluation on already-published anonymous summary tables from METR Time Horizons 1.1 (`https://metr.org/time-horizons/` and `https://metr.org/assets/task_results_1_1.yaml`; upstream file digests in `sources.csv`). Results describe only these 23 evaluated systems on this 228-task suite and must not be generalized to the broader AI industry. Out-of-range holdout extrapolation does **not** test whether METR's official full-sample curve or `p50` horizon metric is right or wrong.
- **Measurement definitions**: `minutes` is **human reference completion duration** (measured human baseline or expert human duration estimate), **not** autonomous machine wall-clock runtime. AI pass rates (`wins / runs`) are taken directly from aggregated trial counts in `results.csv`; only the human reference duration carries `timing == "baseline"` vs. `timing == "estimate"` provenance.
- **Strict leakage firewall**: `agents.csv` is read **solely** for `model` ID, `name`, `date`, and `key`. Published full-sample `slope`, `intercept`, `score`, `p50`, `p80`, and `crosscheck` are **never** read into fitting, sample selection, tuning, or prediction, and no training task ever enters holdout scoring.

## 2. Primary Specification: 4-Hour Holdout Split (Original Plan)
- **Primary cutoff (`4h_primary`)**: `T_cut = 240.0` minutes (`4.0` hours).
  - **Training set (`Train_Main`)**: All evaluated tasks for system `m` with `minutes < 240.0` (`166–173` tasks across `44–47` families).
  - **Test set (`Test_Main`)**: All evaluated tasks for system `m` with `minutes >= 240.0` (`46–55` tasks across `32–37` families).
  - **Missing evaluations**: Nineteen systems evaluate all 228 tasks; four earlier systems (`M01, M06, M07, M08`) lack `2–15` HCAST tasks. Missing items are excluded from that system's scope and documented explicitly without imputation.
- **Per-system curve fitting**:
  - Fit weighted Bernoulli logistic regression independently for each system `m` on `Train`:
    `P_hat(i) = 1 / (1 + exp(-(b0 + b1 * log2(minutes_i))))`
    using official task weights `w_i = weight` and empirical pass rates `y_i = wins_i / runs_i` from `results.csv`, solved via damped Newton-Raphson from `(b0, b1) = (1.0, -0.5)`.
  - Flag statistical high-variance fits (`WARN_HIGH_SLOPE_SE` when Fisher `SE(b1) >= 0.30`; `WARN_SPARSE_TAIL` when weighted training wins or losses `< 5.0`) alongside hard degeneracy checks without altering or imputing estimates.
- **Prediction, units & anti-cancellation summary**:
  - Evaluate `Pred_m` and `Act_m` as official-weighted pass rates (in `%`) over `Test`, and define signed forecast error in **percentage points (`pp`)**:
    `Error_pp = Pred_m - Act_m` (`> 0` = overprediction; `< 0` = underprediction; `== 0` within `1e-9` = tie).
  - Report equal-weighted 23-system mean error (`pp`), median error (`pp`), mean absolute error (`MAE`, `pp` — noting how many individual systems lie below vs. above the mean rather than implying every system exceeds `MAE`), `RMSE` (`pp`), positive / negative / tie system counts, and best-calibrated counterexamples. Because all 23 systems share the same 228-task pool, cross-system summaries are descriptive statistics over correlated evaluations, not 23 independent experiments.

## 3. Secondary & Sensitivity Checks (Original Plan Order)
1. **Strict family-disjoint holdout (`Train_StrictFam`)**: Remove from `< T_cut` training every task whose `family` appears in `>= T_cut` testing, refit `(b0, b1)`, and evaluate on the unchanged test set.
2. **Test subgroup split (`timing == "baseline"` vs. `timing == "estimate"`) & overlapping duration check**: Report errors separately on measured-timing (`baseline`) and estimated-timing (`estimate`) test tasks, and compare empirical pass rates across overlapping duration brackets (`[60, 240)` min and `[240, 1112]` min). Summary counts alone cannot separate unobserved task/source differences from human duration-estimation noise; neither pure task difficulty nor pure estimation error is claimed as the cause.
3. **Moving-cutoff comparisons (`1h`, `2h`, `8h`)**: Repeat moving-cutoff splits `< T_cut -> >= T_cut` at `T_cut in {60, 120, 480}` minutes.
4. **Simple non-extrapolating training-tail baselines**: Compare logistic extrapolation against the official-weighted mean pass rate of the longest training octave `[T_cut/2, T_cut)` (`2–4h` at `T_cut = 4h`) and top two octaves `[T_cut/4, T_cut)` (`1–4h` at `T_cut = 4h`).
5. **Cohort, weighting, common-scope & leave-one-test-family-out (`LOTFO`) checks**: Exclude preview systems (`21` systems), reweight test families equally (`1 / F_test`), restrict to the common `210`-task intersection evaluated by all 23 systems, and drop each of the `37` `>= 4h` test families one at a time.

## 4. Post-Hoc Exploratory Addendum: Fixed-Test-Set Decomposition of the 2h-to-4h Shift (Formulated After Observing Original Results)
In the original moving-cutoff results (Section 3.3), changing the split from `2h` (`fit <2h, test >=2h`: `+20.81 pp`, `23` positive / `0` negative / `0` ties) to the `4h` primary comparison (`fit <4h, test >=4h`: `-3.00 pp`, `15` positive / `8` negative / `0` ties) altered **both** the training sample and the test set simultaneously. To isolate why forecast direction changed without letting any training task enter holdout scoring, we add four post-hoc exploratory checks using the exact same logistic specification, weights, missingness rules, and 23-system scope:

1. **Fixed `>= 4h` empirical test-set comparison (`Fit <1h`, `Fit <2h`, `Fit <4h` -> identical `Test >=4h`)**:
   - Hold each system's evaluated `>= 240.0` min test set strictly fixed (`55` items / `37` families for 19 full-scope systems; `47, 50, 46, 54` items for `M01, M06, M07, M08`; `1,242` system-item evaluations total) and compare curves fitted on `< 60` min (`<1h`), `< 120` min (`<2h`), and `< 240` min (`<4h`), reporting per-system errors, `MAE`, positive/negative/tie counts, `baseline` vs. `estimate` test subgroups, strongest counterexamples, and the strict family-disjoint version (deleting from each training window all tasks sharing a `family` with the fixed `>= 4h` test set).
2. **Fixed `>= 8h` control test-set comparison (`Fit <1h`, `Fit <2h`, `Fit <4h`, `Fit <8h` -> identical `Test >=8h`)**:
   - Hold each system's evaluated `>= 480.0` min test set strictly fixed (`31` items / `23` families for 19 full-scope systems; `26, 28, 25, 30` items for `M01, M06, M07, M08`; `696` system-item evaluations total) and compare `<1h`, `<2h`, `<4h`, and `<8h` fits (both Main and Strict Family-Disjoint against the fixed `>= 8h` test families).
3. **Exact leakage-free two-step decomposition of the `2h -> 4h` moving-cutoff shift**:
   - Decompose `E(fit <4h, test >=4h) - E(fit <2h, test >=2h)` per system and across systems as:
     - **Test-set shift (`Delta_test`)**: `E(fit <2h, test >=4h) - E(fit <2h, test >=2h)` (holding the `<2h` fitted curve fixed while removing `[120, 240)` min items from the test set).
     - **Training-sample shift (`Delta_train`)**: `E(fit <4h, test >=4h) - E(fit <2h, test >=4h)` (holding the `>=4h` test set fixed while adding `[120, 240)` min items to training).
   - **Order / path dependence**: Sequential two-factor decompositions are path-dependent in general; here, the alternative path through `(fit <4h, test >=2h)` is **inadmissible** because it would score the `<4h` curve on its own `[120, 240)` min training tasks. Thus `(fit <2h, test >=2h) -> (fit <2h, test >=4h) -> (fit <4h, test >=4h)` is the unique leakage-free decomposition.
4. **Leave-one-`2–4h`-training-family-out (`LO24FO`) on the fixed `>= 4h` test set**:
   - Inspect the `[120, 240)` min (`2–4h`) training bracket (`7` HCAST items across `6` families, evaluated by all 23 systems) and refit `<4h` after removing one `2–4h` task family at a time (testing both removal of that family's `2–4h` items only and removal of the entire family from `<4h` training) to test whether a single family or the multi-family `2–4h` bracket as a whole drives `Delta_train`.
