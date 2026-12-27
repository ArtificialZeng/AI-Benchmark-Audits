# How much do long-task gains depend on the choice of tasks?

[English](README.md) · [简体中文](README.zh-CN.md) · [Index / 索引](../../README.md)

After removing seven of 37 task families, the reported GPT-5.4 lead over o3 fell from **20.41 to 7.22 percentage points**. The other two systems kept leads above ten points under their own worst cases.

## A ten-point test

On 55 shared METR tasks requiring at least four human hours, each task contributes its success rate relative to o3 (Inspect). Average within each family, then give the 37 families equal weight. A family is the part of the task ID before the first slash. The prediction required all three leads to exceed ten points after removing any set of up to seven families.

| System | All families | Lowest lead with seven removed |
| --- | ---: | ---: |
| GPT-5.4 | 20.41 | 7.22 |
| Claude Opus 4.6 (Inspect) | 34.24 | 20.14 |
| Gemini 3.1 Pro | 26.82 | 15.05 |

For each system, removing its largest family gains minimizes the surviving average at a fixed deletion count. Six removals already put GPT-5.4 at 9.01 points. The systems lose different families in this table, so the last column cannot rank them on a shared test set. Trial counts are finite. A fresh, withheld set of families would test whether the pattern persists.

## Data and verification

[METR Time Horizon 1.1](https://metr.org/blog/2026-01-29-time-horizon-1-1/) · [METR task results](https://metr.org/assets/task_results_1_1.yaml) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · 220 selected records / 筛选后的 220 条记录 · Version `799cc9c4b4483a93fc3445623a49ea1bd74fdeb2`

[Reported output](reported-output.txt) · [Code listing](audit.py) · [SHA-256](SHA256SUMS)

The script matches the SHA-256 listed in the report and contains the inputs. For an independent check, review it and use an isolated environment with Python 3.9+.

~~~sh
shasum -a 256 -c SHA256SUMS
python3 audit.py
~~~

Gemini supplied the analysis and output. Editorial checks covered provenance and claim scope. The calculations have not been independently rerun.
