# When a pinned benchmark still changes

<!-- study-navigation -->
[English](README.md) · [简体中文](README.zh-CN.md) · [AI benchmark audits](../../README.md)

**Of 220 GDPval tasks, 12 received an attachment set matching neither release when the Inspect Evals converter used the 2025 task list with the February 2026 files.**

Only five files differed in the selected content checks. The 62 byte changes cannot be translated into a score change.

[Data](tasks.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/MovingInputs/MovingInputs.html) · [SHA256SUMS](SHA256SUMS)

[Patch](PinGDPval.patch) · [Reader replay](replay.py) · [Content tests](content.csv)

## Check the result

Run from this folder with Python 3.10 or later and assertions enabled.

~~~sh
python3 verify.py
~~~

Save the HTML file and open it in a browser. Use the language control to switch to Chinese.


---

# Moving Inputs

[中文](README.zh-CN.md) · [All 220 tasks](tasks.csv) · [The proposed patch](PinGDPval.patch) · [File checks](files.csv)

A reproducibility check for [Inspect Evals](https://github.com/UKGovernmentBEIS/inspect_evals/blob/4a585c76ec67397e99b6331ef4aad1dd2060bb74/src/inspect_evals/gdpval/util.py#L153-L174) 0.30.0 with Inspect AI 0.3.298. On 21 December 2026 UTC, its public GDPval converter used **262 mutable URLs** with the pinned [September 2025 task table](https://huggingface.co/datasets/openai/gdpval/tree/a3848a2a812d5d4d0f08003fac3c8eac40805962). All paths still existed on the [February 2026 revision](https://huggingface.co/datasets/openai/gdpval/tree/11e7900cdcac61bc4daf59e65feb238acda98fbf). All 220 prompt strings matched across snapshots.

## What arrived at the old paths?

| Compared by file content IDs and lengths | Tasks |
| --- | ---: |
| Matches both snapshots, including tasks without files | 180 |
| Matches only September 2025 | 20 |
| Matches only February 2026 | 8 |
| Matches neither snapshot | **12** |

The 12 are a subset of the 20 tasks that differed from the pinned release (20/122 with original attachments, 20/220 overall). A separate comparison of the two complete releases finds 40 different input sets. Comparisons sort object IDs and sizes within each task, retain multiplicity, and ignore file order and names. Sorting just byte lengths gives exactly the same assignment. Git blob IDs and LFS SHA-256 digests can differ in format. Every claimed same-path change also differed in length and independently downloaded SHA-256.

[Example 57b2cdf2](tasks.csv) has two files in each release. One old path returned a ZIP whose decompressed member contents changed. Together the two old paths give a pair that occurs in neither release. Search for the ID prefix in the [input catalog](inputs.csv). Paths are SHA-256 hashes of their original UTF-8 strings, with zero-based positions. No document bodies are included.

## What changed inside the files?

[Targeted comparisons](content.csv) found differences in **5 of 62 files**, across **4 of 20 tasks**. Decoded floating-point audio changed in three WAVs and one MP3. One ZIP differed by the multiset of decompressed member hashes. The three WAVs are examined separately in [At32MiB](../At32MiB/README.md). Across the other files the targeted tests agreed, including one WAV, 25 PDFs (whitespace-normalized text and 480-pixel grayscale renders), 23 spreadsheets (nonempty cells, coordinates, formulas and cached values) and 8 Word files (normalized body paragraph text). These checks can miss styles, metadata, embedded objects, and other differences. The PDF and spreadsheet checks do not establish semantic equivalence.

## Reproduce

Open MovingInputs.html offline. Run **python3 verify.py** to recount using the bundled tables with standard Python and assertions enabled. It checks the HTTP observations and [Inspect replay](replay-live.csv) against one another. The 200 unchanged paths were checked by HTTP headers and repository object IDs. We downloaded both bodies for the 62 changed paths and then fetched those 124 bodies again using the released Inspect sandbox file reader, for 249,817,775 bytes per pass. Every body matched the expected repository object. The first pass recorded the upstream repository commit for each path.

For an independent retrieval, use a clean Python 3.13 environment with Git and the listed packages. Run the following from this directory.

~~~sh
python3 -m pip install -r requirements.txt
python3 sources.py
python3 replay.py cache/v0.parquet
python3 replay.py cache/v0.parquet --frozen
~~~

The first script verifies source tables and trees against inputs.csv. The second applies the patch to a temporary copy of the pinned module and tests the actual sample converter and path resolver, with and without the patch, on all 220 records. The last command reads the 124 bodies using the two immutable revisions. Use --live instead of --frozen only to probe the current main branch, which may have moved. The live run writes replay-live.csv. Use a scratch copy to preserve the original. To rerun the content comparisons, run **python3 sources.py --bodies** and **python3 derive.py** with Poppler and FFmpeg on PATH in a disposable environment. Rendering digests may depend on installed fonts and tool versions.

The local patch binds the URL and metadata to the dataset revision. It preserves the task prompts, IDs and file names and leaves no mutable download URL in this snapshot. We tested the converter and the download stage, without running models, a sandbox workload or a grader. This does not establish any effect on scores, any earlier evaluation, or the implementation used by OpenAI. No upstream adoption is implied.

## Sources

[Dataset and terms](https://huggingface.co/datasets/openai/gdpval) · [Inspect Evals 0.30.0](https://pypi.org/project/inspect-evals/0.30.0/) · [Inspect AI 0.3.298](https://pypi.org/project/inspect-ai/0.3.298/) · [UKGovernmentBEIS/inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals/tree/4a585c76ec67397e99b6331ef4aad1dd2060bb74)

The patch contains context from the cited project. Original source terms apply. Only task IDs, occupation names, derived comparisons and verification code are provided here.
