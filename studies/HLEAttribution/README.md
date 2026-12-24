# Can the revised questions account for the whole score increase?

[中文](README.zh-CN.md) · [Table 2 data](table2.txt) · [Python audit](hl01_audit.py) · [Reported output](reported-output.txt) · [Collection](../../README.md)

[HLE-Verified v4, page 12](https://arxiv.org/pdf/2602.13964v4#page=12) reports gains on a full evaluation set and on its revised subset. **Six of the seven full-set gains differ between Table 2 and the accompanying text.** The choice of figures changes the answer to a simple attribution test.

Suppose the same equally weighted questions were scored twice, the edited share was the same for all models and the contribution from unchanged questions stayed fixed. Under those assumptions the full gain would equal the edited share times the gain on edited questions. The audit asks whether one share can come within **0.5 percentage points** of every model’s full gain. This tolerance was chosen for the audit.

## Two rows decide the table test

Using the four accuracy columns and allowing for their printed precision, Gemini reports that DeepSeek-V3.2 needs an edited share of at least **27.65%** to fit. Qwen3-Max-Thinking needs at most **25.58%**. There is no overlap. At the best common share, about 26.69%, the largest remaining gap is **0.879 percentage points**. That share describes the best fit to the printed numbers. The actual share is unknown.

| Inputs | Smallest possible largest gap, percentage points | Within 0.5? |
|---|---:|---|
| All seven rows of Table 2 | 0.879 | No |
| Same table without DeepSeek-V3.2 | 0.340 | Yes |
| Same table without Qwen3-Max-Thinking | 0.517 | No |
| Six models with both gains in the text | 0.325 | Yes |

The last two tests help separate the effect of dropping Qwen from the effect of switching to the text. Removing Qwen alone leaves the gap above the cutoff. The [reported log](reported-output.txt) contains all seven omissions, rounding choices and alternative calculations.

## What page 12 says

Gains are percentage points. The dash marks an omitted number. The source values are preserved even where they differ.

| Model | Full, table | Full, text | Revised, table | Revised, text |
|---|---:|---:|---:|---:|
| Gemini3-pro | 7.78 | 7.58 | 29.94 | 29.94 |
| GPT-5.2-High | 9.95 | 9.95 | 38.04 | 38.04 |
| Claude-Opus4.5 | 8.80 | 8.68 | 33.96 | 32.94 |
| Grok-4.1-fast-reasoning | 9.06 | 9.26 | 34.82 | 34.82 |
| Claude-Opus4.6 | 7.85 | 7.75 | 30.13 | 30.13 |
| Deepseek-V3.2 | 11.50 | 10.79 | 39.58 | 39.58 |
| Qwen3-Max-Thinking | 8.20 | 8.92 | 34.28 | — |

## What remains open

Section 5.1 specifies text-only evaluation by default, five sampled completions per item and a revised subset limited to question or answer changes. A rationale-only edit does not qualify. Applying a release-wide revision rate would mix denominators.

A fresh sample of responses can change measured performance even on unchanged questions. Different denominators or scoring could also affect the comparison. Neither the cause nor the correct version of each discrepancy follows from these aggregates. The result does not establish misconduct, a model ranking change or statistical significance.

To check the attribution, an independent evaluator could use anonymized item identifiers, inclusion flags, question or answer revision flags, model versions, weights, scoring versions and paired correctness counts. Holding unchanged responses fixed would isolate the contribution from edited items. No question content is required.

## Method and reproduction

For each accuracy allow half a unit of the last displayed digit in either direction. The two printed gain columns enter only the controls. For each proposed share from zero to one, compare the interval of possible full gains with the scaled interval of edited gains. The script minimizes the largest distance by checking endpoints and intersections of straight lines using rational arithmetic.

Run `python3 hl01_audit.py table2.txt` with assertions enabled. The standard-library script includes the prose controls. Section 9 of its output illustrates hypothetical resampling variation. Those sample sizes are assumptions.

Source data adapted from [Zhai et al., HLE-Verified v4](https://arxiv.org/abs/2602.13964v4), Table 2 and §5.2. We checked the aggregate transcription and verified that the exported script parses and matches the reported SHA-256, `c62661b07254686d6dbb54ea2cb81065b2a2bdcba318ae6405d414390b7dd245`. The output is an extract of Gemini’s report with exported spacing. Independent numerical reproduction is pending.
