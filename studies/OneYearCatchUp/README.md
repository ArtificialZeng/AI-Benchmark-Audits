# If you waited one year, could a smaller open model match the best AI score?

[English](README.md) · [简体中文](README.zh-CN.md) · [Index / 索引](../../README.md)

**For 326 of 331 dates in 2024, a smaller open-weight model reached that day’s best ECI score within a year. For the same calendar dates in 2025, the count fell to 103.** One model’s score has a large influence on that comparison.

![Dates with a match by the deadline in 2024 and 2025](dates.svg)

[Epoch AI’s study](https://epoch.ai/data-insights/laptop-open-models-eci-gap) estimates an average gap of 11.2 months between two fitted trends and reports that the gap grew over time. Here the deadline is fixed. For each target date, we took the highest Epoch Capabilities Index (ECI) score among models released by then. We asked whether an open-weight model with fewer than 40 billion total parameters had reached that score by day 365. A tie counts. This retrospective comparison uses the scores in the December 21, 2026 refit throughout.

## How one score changes the picture

From April 22 to June 9, 2025, the target was o3 at 146.9. From June 10 to August 6, it was o3-pro at 147.3. Across both stretches, the best small model available by the corresponding deadline was Qwen3.6 27B at 146.7. A single release therefore affects 107 target dates.

| Scenario | 2025 targets reached | Share |
|---|---:|---:|
| Published scores | 103 / 331 | 31.12% |
| Add 0.5 points to every small-model maximum | 154 / 331 | 46.53% |
| Add 0.6 points to Qwen3.6 27B alone | 210 / 331 | 63.44% |
| Add 0.6 points to every small-model maximum | 212 / 331 | 64.05% |

The changes are hypothetical. Neither the reasoning here nor the source data establish that a score should be changed. One-decimal display rounding alone did not change any classification in the reported checks. The uncertainty of the index itself could be larger. A counterexample to a blanket slowdown is August 14 through October 6, 2025. All 54 target dates in that stretch had a match by the deadline.

## Reading the result

- The matched window runs from January 25 through December 21 each year, excluding February 29 as a target date. Releases on leap day still count. Later 2025 dates lack a full follow-up year in this snapshot.
- The reported drop is 67.37 percentage points. The report gives 69.79 points when each month gets equal weight. Days often share a model record, so the 331 observations cannot be treated as independent trials.
- The test uses release dates and retrospectively refitted scores. It cannot tell us what scores a developer saw at the time, how fast a laptop ran a model, or whether the models could solve the same individual tasks. The source lists record holders only.

## Data and checks

Source credit goes to [Avery Yen, Epoch AI, December 22, 2026](https://epoch.ai/data-insights/laptop-open-models-eci-gap), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The archived CSV files contain [24 overall records](eci_all_models.csv) and [12 small open-weight records](eci_open_weight_under_40b.csv). [epoch_input.py](epoch_input.py) labels the cohorts and combines the tables into [EP01.txt](EP01.txt), preserving dates and score precision. The charts above use the date runs in the reported output. The deadline comparison and sensitivity tests are our application of those data.

Both CSVs were fetched again for release and the merged input matched the supplied bytes. The standard-library program uses daily iteration and a separate calculation over intervals between record changes. An independent team can compare the intervals against the tables, then extend the test to 2026 dates after December 21, 2027 using one consistent score vintage for all years.

## Verification status

The [script](verify.py) matches the byte count and SHA-256 in the delivery. The [output](reported-output.txt) is an extract from Gemini’s report. Independent numerical replication is pending.

```sh
shasum -a 256 -c SHA256SUMS
python3 verify.py
```
