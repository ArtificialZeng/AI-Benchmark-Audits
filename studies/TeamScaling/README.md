# Can 100 agents deliver both speed and efficiency on most tasks?

[English](README.md) · [简体中文](README.zh-CN.md) · [Project index](../../README.md)

**The published averages leave room for both 0 of 14 and 14 of 14 tasks to qualify.** Gemini constructed two synthetic examples that match the same 54 plotted points and 14 scaling exponents in [Anthropic's study of agent teams](https://www.anthropic.com/institute/scaling-agents). The actual number of qualifying tasks remains unknown.

The question matters when a team wants to promise a deadline and an output budget for the same job. We chose two targets before constructing the examples. At 95% of the 100-agent team's final score on that job, require at least **8× faster** completion than with ten agents and **at most 25% more output tokens**. This is our test. The original paper describes aggregate progress.

![Two synthetic examples with different outcomes on all 14 tasks](tasks.svg)

| Comparison at the 95% target | Speedup | Output token ratio | Tasks meeting both targets |
| --- | ---: | ---: | ---: |
| Crossing of the published average curves | 10.468× | 1.144× | Unknown |
| Synthetic A, range across tasks | 6.825–7.797× | 1.378–1.608× | 0/14 |
| Synthetic B, range across tasks | 10.408–10.820× | 1.116–1.156× | 14/14 |

## How can the same chart allow both outcomes?

In Figure 11 the mean reaches 95% at 142.47 hours with ten agents and at 13.61 hours with 100. At those crossings the teams have used 73.57% and 84.16% of the reference output budget. At any one time, some tasks can be ahead of the mean and others behind. The identity of each task that crosses 95% early is missing. Figure 10 supplies task-level information for a **different target**, 95% of the ten-agent team's score at hour 18.

The [source report, pp. 13–15 and 21](https://assets.claude.com/0cc541ea7ca88ae952caee54060fba473d45947d.pdf) describes the two targets. Our input uses the plotted values embedded in its web edition. The examples share those points. Curves between points and the individual trajectories can differ.

## What the construction assumes

- For each task and team size, progress starts at zero and is continuous, piecewise linear and nondecreasing. Run lengths are 180, 60 and 18 hours for 10, 30 and 100 agents. Each 100-agent final score is normalized to 100. The other final scores must lie between 95 and 120.
- The arithmetic mean matches the 54 reported points. Within a team size, every task uses one common cumulative output schedule obtained by linear interpolation through the origin and the published time and token coordinates. This is a modeling choice. Tokens measure output volume, only one component of cost.
- Each task hits its Figure 10 target at times proportional to team size raised to the negative reported exponent. Even with the additional restriction that a larger team never trails a smaller one on the same task during shared hours, the two reported extremes remain possible.

## What would resolve it?

Release four numbers per task under the same score normalization. For each of the ten- and 100-agent runs, report the first time the task reaches 95% of the 100-agent final score and its cumulative output at that time. Identify any run that never crosses. That would make the actual count observable.

The two 14-row tables in the [reported output](reported-output.txt) contain the plotted values. Running `python3 verify.py --export-json synthetic.json` in a fresh directory containing the script regenerates both candidate sets of knots. The program constructs them with linear programming and checks them in a separate function. Solver versions may choose different feasible trajectories. Compare constraint residuals and qualifying counts first. The numerical examples have no external replication yet.

## Verification status

Gemini supplied the [Python verifier](verify.py) and [reported output](reported-output.txt). We checked the input records against the frozen task and the source bytes against the reported digest. The code parses. Independent execution and external scientific review are pending. From this directory, run `python3 verify.py` with Python 3.11 or later. Install NumPy and SciPy in that environment first. [File checksums](SHA256SUMS) cover this directory.
