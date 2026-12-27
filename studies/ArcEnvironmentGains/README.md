# Six environments account for much of the gain on the ARC-AGI-3 demos

[English](README.md) · [简体中文](README.zh-CN.md) · [Project index](../../README.md)

**The original four-model question remains unresolved.** We asked whether the same six environments explain at least half the gain from switching harnesses for each model at XHigh effort. The [public demos and the semi-private leaderboard](https://arcprize.org/faqs) cover different sets of games. The available data support a narrower comparison on the demos.

## What the public game records show

Across three series with complete rows, Gemini reports that **five of 25 environments suffice to explain half of each series’ net improvement**. No set of four reached that mark. The best common six were **BP35, G50T, LF52, M0R0, TU93 and WA30**.

| Series at XHigh | Mean gain over 25 demos, percentage points | Share of demo gain in the six | Mean gain over the other 19, percentage points |
| --- | ---: | ---: | ---: |
| [Claude Opus 5.6](https://arcprize.org/results/anthropic-claude-opus-5-6) | 6.73 | 98.72% | 0.11 |
| [Claude Sonnet 5.6](https://arcprize.org/results/anthropic-claude-sonnet-5-6) | 9.73 | 96.65% | 0.43 |
| [GPT-6.2 Astra](https://arcprize.org/results/openai-gpt-6-2) | 30.70 | 66.33% | 13.60 |

For Astra, the remaining 19 environments still show a sizable difference. The two Claude series have little room to improve on many of these demos. Scores at the ceiling can concentrate gains even when model capabilities differ widely.

For each game, subtract the Standard score from the Provider Adapter score, keeping any negative differences. Divide the sum on a candidate subset by the full 25-game sum for that series. Choose the subset that maximizes the smallest of the three shares. The reported worst share rises from 49.53% with four games to 59.38% with five and 66.33% with six. These games were selected on the same data. The six names are now fixed for a test on other models.

## Why the original test stopped

The [ARC Prize documentation](https://docs.arcprize.org/theory/intro-to-games) distinguishes **25 public demonstrations** from **55 semi-private environments**. In the December 27, 2026 extracts, averaging the public scores failed to match the leaderboard to within 10⁻⁸ for 27 of 30 populated columns. This is expected when the samples differ. It provides no evidence of an error in the leaderboard.

The GPT-6.2 page also supplied 20 configuration labels but only ten per-game entries in each extracted row. The visible replay titles identify Astra. We could not recover the corresponding Sol scores from this extract. Missing values were never counted as zero.

## What to check next

Use the [reported output](reported-output.txt), sections 1–3, for the input checks and the public-only calculation. Section 4 illustrates the denominator problem. The mixed ratios there do not measure leaderboard attribution. Sections 5–7 explore transfer and the role of correlated models. The same six games need testing on other models without selecting a new set.

Our [earlier audit](../AdapterPairs/README.md) covered score and cost. Here the comparison is descriptive. Model versions, harness settings and evaluation conditions may differ, so the score differences alone cannot identify a causal effect. Each public page digest in the transcript refers to the original HTML snapshot, which may change.

## Verification status

Gemini supplied the [Python verifier](verify.py) and [reported output](reported-output.txt). We checked the input records against the frozen task and the source bytes against the reported digest. The code parses. Independent execution and external scientific review are pending. From this directory, run `python3 verify.py` with Python 3.11 or later. Only the Python standard library is needed. [File checksums](SHA256SUMS) cover this directory.
