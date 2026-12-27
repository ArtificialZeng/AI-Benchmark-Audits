# The same average at every instant can hide all 15 task counts

[English](README.md) · [简体中文](README.zh-CN.md) · [Project index](../../README.md)

**Between zero and all fourteen tasks can meet our joint test, even when the average curve is fixed continuously.** Gemini supplied 15 synthetic examples. Each example uses the same individual histories for the ten- and thirty-agent teams. Only the allocation of progress across the 100-agent team's tasks changes. The actual count in [Anthropic's experiment](https://www.anthropic.com/institute/scaling-agents) remains unknown.

## What changes for a project manager?

Suppose a job must reach 95% of its 100-agent final score at least eight times as fast as with ten agents, with at most 25% more output tokens. These thresholds are ours. A schedule for an average score does not tell a manager how many jobs meet both targets.

The [earlier construction](../TeamScaling/README.md) matched the published points in two examples. Here even a release of **all smaller-team histories and an arbitrarily fine average time series** would leave the count unresolved under the model.

| Fixed across all examples | Information still missing |
| --- | --- |
| All 54 time, output and score coordinates and 14 early exponents | Which tasks cross the later target first with 100 agents |
| Every ten- and thirty-agent trajectory | The corresponding 100-agent trajectory for each task |
| Every team mean at every instant, linear between published points | Individual scores behind each mean |

## How to read the construction

The verifier groups fourteen tasks into seven pairs. Reallocating progress within a pair leaves its sum unchanged. Each pair can supply zero, one or two passes. The [reported table](reported-output.txt) shows both extremes for every task and records each attainable total from 0 to 14. For example, on task 1 the synthetic speedup and output ratio change from **7.62× and 1.4951** to **10.70× and 1.1296**. Both scenarios use the same ten-agent crossing time of 70.76 hours.

All scores are continuous, nondecreasing and piecewise linear from zero. The 10, 30 and 100 agents run for 180, 60 and 18 hours. Their final scores are respectively in [95,120], in [95,120] and exactly 100 on each task. A larger team never trails a smaller one during shared hours. Each team size uses a common output schedule interpolated through the origin and the public time and token coordinates. Figure 10 in the [original report](https://assets.claude.com/0cc541ea7ca88ae952caee54060fba473d45947d.pdf) refers to a different, earlier score target. The construction also preserves those first crossing times.

## What to release

A matched table of first crossing times and output tokens for ten and 100 agents would settle the count. Mark any job that never crosses. If small-team histories and the shared output schedule are known, one 100-agent crossing time per task suffices. Actual token use can vary by task. Neither the synthetic examples nor output tokens alone establish actual cost.

The verifier embeds 56 lines of numeric data in a compressed block. Use `python3 verify.py --dump-csv` to print the sparse knots. No optimizer or network access is required.

## Verification status

Gemini supplied the [Python verifier](verify.py) and [reported output](reported-output.txt). We checked the input records against the frozen task and the source bytes against the reported digest. The code parses. Independent execution and external scientific review are pending. From this directory, run `python3 verify.py` with Python 3.11 or later. Only the Python standard library is needed. [File checksums](SHA256SUMS) cover this directory.
