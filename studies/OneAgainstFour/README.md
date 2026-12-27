# Can one attempt beat four on long AI tasks?

[English](README.md) · [简体中文](README.zh-CN.md) · [Project index](../../README.md)

**The answer depends on which systems and which weighting rule you use.** Across 73 tasks shared by four systems in [METR Time Horizon 1.1](https://metr.org/blog/2026-01-29-time-horizon-1-1/), the Claude comparison shows a large positive margin. The small GPT lead changes sign when each of the 48 task families receives equal weight.

| One new attempt vs four older attempts | New, one | Older, at least one of four | Gap by task | Gap by family |
| --- | ---: | ---: | ---: | ---: |
| GPT-5.4 vs GPT-5 (Inspect) | 50.91% | 50.39% | +0.52 pp | −0.40 pp |
| Claude Opus 4.6 (Inspect) vs Claude 4 Opus (Inspect) | 59.78% | 41.29% | +18.49 pp | +14.36 pp |

The first two percentages weight tasks equally. The GPT comparison has 14 task wins, 45 ties and 14 losses. The Claude comparison has 26 wins, 40 ties and seven losses. The prespecified mean gap is positive for both pairs. A small positive mean alone gives little support for a general advantage.

## How to read four attempts

For each [public task record](https://metr.org/assets/task_results_1_1.yaml) with at least 60 human minutes and at least four recorded attempts for each system, sample four of the older system’s attempts without replacement. With *c* successes among *n* attempts, the exact chance of at least one success is 1 − C(n − c, 4) / C(n, 4). Compare it with the newer system’s observed success fraction. Family weighting averages within the task ID prefix before taking the mean across prefixes.

The verifier embeds the 73 rows and the source snapshot digest. Four-attempt coverage assumes someone can identify a successful attempt. The exercise does not equalize cost, time or agent scaffolding. It describes these records and cannot establish performance on unseen tasks.

## Verification status

Gemini supplied the [Python verifier](verify.py) and [reported output](reported-output.txt). We checked the input records against the frozen task and the source bytes against the reported digest. The code parses. Independent execution and external scientific review are pending. From this directory, run `python3 verify.py` with Python 3.11 or later. Only the Python standard library is needed. [File checksums](SHA256SUMS) cover this directory.
