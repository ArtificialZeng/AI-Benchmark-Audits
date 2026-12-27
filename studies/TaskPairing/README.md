# Why fourteen complete histories can still leave thirteen tasks in doubt

[English](README.md) · [简体中文](README.zh-CN.md) · [Project index](../../README.md)

**All 14 tasks can meet the target in one pairing and only 1 in another.** Both synthetic examples give the reader the same fourteen complete score histories for 100 agents and the same labeled histories for ten and thirty agents. The missing information is which 100-agent run belongs to which task. The actual count in [Anthropic's study](https://www.anthropic.com/institute/scaling-agents) is unknown.

## What counts as a pass?

We ask whether 100 agents reach 95% of their own final score at least eight times as fast as ten agents reach that same score, while using at most 1.25 times as many output tokens. We chose the thresholds. Output tokens alone do not measure total cost.

[The previous example](../TeamScalingCounts/README.md) held the average fixed continuously and allowed a gap of 14. Here the third pair of examples in the [reported output](reported-output.txt) also preserves the entire collection of 100-agent curves. A different pairing is enough to change the decision on thirteen tasks.

| Information shared within each pair | Pass counts |
| --- | ---: |
| Score distribution at every instant, first construction | 14 and 1 |
| Score distribution at every instant, second construction | 13 and 0 |
| Even the full anonymous histories, third construction | 14 and 1 |

In the first construction, task 1 allows 11.4542 hours. One pairing reaches the target at 11.3074 hours using 1.2374 times the output. The other reaches it at 11.6015 hours using 1.2625 times the output. Both clear the speed target. Only the former clears the output limit.

## Why the gap stops at thirteen

Each ten-agent crossing time fixes a deadline for the corresponding 100-agent run. Take the earliest of one eighth of that time, the last time the output budget permits, and the 18-hour horizon. A run passes exactly when it reaches the target by that deadline.

If all tasks pass, the fastest 100-agent crossing occurs by the earliest deadline. If none pass, even the fastest crossing comes after the earliest deadline. Both quantities stay fixed under reassignment. Even continuous anonymous score distributions preserve the fastest crossing because scores never decrease. Thus 14 versus 0 is impossible. The third construction attains the remaining limit.

## What a benchmark could publish

Use one stable pseudonymous task ID across team sizes. Paired first crossing times and token counts, including explicit failures to cross, would settle this question without disclosing task contents.

The examples match 54 published coordinates and 14 early exponents. The [original Figure 10](https://assets.claude.com/0cc541ea7ca88ae952caee54060fba473d45947d.pdf) concerns an earlier target. Team means and output schedules interpolate linearly from zero through the table. Output schedules are common within a team size. Task scores start at zero and are continuous, nondecreasing and piecewise linear. The 10-, 30- and 100-agent runs last 180, 60 and 18 hours. Their final scores are in [95,120], [95,120] and exactly 100 respectively. Larger teams never trail smaller ones during shared hours.

To save the examples, run `python3 verify.py --dump-json witnesses.json` with an unused output path. We restored spaces in a printed table heading on line 509 of the export. The 38,841 source bytes match the original reported digest.

## Verification status

Gemini supplied the [Python verifier](verify.py) and [reported output](reported-output.txt). We checked the input records against the frozen task and the source bytes against the reported digest. The code parses. Independent execution and external scientific review are pending. From this directory, run `python3 verify.py` with Python 3.11 or later. Only the Python standard library is needed. [File checksums](SHA256SUMS) cover this directory.
