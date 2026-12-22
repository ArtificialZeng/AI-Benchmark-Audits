# Which successes did the next cohort miss?

[English](README.md) · [简体中文](README.zh-CN.md) · [All studies in this field](../../README.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.md)

The 2026 cohort passed **214 of 228** tasks at least once, up from 206 in 2025. One task passed in 2025 had no recorded success in the 2026 cohort.

Look for Item 71 under the any-success rule. One 2025 system passed three of six attempts. Each of the five 2026 systems recorded zero successes in six attempts. The second table distinguishes cohort coverage from cumulative coverage.

**Limits**　This exploratory comparison follows different groups of systems. It does not establish a regression in any individual model. The equal-budget calculation and alternative pass thresholds are sensitivity checks.

## Data and methods

[itemfrontier_regressions.csv](evidence/itemfrontier_regressions.csv) · [itemfrontier_summary.csv](evidence/itemfrontier_summary.csv) · [itemfrontier_equal_budget.csv](evidence/itemfrontier_equal_budget.csv)

[Evidence ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/TaskRetention/TaskRetention-evidence.zip) · [Browse files](evidence/)

The anonymous extracts come from [METR Time Horizons 1.1](https://metr.org/time-horizons/) and its [task results](https://metr.org/assets/task_results_1_1.yaml). See [sources and checksums](evidence/sources.csv) and [the related gain decomposition](../NewGround/README.md).

Run from the extracted study folder or the evidence directory with Python 3.

~~~sh
python3 analyze_itemfrontier.py
~~~
