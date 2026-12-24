# Can two models retain 41 of 45 research wins in held-out fields?

[English](README.md) · [简体中文](README.zh-CN.md) · [Index / 索引](../../README.md)

**The selection rule fell short even with favorable ties.** Choosing a cross-vendor pair after seeing every score covers 41 tasks. When each field is hidden during selection, Gemini reports 34 to 39 wins in total. The difference matters to teams that must choose the models before seeing a new field’s scores.

| Protocol | Tasks above the human reference |
|---|---:|
| Best score across all seven columns | 45 / 48 |
| Best single column in hindsight | 34 / 48 |
| Best cross-vendor pair in hindsight | 41 / 48 |
| Hold out each field, least favorable training ties | 34 / 48 |
| Hold out each field, most favorable training ties | 39 / 48 |

## What failed

The target was 90% of 45 wins, requiring at least 41. On each fold, maximize coverage over the other six fields among 20 cross-vendor pairs. A task counts if either model strictly beats its human reference. Apply each tied training winner to the unseen field. Sum the minima across folds for the primary test and the maxima for an optimistic bound. The selected pair may change by fold. Neither tie bound is a deployable tie breaker.

The language-model fold exposes a gap even without ties. Its sole training winner covered 7 of 11 tasks. The full seven-column set covered all 11. Counting four fallback cells as losses gives 33–36 of 48, and dropping the two affected rows gives 32–37 of 46.

## Scope and next test

The input follows [FantasticML, Table 2 and Appendix F](https://arxiv.org/abs/2612.03329v1). Each row gives the row ID, field ID, human score and seven scores in paper order. The log maps field IDs and model names. This is coverage from published scores. It assumes both candidate runs are available and the better result can be recognized. It does not show general scientific ability, statistical significance or that every pair-selection rule would fail. An independent team could freeze one pair and its tie rule before the next [benchmark release](https://fantastic-ml.com/leaderboard).

## Check the result

The [input](data.txt) matches the bytes embedded in the [script](verify.py). Both SHA-256 digests match the Gemini delivery. The [reported output](reported-output.txt) comes from Gemini’s report. Independent numerical replication is pending. Run from this directory with Python 3.11 or later using the standard library.

```sh
shasum -a 256 -c SHA256SUMS
python3 verify.py
```
