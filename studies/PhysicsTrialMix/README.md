# Should you split three physics attempts between two AI systems?

[English](README.md) · [简体中文](README.zh-CN.md) · [Project index](../../README.md)

On 56 FrontierPhysics problems, **the published totals leave room for both a gain and a loss on the same two measures**. A user deciding how to spend three attempts needs to know whether the systems solve the same problems.

## What the totals leave out

[Table 8 of FrontierPhysics](https://arxiv.org/abs/2611.06910) gives three trials per problem for Claude Opus 5.5 in Claude Code and GPT-6 Astra (max) in Codex. The inferred numbers of problems with zero, one, two or three successes are (31, 12, 5, 8) and (39, 4, 4, 9). The better single system covers 25 of 56 problems at least once and 13 of 56 at least twice.

For a fixed split on every problem, draw trials without replacement from each system's three recorded attempts. Measure expected coverage at each threshold relative to the better single system. The table shows the **smaller** of these two gains, in percentage points, across feasible ways to pair the problem outcomes.

| Claude + GPT attempts | Worst pairing | Best pairing |
|---|---:|---:|
| 2 + 1 | −6.35 | +4.96 |
| 1 + 2 | −11.11 | +2.38 |

Gemini reports 172,016 possible pairing tables. An exact sign-flip screen at 0.05 excludes one. The extremes survive. The last counterexample in the output shows a single pairing where **both splits lose on both measures**. Counts of compatible tables do not give odds for the actual benchmark.

## What would settle it

Match the two systems' outcomes by problem and evaluate each fixed split on that pairing. Testing future trials would also require fresh problems and a policy fixed in advance. The export retained the numerical examples but omitted the rendered charts.

## Verification status

Gemini supplied the [Python verifier](verify.py) and [reported output](reported-output.txt). We checked the input records against the frozen task and the source bytes against the reported digest. The code parses. Independent execution and external scientific review are pending. From this directory, run `python3 verify.py` with Python 3.11 or later. Only the Python standard library is needed. [File checksums](SHA256SUMS) cover this directory.
