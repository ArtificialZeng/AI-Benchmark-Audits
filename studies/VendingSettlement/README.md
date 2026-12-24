# A stable mean lead can coexist with a 50% paired win rate

[English](README.md) · [简体中文](README.zh-CN.md) · [Index / 索引](../../README.md) · [Python](verify.py) · [Reported output / 日志](reported-output.txt) · [SHA-256](SHA256SUMS)

**The reported mean valuation of GPT-6.3 Astra stayed above Claude Opus 5.6 in all 4,410 comparisons.** The closest gap was 611.78 simulated dollars at index 345, after dropping Astra run 1 and Opus run 2. At the final observation the smallest gap was 4,100.60.

The result answers a different question from how often one run beats another. Across all 720 fixed one-to-one pairings of six runs per model, the fraction of strictly higher Astra valuations over the final 90 days ranged from **50.0% to 83.3%**. Pairing equal run indices gave 66.7%. Those percentages describe these trajectories only.

## What was held fixed?

[Andon Labs](https://andonlabs.com/evals/vending-bench-3) scores a year of simulated business operations. We compared the two leading configurations at max effort. For each of the last 90 observations, indices 276 to 365, keep all six runs or omit one whole run independently on each side. Each date has 49 comparisons. One tie or reversal would defeat the mean-lead hypothesis.

A second test keeps all runs and holds each pairing fixed across dates. These are repeated observations from the same runs. They give no independent sample of 4,410 businesses. The benchmark uses estimated business value, which includes future operations. No real-world profit or universal model advantage follows.

## Data and replication

The [transcript](transcript.txt) contains endpoint values and costs for 20 configurations with six runs each. The two focal models include 90 daily values. The [source bundle](https://andonlabs.com/_app/immutable/nodes/28.rdLJuRPF.js) was read as data. Its digest is recorded in the [program](verify.py). Use `python3 verify.py --transcript transcript.txt`. The [reported log](reported-output.txt) contains the ranking, daily worst cases and pairing counts. A fresh independent seed batch under the same benchmark rules would test generalization.

The report export repeated the program twice. The decoded copies were identical and one copy is included.

**Source digest mismatch.** The report lists SHA-256 `e7d419f15b99536741e26b1eaddf115121ebd01a0705835269858a0ac9088444`. The exported file gives `4c8a29552c6ba03cf111ab2158a4e67b9f53645139b77521c43986c82992b876`. The input digest matches and the exported script parses. The output is excerpted from Gemini’s report. Independent numerical replication is pending.
