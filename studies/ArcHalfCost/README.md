# What does half the budget buy on ARC-AGI-3?

[English](README.md) · [简体中文](README.zh-CN.md) · [Project index](../../README.md)

**Only one of 16 eligible models gained at least 10 percentage points with a provider adapter costing at most half as much as the model's best standard result.** The hypothesis required eight. For 15 models, no displayed adapter configuration came in under the cap, even before comparing scores.

The [previous comparison](../AdapterPairs/README.md) held reasoning effort fixed. Here the standard baseline gets its highest score at any displayed effort. The adapter can also change effort, provided it stays within budget. Both sides benefit from knowing the scores in advance.

## Three budgets, three different questions

| Budget relative to the cost of each model's best standard result | Reported models gaining at least 10 points |
| --- | ---: |
| At most 50% | 1 of 16 |
| At most 74.72464243% | 8 of 16 at the reported break-even point |
| No cap | 13 of 16 |

The exact budget fraction for eight passes is `2701825679/3615709077`, set by Claude Sonnet 5.6. For GPT-6.1 Sol, the cheapest qualifying adapter missed the half-cost threshold by just $0.555980 in the recorded evaluation. Rounding costs beforehand could change that decision.

The one pass was GPT-6.2 Astra. Its best standard setting (Max) scored 70.31% at a reported $29,505.92. The XHigh adapter scored 100% at $13,357.55. A different adapter setting can clear the ten-point threshold for less. The [full output](reported-output.txt) separates the best score under budget from the lowest price that meets the gain target.

## How to read the comparison

- The [official leaderboard](https://arcprize.org/leaderboard) snapshot was captured on December 28, 2026, Beijing time. Its 190 visible semi-private evaluations formed 37 groups by provider, model name and release date. Sixteen groups across five providers had at least two distinct effort levels on each side. The output lists all 21 exclusions.
- Each eligible group counts once. Tied scores favor lower cost, then the lexicographically first model ID. A missing affordable configuration counts as a failure. The half-cost rule and the ten-point target were fixed before this comparison.
- Dropping any one provider leaves the result below half. Excluding the five models flagged for version or coverage issues leaves one pass in eleven. Neither sensitivity test establishes causation.
- The reported cost covers the evaluation, not a quoted price for a future workload. The snapshot cannot isolate implementation, deployment, pricing or model-version effects. For a prospective test, take each previously unseen model at its first eligible multi-effort snapshot and keep the thresholds unchanged.

## Data

The Python file contains the input table. To check a matching snapshot, take displayed entries from `groups[].rows[].evaluations.v3_Semi_Private` and `providerAdapterEvaluation`. Identify adapter entries by the `-provider-adapter` suffix. The output records the page and table digests.

## Verification status

Gemini supplied the [Python verifier](verify.py) and [reported output](reported-output.txt). We checked the input records against the frozen task and the source bytes against the reported digest. The code parses. Independent execution and external scientific review are pending. From this directory, run `python3 verify.py` with Python 3.11 or later. Only the Python standard library is needed. [File checksums](SHA256SUMS) cover this directory.
