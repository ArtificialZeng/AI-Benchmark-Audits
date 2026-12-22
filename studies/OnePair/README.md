# Two systems or four tries with one?

[English](README.md) · [简体中文](README.zh-CN.md) · [All studies in this field](../../README.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.md)

With four tries per task, splitting attempts between systems changed expected coverage by **−2.47 or +0.62 tasks** on the same 228 tasks. The difference was which tasks informed selection.

The historical replay holds 13 systems fixed and excludes the entire task family being scored from selection. Selecting on 165 tasks with human successes favors retries. Selecting from the wider pool favors splitting. The selected pair can change between families.

**Limits**　This is a replay with one success required. The pairings and the supplementary difficulty rankings describe this archive. Deployment costs and live performance may differ.

## Data and methods

[crossselect_summary.csv](evidence/OnePair/crossselect_summary.csv) · [one_pair.csv](evidence/OnePair/one_pair.csv) · [comparisons.csv](evidence/OnePair/comparisons.csv)

[Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/OnePair/evidence/OnePair/OnePair.html) · [Evidence ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/OnePair/OnePair-evidence.zip) · [Browse files](evidence/OnePair/)

[Full research notes and sources](evidence/OnePair/README.md) · Save the HTML file and open it locally.

The third table compares two ways to rank difficulty on 73 tasks with human reference times of at least an hour. Prior system scores gave 85.06% pairwise accuracy versus 63.50% for duration, averaging five later systems equally and excluding ties. The advantage shrinks on the smaller measured-time subset.
