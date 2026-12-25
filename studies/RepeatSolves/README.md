# Where could DeepSeek repeatedly solve problems the leader missed three times?

[English](README.md) · [简体中文](README.zh-CN.md) · [Index / 索引](../../README.md)

**Gemini 4 Neon led the final [SWE-rebench leaderboard](https://swe-rebench.com/) with 82.7% resolved. DeepSeek-V4.1 Flash scored 55.0%. Yet the published breakdown implies that DeepSeek solved at least three tasks twice or more where Gemini failed all three attempts.** This inference requires the models to have faced the same tasks in all three runs.

## Where the lower bound comes from

The December 15 release covers 100 tasks dated July through October 2026. Gemini solved at least once on 87 of the 100. Could all of DeepSeek’s repeat successes have been among those 87? Global totals allow that possibility. Two small groups of tasks rule it out under the stated assumptions.

| Group in the frozen data | Tasks | Gemini solved at least once | DeepSeek successes across all attempts | Minimum repeat solves on Gemini misses |
|---|---:|---:|---:|---:|
| Java, Aug 15–31 | 3 | 1 | 8 of 9 | 2 |
| TypeScript, Sep 1–14 | 1 | 0 | 3 of 3 | 1 |

Eight successes across three Java tasks leave only one unsuccessful attempt. Each task therefore had at least two successes. Gemini missed two of those tasks every time. The TypeScript group contributes the third. We publish no task identities.

## Which counts are compatible with the summaries?

The question was fixed before fitting. How many different tasks saw three Gemini failures and at least two successes by **one** of four open-weight models? Two models each solving a task once do not qualify. Gemini’s research report gives these bounds over every assignment consistent with the retained counts.

| Retained grouping | Fewest eligible tasks | Most eligible tasks |
|---|---:|---:|
| Overall totals or language alone | 0 | 13 |
| Half-month alone | 1 | 13 |
| Language and half-month | 3 | 12 |
| Same breakdown, DeepSeek alone | 3 | 11 |
| Same breakdown, excluding Kimi | 3 | 11 |

The four-model group includes DeepSeek-V4.1 Flash, GLM-5.4, Kimi K3.1 Pro and Qwen4-35B-A3B. The result depends on small groups. When groups of fewer than four tasks are removed, the lower bound drops to zero. The [anonymous examples](reported-output.txt) are constructed tables that attain the bounds. They are hypothetical arrangements of successful attempts.

## A discrepancy worth checking

Kimi’s grouped counts imply 43.7% at the displayed precision. The board shows 43.8%. The log gives one possible explanation involving unequal denominators. The program supplies those denominators as an example. The cause remains unverified. We therefore also show the result without Kimi. The December release notes specify a one-million-token context window. We dropped a conflicting 128K description in the delivered report.

Only the maintainers’ per-task outcomes and denominators can settle the actual overlap. If the attempts used different task sets, the common-task inference may fail. Nothing here predicts routing gains, reverses the overall ranking or measures performance on future tasks.

## Source and reproduction

The [frozen counts](SW01.txt) come from the public leaderboard’s December 2026 release under the tools setting. Each of 33 nonempty groups retains a task count and two integers per model. The first is the total number of successful attempts. The second counts tasks with at least one success. The calculation uses neither model independence nor pairing across runs. See the [benchmark methodology](https://swe-rebench.com/about).

Use Python 3.11 with NumPy and SciPy for the integer-programming checks. To inspect the extraction separately, save the [leaderboard page source](https://swe-rebench.com/) as swe.html in an empty directory and run [board_input.py](board_input.py) there. It reads the public rangeStats entries and task dates and languages. The release page can change. Compare the resulting SW01.txt against the frozen input before using it.

## Verification status

The [script](verify.py) matches the byte count and SHA-256 in the delivery. The [output](reported-output.txt) is an extract from Gemini’s report. Independent numerical replication is pending.

```sh
shasum -a 256 -c SHA256SUMS
python3 verify.py
```
