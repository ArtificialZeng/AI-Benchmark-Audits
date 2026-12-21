# Three audio tracks end at exactly 32 MiB

<!-- study-navigation -->
[English](README.md) · [简体中文](README.zh-CN.md) · [AI benchmark audits](../../README.md)

**Three WAV files in two GDPval tasks end at 33,554,432 bytes, before their declared audio ends. The earlier drum track contains another 20.635 seconds.**

Other files exceed 32 MiB. All five requested edit points precede the cut. This cannot establish a repository limit or a scoring effect.

[Data](lengths.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/At32MiB/At32MiB.html) · [SHA256SUMS](SHA256SUMS)

[File manifest](manifest.json) · [Audio statistics](stats.json)

## Check the result

Run from this folder with Python 3.10 or later and assertions enabled.

~~~sh
python3 check.py
~~~

Save the HTML file and open it in a browser. Use the language control to switch to Chinese.


---

# The missing ending in two GDPval audio tasks

The [OpenAI GDPval public dataset](https://huggingface.co/datasets/openai/gdpval) has two releases relevant here. We compared the [September 2025 revision](https://huggingface.co/datasets/openai/gdpval/tree/a3848a2a812d5d4d0f08003fac3c8eac40805962) with the [February 2026 revision](https://huggingface.co/datasets/openai/gdpval/tree/11e7900cdcac61bc4daf59e65feb238acda98fbf), which was still the public head observed December 21, 2026 UTC. The [benchmark overview](https://openai.com/index/gdpval/) describes the larger evaluation. Our checks concern only files in those public versions. They do not identify which files an evaluation actually used or measure an effect on scores.

## Verify

Unpack the ZIP, then run these in the extracted folder with Python 3.10 or later, without -O.

```sh
shasum -a 256 -c SHA256SUMS
python3 check.py
```

The default command checks arithmetic and internal consistency only. For a full byte comparison, run python3 check.py --fetch. This downloads roughly 520 MB of public files directly from pinned Hugging Face URLs. The optional python3 check.py --fetch --prompts also needs DuckDB to compare the two Parquet files. It verifies task IDs, unchanged prompts, the relevant reference paths and rubric checks. The downloaded files stay in public/. The script only parses WAV structures, one DOCX timestamp list, selected public dataset fields and the MASTER.wav member of one verified ZIP. No media, document text or model answers are distributed in this package.

The script validates SHA-256 and byte length against manifest.json. Each duration uses complete sample frames from the declared data chunk at 48,000 frames per second. All six focal WAVs are stereo 24-bit PCM at six bytes per frame. The three 2026 files of interest are each 33,554,432 bytes. Their own data chunks are short. Rounding at the frame boundary explains small differences from tools such as ffprobe. The advertised length of the whole RIFF container also includes non-audio material. Simply subtracting file sizes would overstate the missing sound.

## What the files establish

* Task 38889c3b-e3d4-49c8-816a-3cc8e5313aba. The 2026 drum reference contains the first 33,554,352 PCM bytes of the older one, with exact byte agreement. The older file contains another 990,466 stereo frames, or 20.634708 seconds. The omitted tail has 1,980,923 nonzero channel samples out of 1,980,932. The supplied 2026 master has precisely the frame count of the older drum reference. The task calls for a roughly 2 minute 17 second production and a rubric item measures drift against the drum reference over its full duration. The shorter reference cannot directly check the missing ending. This does not establish that any model was penalized.
* Task 4b894ae3-1f23-4560-b13d-07ed1132074e. Both the bass and acoustic guitar headers declare 204 seconds. Each file supplies 116.504875 seconds of complete frames and four bytes of another frame. The remaining span represents 87.495125 seconds per track, including the incomplete frame. These are simultaneous channels of the same song. Adding them would exaggerate elapsed time. Three other tracks in the same task reach 204 seconds. All five bass edit locations fall before the cutoff. The older bass and guitar files are themselves shorter and cannot stand in for complete stems. The older bass also ends mid-frame.
* For reproducible evaluation, pin every input by digest, check declared data against available bytes, verify timing across stems and disclose the exact bundle used. A practical fix for the drum task is to restore the verified full-length source after confirming the intended edition. For the other two files recover the original export from the source project. Padding with silence does not recover the missing signal. The common byte boundary alone cannot identify the underlying cause.

lengths.csv reports the three short references, their prior equivalents, the other three WAVs in the mix task and the 2026 master. stats.json records the edit offsets, prefix hash, suffix hash and sample counts. A separate ffprobe read agreed with the complete-frame durations to one sample frame. The timing figure in the HTML is a schematic of the available and declared spans. It contains no audio.
