# AI benchmark audits

[English](README.md) · [简体中文](README.zh-CN.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.md)

## Public data notes

**4 studies · 10 records** · [Research index](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/research/README.md#field-ai-benchmark-audits)

| Study | One reported finding | Records |
|---|---|---|
| [AI agents across tasks, tools and repeated runs](studies/AgentComparisons/README.md) | In 17 of 205 matched comparisons, switching between general and specialised agents changed which model led. Both margins exceeded five percentage points. | [129](studies/AgentComparisons/README.md#r129) · [153](studies/AgentComparisons/README.md#r153) · [246](studies/AgentComparisons/README.md#r246) |
| [Translation, token counts and unanswered questions](studies/LanguageBenchmarks/README.md) | The WMT26 specialised leaderboard winner CUNI-AR entered three of 23 tests. Among the 19 systems that entered all tests, TRIVE ranked first. | [150](studies/LanguageBenchmarks/README.md#r150) · [185](studies/LanguageBenchmarks/README.md#r185) · [220](studies/LanguageBenchmarks/README.md#r220) |
| [AI answers about the news](studies/NewsAssessments/README.md) | Journalists flagged 128 answers from four AI assistants for significant problems with the accuracy of direct quotations. Those answers made up 12.16% of the answers that contained quotes and 4.72% of all the core answers evaluated. | [192](studies/NewsAssessments/README.md#r192) · [193](studies/NewsAssessments/README.md#r193) · [194](studies/NewsAssessments/README.md#r194) |
| [Expert review bottlenecks in AI-assisted work](studies/ReviewBottlenecks/README.md) | In the GDPval model, initial expert review accounts for 96.0% of duration and 99.1% of cost in single-turn human-AI GPT-5 attempts; even zero-second inference lifts pass@1 efficiency only to 1.137x. | [263](studies/ReviewBottlenecks/README.md#r263) |

Gemini (Carbon, High) analysed public sources for these notes. The figures have not been independently recalculated for publication. Some records revisit the same data or report results from the cited authors.

## Can an adapter beat the best standard score at half the cost?

[ARC-AGI-3 budget test](studies/ArcHalfCost/README.md) · One model in 16 gained at least ten points at half cost. Eight needed a budget of about 74.7%.

## Six games across nine other models

[Testing the fixed six](studies/ArcHoldout/README.md) · Six public games accounted for at least half the net gain in 3 of 9 models. The target was 7. Even the best common set chosen afterward covered only 4.

## Two ARC evaluation sets

[How much gain comes from six games?](studies/ArcEnvironmentGains/README.md) · Three series have complete public demo rows. The four-model test remains open, and leaderboard gains cannot be attributed using the demos.

## Why task IDs matter

[The same anonymous curves admit 14 passes or just one](studies/TaskPairing/README.md) · Reassigning complete synthetic histories between tasks changes the pass count by 13. Actual outcomes remain unknown.

## One continuous average curve

[All 15 counts from zero to fourteen](studies/TeamScalingCounts/README.md) · Synthetic examples share all smaller-team histories and the same mean at every instant. Actual task outcomes remain unknown.

## Speed and output budgets for 100 agents

[How many tasks meet both targets?](studies/TeamScaling/README.md) · Two synthetic examples match 54 chart points and 14 exponents. The qualifying counts are 0/14 and 14/14. Actual task outcomes remain unknown.

## Physics benchmarks

[Should you split three physics attempts?](studies/PhysicsTrialMix/README.md) · On 56 problems, the totals allow a 4.96 percentage point gain on both coverage measures. They also allow losses on both.

## Long-task evaluation

[One attempt against four](studies/OneAgainstFour/README.md) · On 73 long METR tasks, one attempt by the newer Claude system led four by its predecessor by **18.49 percentage points**. The GPT gap shifted from **+0.52** to **−0.40 points** under family weighting.

[How much do long-task gains depend on the choice of tasks?](studies/LongTaskFamilies/README.md) · After removing seven of 37 task families, the reported GPT-5.4 lead over o3 fell from **20.41 to 7.22 percentage points**. The other two systems kept leads above ten points under their own worst cases.

## A year to reach the frontier

[If you waited one year, could a smaller open model match the best AI score?](studies/OneYearCatchUp/README.md) · The reported share of target dates fell from **98.49% to 31.12%**. A hypothetical 0.6-point change to one record takes the later share above half.

## SWE-rebench · 100 tasks

[Where could DeepSeek repeatedly solve problems the leader missed three times?](studies/RepeatSolves/README.md) · The published group totals imply at least three such tasks for DeepSeek-V4.1 Flash under the common-task assumption. The lower bound comes from two small groups.

## FrontierEcon

[Two papers account for nearly all the gain from selecting by rigor](studies/FrontierEconSelection/README.md) · The reported strict score rises by 0.97 percentage points across 30 papers. Two papers supply 96.9% of the net gain. The source digest differs.

## FantasticML

[Can two models retain 41 of 45 research wins in held-out fields?](studies/FantasticMLHoldout/README.md) · The best pair in hindsight covered 41 tasks. Selection on six other fields gave 34–39 across the seven holdouts.

## Vending-Bench 3

[Does the valuation lead survive a different closing date?](studies/VendingSettlement/README.md) · Astra’s mean stayed ahead of Opus 5.6 across the final 90 days in the reported test. A fixed pairing can still produce just 50% wins. Replication pending.

## ARC-AGI-3 provider adapters

[Same model and effort](studies/AdapterPairs/README.md) · 26 of 27 pairs above the Standard score cutoff improved on both score and cost. Across all pairs, 55 of 78 did. Replication pending.

## ForecastBench across two releases

[ForecastBench across two releases](studies/ForecastRoster/README.md) · Only new entries exceeded the December superforecaster median. A returning team crossed it with a different entry. Replication pending.

## Gains on HLE-Verified

[Table 2 and the accompanying text](studies/HLEAttribution/README.md) give different full-set gains for six of seven models. The choice changes the attribution test at half a percentage point. Numerical replication is pending.

## How to read AI time horizons

**13 studies in this section** · Six analyses share the METR Time Horizons 1.1 archive. They ask separate questions about the same systems and tasks.

| Study | Finding | Evidence |
| --- | --- | --- |
| [How fast did the 50% horizon double?](studies/HorizonPace/README.md) | Across 23 system releases, the fitted horizon doubled every **122 days**. Omitting the earliest release reverses the apparent acceleration after 2025 began. | [CSV](studies/HorizonPace/evidence/HorizonPace/horizonpace_published_trends.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/HorizonPace/evidence/HorizonPace/HorizonPace.html) · [Evidence ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/HorizonPace/HorizonPace-evidence.zip) |
| [How many long tasks have measured human times?](studies/ClockCoverage/README.md) | Among 228 tasks, **five** have a measured human reference time of at least eight hours. Only one reaches 16 hours. | [CSV](studies/ClockCoverage/evidence/ClockCoverage/clockcoverage_high_end_items.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/ClockCoverage/evidence/ClockCoverage/ClockCoverage.html) · [Evidence ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/ClockCoverage/ClockCoverage-evidence.zip) |
| [Seven tasks changed the long-task forecast](studies/LongHoldout/README.md) | Adding seven examples with two to under four hours of reference time lowered predicted pass rates for **all 23 systems**, by 21.59 percentage points on average. | [CSV](studies/LongHoldout/evidence/LongHoldout/longholdout_fixed_test_summary.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/LongHoldout/evidence/LongHoldout/LongHoldout.html) · [Evidence ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/LongHoldout/LongHoldout-evidence.zip) |
| [Where did higher pass rates come from?](studies/NewGround/README.md) | Mean single-attempt success rose **8.76 percentage points** from the 2025 to the 2026 cohort. Nine tasks with no earlier recorded success account for 0.90 points of that gain. | [CSV](studies/NewGround/evidence/NewGround/newground_decomposition.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/NewGround/evidence/NewGround/NewGround.html) · [Evidence ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/NewGround/NewGround-evidence.zip) |
| [Which successes did the next cohort miss?](studies/TaskRetention/README.md) | The 2026 cohort passed **214 of 228** tasks at least once, up from 206 in 2025. One task passed in 2025 had no recorded success in the 2026 cohort. | [CSV](studies/TaskRetention/evidence/itemfrontier_regressions.csv) · [Evidence ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/TaskRetention/TaskRetention-evidence.zip) |
| [Two systems or four tries with one?](studies/OnePair/README.md) | With four tries per task, splitting attempts between systems changed expected coverage by **−2.47 or +0.62 tasks** on the same 228 tasks. The difference was which tasks informed selection. | [CSV](studies/OnePair/evidence/OnePair/crossselect_summary.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/OnePair/evidence/OnePair/OnePair.html) · [Evidence ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/OnePair/OnePair-evidence.zip) |

## Which files reach a benchmark run?

Follow one task from its pinned table to the downloaded bytes, then compare two separate tests of audio integrity and Office file packaging.

![AI benchmark audits](overview.svg)

## Multiple-choice text

| Study | Finding | Evidence |
| --- | --- | --- |
| [MMMLU choices](studies/ChoiceAudit/README.md) | Across 14 MMMLU language files, the labeled answer text matched another option in **244 of 196,588 rows**. A repeated string alone cannot establish a score change. | [Data](studies/ChoiceAudit/collisions.csv) |

## GDPval files

| Study | Finding | Evidence |
| --- | --- | --- |
| [When a pinned benchmark still changes](studies/MovingInputs/README.md) | Of 220 GDPval tasks, 12 received an attachment set matching neither release when the Inspect Evals converter used the 2025 task list with the February 2026 files. | [Data](studies/MovingInputs/tasks.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/MovingInputs/MovingInputs.html) |
| [Three audio tracks end at exactly 32 MiB](studies/At32MiB/README.md) | Three WAV files in two GDPval tasks end at 33,554,432 bytes, before their declared audio ends. The earlier drum track contains another 20.635 seconds. | [Data](studies/At32MiB/lengths.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/At32MiB/At32MiB.html) |
| [What one Office file byte reveals](studies/Byte07/README.md) | On 1,040 held-out pairs, a one-byte rule identified the published expert file 962 times, missed once and abstained 77 times. | [Data](studies/Byte07/pairs.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/Byte07/Byte07.html) |

## What to keep in mind

* **MovingInputs**　Only five files differed in the selected content checks. The 62 byte changes cannot be translated into a score change.
* **At32MiB**　Other files exceed 32 MiB. All five requested edit points precede the cut. This cannot establish a repository limit or a scoring effect.
* **Byte07**　Repacking erases the signal. The rule detects a packaging convention. It cannot identify an author or establish what any grader saw.

## Reproduce offline

Download the [complete repository](https://github.com/ArtificialZeng/AI-Benchmark-Audits/archive/refs/heads/main.zip) and open the HTML files locally. The following commands run from the repository root with Python 3.10 or later. Each study lists its source versions, optional retrieval steps and checksums.

~~~sh
(cd studies/MovingInputs && python3 verify.py)
(cd studies/At32MiB && python3 check.py)
(cd studies/Byte07 && python3 check.py && python3 second_count.py && python3 replicate/verify_observations.py)
~~~

Independent analysis of public data, with source dates in the study notes. Source credits and data terms appear in the individual studies. The original providers have not endorsed these interpretations.
