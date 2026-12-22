# OnePair Evidence Pack

[中文说明](README.zh-CN.md)

This guide summarizes historical task coverage across 23 released AI systems on 228 tasks from the METR Time Horizons 1.1 public release. Upstream data and documentation come from [METR Time Horizons](https://metr.org/time-horizons/), with file names, byte counts, SHA-256 hashes, and URLs recorded in [sources.csv](sources.csv).

[Open the interactive report](OnePair.html) · [Inspect task counts](one_pair.csv) · [Browse the pairs](agent_pairs.csv)

## Which tasks inform the choice matters

Hold the same 13 systems fixed and allow four attempts in total per task. A task needs one success. Before selecting systems and allocating attempts, exclude the entire family being scored. Each entry is the expected number of additional tasks covered by splitting attempts across two systems compared with retrying one system.

| Pool used for selection | Score on 165 tasks | Score on 228 tasks |
| --- | ---: | ---: |
| The 165 tasks with at least one human pass | −2.07 | −2.47 |
| All 228 tasks | +0.67 | +0.62 |

Changing the selection pool flips the sign. Expanding the scoring pool alone preserves the sign. A few families account for most of the change. This is a historical replay and gives no general ranking for deployed systems. The chosen pair can differ across folds. See the [four comparisons](crossselect_summary.csv) and [262 held-out groups](crossselect_folds.csv).

### A task outside the scoring set changes the choice

Keep the same 165 tasks for scoring. Add each of the other 63 tasks individually to the selection pool. Only task 71 changes the sign, moving the mixed strategy from 2.07 fewer expected tasks to 0.65 more. Both recorded human attempts on task 71 failed. It never enters the scoring set. Among 1,953 ways to add two tasks, all 62 reversals include task 71. The family being scored is always excluded from selection.

The finding depends on these samples, rules and historical records. Numbers identify rows in the supplied tables. See [individual changes](maskgain_item_ablation.csv), [two additions](twomarks_add2_pairs.csv) and [two removals](twomarks_rem2_pairs.csv). The rebuild runs `analyze_maskgain.py`, `analyze_twomarks.py` and the independent check `check_outside.py`.

## Main Findings

On the 165 tasks with at least one recorded human pass, checking all 253 system pairs at the 50% or higher cutoff (`wins / runs >= 0.5`) yields one full-coverage pair. That pair combines system 16 (`GPT-5.1-Codex-Max (Inspect)`) and system 23 (`Claude Mythos Preview (early)`). Five other pairs reach 164 of 165 tasks, missing either task 97 or task 160. Under a strict majority rule (`wins / runs > 0.5`), no pair reaches full coverage, and the highest pairs cover 163 of 165 tasks.

When all 165 tasks are grouped into 52 task families and each family is held out in turn, the selected pairs collectively cover 164 of 165 tasks (99.39%, missing task 97). The single-system baseline (system 23) covers 163 of 165 tasks (98.79%, missing tasks 97 and 160). Ties are broken deterministically. Single-system selection picks the highest training coverage and then the smallest system ID. Pair selection picks the highest training union coverage, then the highest sum of individual training coverages, and then the smallest ID pair. Under the strict majority rule (`wins / runs > 0.5`), both the held-out pair and the held-out single system cover 162 of 165 tasks (98.18%).

Across all 228 tasks at the 50% or higher cutoff, the best single system covers 208 tasks, the best pair covers 211 tasks, and the union of all 23 systems covers 212 tasks. Thirteen of the 228 tasks record zero passes across all 23 systems (1,412 runs). Ten of those 13 tasks were attempted by humans with zero passes, and three have no human runs.

| Task set and rule | Best single | Best pair | All 23 union |
| --- | --- | --- | --- |
| 165 tasks, `>= 50%` | 163 | 165 | 165 |
| 165 tasks, `> 50%` | 162 | 163 | 165 |
| 165 tasks, 52-family holdout `>= 50%` | 163 | 164 | not tested |
| 165 tasks, 52-family holdout `> 50%` | 162 | 162 | not tested |
| All 228 tasks, `>= 50%` | 208 | 211 | 212 |
| All 228 tasks, `> 50%` | 206 | 207 | 210 |

## Different Conditions For Humans And Systems

The human filter and the system cutoff are different conditions. A task enters the 165-task subset when recorded human runs contain at least one pass (`positives > 0`, 557 passes across 705 human runs). The full 228 tasks also include 23 tasks attempted by humans with zero passes and 40 tasks without human runs. By contrast, a system or pair covers a task only when at least half of its recorded runs pass (`wins / runs >= 0.5`).

## Two Four-Draw Budgets

The full table covers 23 systems. To replay four draws per task without replacement, a system needs at least 4 recorded runs on every task in the set. That leaves 15 complete systems on the 165-task subset and a fixed panel of 13 complete systems on all 228 tasks.

In the **per-system 4-draw budget** (8 total runs per task), each of two systems draws 4 runs and the task counts as covered if either system passes the cutoff separately. On the 15 complete systems across 165 tasks, pair `16+23` expects 164.60 tasks covered with a 64.00% chance of covering all 165 under the `2 of 4` rule. Under `3 of 4`, pair `16+23` drops to 163.40 expected tasks and a 4.00% full-coverage chance.

In the **shared 4-draw total budget** (4 total runs per task), one or two systems split 4 runs total (`4+0`, `3+1`, or `2+2`). The task counts as covered when combined successes reach at least `c` (`c >= 1`, `c >= 2`, or `c >= 3`). Ties break by highest expected coverage and then smallest tuple of model IDs and run counts.

Under the shared 4-draw budget with at least 1 success (`c >= 1`) and 52-family or 79-family holdout, mixed selection trails single selection on the 165-task subset by `-2.07` expected tasks (`161.93` vs `164.00`). On all 228 tasks, mixed selection leads single selection by `+0.62` expected tasks (`211.62` vs `211.00`). Running the same comparison on the fixed 13-system panel produces the exact same figures for both rows. On all 228 tasks, subtracting the single largest positive-contributing family (family 32, `+0.83`) turns the gap into `-0.22` expected tasks. That `-0.22` figure is an arithmetic subtraction only and does not re-select systems.

| Shared 4-draw (`c >= 1`) holdout | Systems | Holdout single | Holdout mixed | Mixed minus single | Outcome notes |
| --- | --- | --- | --- | --- | --- |
| 165 tasks, 52 families | 15 | 164.00 | 161.93 | -2.07 | 0 mixed wins, 3 single wins, 49 ties |
| 165 tasks, 52 families | 13 fixed | 164.00 | 161.93 | -2.07 | 0 mixed wins, 3 single wins, 49 ties |
| All 228 tasks, 79 families | 13 | 211.00 | 211.62 | +0.62 | 2 mixed wins, 6 single wins, 71 ties |
| All 228 tasks, minus family 32 | 13 | not re-run | not re-run | -0.22 | arithmetic subtraction of `+0.83` |

Most family-holdout folds are tied, and the gaps are small compared to the task counts. These numbers do not support claiming that either single-system allocation or mixed allocation is always better.

## Boundary Sensitivity And Limitations

This package analyzes historical binary outcomes from one public snapshot using independent sampling without replacement. System 16 on task 160 (`HCAST`) and system 23 on task 6 (`RE-Bench`) both sit at exactly `3/6`. Losing one pass in either cell removes the full-coverage pair. Across 3,777 system-task cells (20,193 runs) in the 165-task subset, flipping one pass to a failure breaks full coverage in 2 cells (6 run flips). Flipping one failure to a pass creates additional full-coverage pairs in 2 cells (7 run flips, task 160 for systems 22 and 23). These flips measure threshold sensitivity rather than data errors.

These counts do not show that human ability has been surpassed, that two models collaborate or coordinate, or that future systems will preserve these patterns.

## Base And Derived Tables

Five base tables anchor the package.

| Base file | Contents |
| --- | --- |
| `agents.csv` | 23 evaluated systems with release dates and summary horizon metadata |
| `people.csv` | Human attempt counts and passing counts across the 228 tasks |
| `results.csv` | 5,207 system-task cells with binary win counts, run counts, sources, and timing tags |
| `human_attempts.csv` | 773 individual human runs |
| `older.csv` | Aggregated earlier release (170 tasks, 41,629 runs) for appendix comparison |

Derived tables are listed below with exact file names matching this folder.

| Topic | Files |
| --- | --- |
| Human partition and coverage | `human_partition.csv`, `task_matrix.csv`, `agent_summary.csv`, `agent_pairs.csv`, `smallest.csv`, `one_pair.csv`, `timeline.csv` |
| Sensitivity and per-system replay | `sensitivity.csv`, `replay.csv`, `budgets.csv`, `sensitive_items.csv`, `omitted.csv`, `matchbudget_complete_pairs.csv`, `matchbudget_incomplete_pairs.csv`, `matchbudget_critical_tasks.csv` |
| Single-result flip audit | `summary_onemark.csv`, `critical_flips_onemark.csv`, `loo_strict_onemark.csv` |
| Family and item blind selection | `blindpick_summary.csv`, `blindpick_lofo_folds.csv`, `blindpick_loio_folds.csv` |
| Shared 4-draw total budget | `equalcost_summary.csv`, `equalcost_lofo_folds.csv`, `equalcost_all_schemes.csv` |
| Budget shift and fixed 13-system panel | `budgetshift_summary.csv`, `budgetshift_lofo_folds.csv`, `fixedpanel_summary.csv`, `fixedpanel_lofo_folds.csv` |
| Appendix and version bridge | `bridge.csv`, `versions.csv`, `item_summary.csv`, `comparisons.csv`, `omissions.csv`, `single_agents.csv`, `pair_checks.csv` |

## Reproduction Steps

Use **Python 3.10+** with standard libraries only. Run the offline rebuild driver from this folder.

```bash
python3 rebuild.py
```

The script checks all five base tables and snapshots their SHA-256 hashes. It runs `coverage.py`, `budget.py`, `bridge.py`, `compare.py`, `analyze_matchbudget.py`, `audit_onemark.py`, `analyze_blindpick.py`, `analyze_equalcost.py`, `analyze_budgetshift.py`, and `analyze_fixedpanel.py`. It then runs `verify.py`, `check_draws.py`, `check_mark.py`, `check_blind.py`, `check_equal.py`, and `check_panels.py`, and confirms the five base tables remain unchanged.

The package includes the [interactive report](OnePair.html). The rebuild also runs `analyze_crossselect.py`, `check_cross.py`, `build_onepair.py` and `test_onepair.py`. See the [threshold table](frontpair_summary.csv).

## Optional Upstream Fetch

The optional helper `upstream.py --fetch` requires internet access, `curl`, and `PyYAML`. It was not run during this offline audit.

## Appendix

Files `versions.csv` and `bridge.csv` compare the earlier release (33 systems, 154 tasks with at least one recorded human pass, 141 shared with version 1.1) against version 1.1. Within the subset of tasks that have at least one recorded human pass, 7 tasks with zero passes in the earlier release receive at least one passing run in version 1.1. Sharing the same task ID across releases does not guarantee that a task itself was never updated.

The file `plan.md` describes an exploratory release-date split used only to compare task ordering. It does not change the coverage audit above.
