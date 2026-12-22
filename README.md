# AI benchmark audits

[English](README.md) · [简体中文](README.zh-CN.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.md)

## Which files reach a benchmark run?

Follow one task from its pinned table to the downloaded bytes, then compare two separate tests of audio integrity and Office file packaging.

![AI benchmark audits](overview.svg)

## Multiple-choice text

| Study | Finding | Evidence |
| --- | --- | --- |
| [MMMLU choices](studies/ChoiceAudit/README.md) | Across 14 MMMLU language files, the labeled answer text matched another option in **244 of 196,588 rows**. A repeated string alone cannot establish a score change. | [Data](studies/ChoiceAudit/collisions.csv) |

## GDPval files

| Study | Finding | Evidence |
| --- | --- | --- |
| [When a pinned benchmark still changes](studies/MovingInputs/README.md) | Of 220 GDPval tasks, 12 received an attachment set matching neither release when the Inspect Evals converter used the 2025 task list with the February 2026 files. | [Data](studies/MovingInputs/tasks.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/MovingInputs/MovingInputs.html) |
| [Three audio tracks end at exactly 32 MiB](studies/At32MiB/README.md) | Three WAV files in two GDPval tasks end at 33,554,432 bytes, before their declared audio ends. The earlier drum track contains another 20.635 seconds. | [Data](studies/At32MiB/lengths.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/At32MiB/At32MiB.html) |
| [What one Office file byte reveals](studies/Byte07/README.md) | On 1,040 held-out pairs, a one-byte rule identified the published expert file 962 times, missed once and abstained 77 times. | [Data](studies/Byte07/pairs.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/Byte07/Byte07.html) |

## What to keep in mind

* **MovingInputs**　Only five files differed in the selected content checks. The 62 byte changes cannot be translated into a score change.
* **At32MiB**　Other files exceed 32 MiB. All five requested edit points precede the cut. This cannot establish a repository limit or a scoring effect.
* **Byte07**　Repacking erases the signal. The rule detects a packaging convention. It cannot identify an author or establish what any grader saw.

## Reproduce offline

Download the [complete repository](https://github.com/ArtificialZeng/AI-Benchmark-Audits/archive/refs/heads/main.zip) and open the HTML files locally. The following commands run from the repository root with Python 3.10 or later. Each study lists its source versions, optional retrieval steps and checksums.

~~~sh
(cd studies/MovingInputs && python3 verify.py)
(cd studies/At32MiB && python3 check.py)
(cd studies/Byte07 && python3 check.py && python3 second_count.py && python3 replicate/verify_observations.py)
~~~

Independent analysis of public data, collected by 21 December 2026 UTC. Source credits and data terms appear in the individual studies. The original providers have not endorsed these interpretations.
