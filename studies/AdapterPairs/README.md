# When did the provider adapter score higher and cost less on ARC-AGI-3?

[English](README.md) · [简体中文](README.zh-CN.md) · [Index / 索引](../../README.md) · [Python](verify.py) · [Reported output / 日志](reported-output.txt) · [SHA-256](SHA256SUMS)

**26 of 27** matched configurations with a Standard score of at least 0.50 improved on both measures. Across **all 78** matched configurations, the count fell to **55**. The second group falls below our three-quarter threshold. The difference matters when choosing which benchmark runs to compare.

| Qualifying comparisons | Higher score and lower total cost |
|---|---:|
| All three providers | 26 / 27 |
| Exclude Anthropic | 14 / 14 |
| Exclude Google | 24 / 25 |
| Exclude OpenAI | 14 / 15 |

The exception was Claude Fable 5.2 Max. Its score rose from 0.657 to 0.949 while its reported total cost rose by about USD 735. By contrast, Gemini 4 Carbon Medium rose from 0.639 to 0.991 while cost fell by about USD 2,620. Carbon High had no matching Standard entry in this snapshot.

## How to read the comparison

The [December 24, 2026 leaderboard](https://arcprize.org/leaderboard) reports different harnesses. The [organizers’ Astra analysis](https://arcprize.org/blog/astra) gives one example of a model improving across tiers. We checked the cross-provider pattern in the ARC-AGI-3 semi-private results. Match by **exact model ID and effort**, removing only the suffix `-provider-adapter`. Require a strictly higher score and strictly lower reported total dollar cost. Either tie fails. At least three providers must qualify, and at least 75% of pairs must pass both overall and after removing any single provider.

The 189 displayed rows include 27 unpaired Standard runs, all below the cutoff, and six adapter-only runs with unknown Standard eligibility. The 27 qualifying pairs cover nine models. Effort tiers for the same model are related. Changing the harness can change retained context, actions, token use and accounting. These observations cannot isolate a single mechanism, establish a causal effect, or predict an individual customer's bill.

**What would change the verdict?** Holding scores and Standard costs fixed, multiplying all adapter costs by about 1.203 first breaks the test in the subset that excludes OpenAI. Counting all six adapter-only rows as eligible failures would also break the test. The organizer could compare billing records and rerun the same configurations.

## Evidence

Gemini App supplied the [reported comparisons](reported-output.txt) and [program](verify.py). The source digest matches the report, and the embedded data match the [189-row projection](input.txt) byte for byte. Independent numerical replication is pending. Run `python3 verify.py` with Python 3.10 or later. No additional libraries are needed.

[extract.py](extract.py) reads a separately saved leaderboard HTML file called `lb` and writes `input.txt` beside it. Run the extractor in a separate directory to preserve the frozen input. It selects the model identifier, unrounded score, total cost and display flag for the v3 semi-private evaluation. The live page can change. SHA-256 of the source HTML was `296a377fcc5e89364bb712b66254221ae3fb573f5872c6dcabd377a0a53dbcae`.
