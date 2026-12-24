# Two papers account for nearly all the gain from selecting by rigor

[English](README.md) · [简体中文](README.zh-CN.md) · [Index / 索引](../../README.md)

**Gemini reports a gain of 0.97 percentage points on a stricter score when a selector picks the highest rigor score for each paper.** Two of the 30 papers account for 96.9% of the net gain. The exported script has a checksum discrepancy, so these results remain provisional.

## The comparison

Use the eight systems in [FrontierEcon v1, Table 4](https://arxiv.org/html/2612.12909v1). Choose the highest Substantive Rigor score on each paper, breaking any tie against the selector by taking the lowest Top-5 Mastery score. Compare that strict score with always picking Astra. Weight each paper equally. The test required a positive mean difference on the full sample and after **every** single-paper deletion.

| Reported result | Strict score or change |
|---|---:|
| Always pick Astra | 18.6967% |
| Pick by rigor | 19.6633% |
| Mean difference | +0.9667 percentage points |
| Smallest difference after deleting one paper | +0.4724 points |
| Remove papers 010 and 017 together | +0.0321 points |
| Remove the three largest gains | −0.1148 points |

The rule kept Astra 25 times and switched to Sol five times. Four switches helped. On paper 025 the switch cost 5.6 points. No highest rigor scores tied. The reported minimum after one deletion stayed positive when allowing 0.05 points of rounding in either direction. Only six papers had all eight results finalized. Within those six, removing paper 023 erased the gain.

## Interpretation and inputs

Both scores come from the same evaluation. Selecting with completed scores is a retrospective exercise. A stronger test would freeze the rule on new papers before revealing strict scores, then ask independent economists to grade the disputed cases blind. The benchmark gives no estimate of journal acceptance rates.

The [project](https://frontierecon.github.io/) supplies the context. Each input row lists the paper ID, journal, checkpoint count and paired rigor and mastery percentages for Astra, Sol, Opus, Neon, MMax, Kimi, GLM and DS. X excludes a missing report. GLM’s provisional rigor interval on paper 024 cannot win the selection.

## Check the result

The [input](data.txt) matches the bytes embedded in the [script](verify.py). **The code digest differs.** The delivered report specifies 22,743 bytes with SHA-256 `9fe28361e4c7843cbc782c614721b438294ff3e09d4f918122a9fed338bf5aa9`. The exported source parses but contains 22,738 bytes with SHA-256 `452602fa9956cfbd52b1550fa3da54433988dfc071a4976b5fd3b8b150b33612`. The 2,258-byte input matches the original frozen extract. Treat the results as provisional. The [reported output](reported-output.txt) comes from Gemini’s report. Independent numerical replication is pending. Run from this directory with Python 3.11 or later using the standard library.

```sh
shasum -a 256 -c SHA256SUMS
python3 verify.py
```
