# What one Office file byte reveals

<!-- study-navigation -->
[English](README.md) · [简体中文](README.zh-CN.md) · [AI benchmark audits](../../README.md)

**On 1,040 held-out pairs, a one-byte rule identified the published expert file 962 times, missed once and abstained 77 times.**

Repacking erases the signal. The rule detects a packaging convention. It cannot identify an author or establish what any grader saw.

[Data](pairs.csv) · [Offline report](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/Byte07/Byte07.html) · [SHA256SUMS](SHA256SUMS)

[Protocol](protocol.md) · [Robustness](findings.json)

## Check the result

Run from this folder with Python 3.10 or later and assertions enabled.

~~~sh
python3 check.py
python3 second_count.py
python3 replicate/verify_observations.py
~~~

Save the HTML file and open it in a browser. Use the language control to switch to Chinese.


---

# Byte 07 | A blind source test on public GDPval Office files

Open **Byte07.html** locally to try a pair or switch between English and Chinese. All 1,040 validation pairs are embedded. No upload, server or network is needed to read the report. Only source links open external pages.

## What the experiment asks

Given two Office files for the same prompt, one from the published expert collection and one from a third-party submission, can a fixed packaging rule pick the first collection? For ordinary ZIP local headers, the low byte of the general purpose flags sits at offset 6. If exactly one seventh byte is nonzero, pick that file. Otherwise abstain. The rule uses no document text. See [PKWARE APPNOTE §4.3.7 and §4.4.4](https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT).

The rule picked the published expert collection **962 times**, missed **once**, and abstained **77 times**. That makes 92.5% outright wins and 96.2% with half credit for abstention. The 1,040 comparisons represent 120 tasks in 39 occupations, 131 distinct expert files and 22 repositories under 14 account namespaces. Many comparisons reuse tasks, software and files. They cannot be treated as independent human decisions.

Uniformly rewriting the ZIP containers produced 1,040 abstentions. The resulting 50% is a scoring convention. We checked ordered names and decompressed bytes across 32,530 entries in 1,740 valid files including pilot files. Other metadata and other signals may survive. The control does not prove equivalence in every Office application or preserve every container attribute. Use copies of unsigned test documents only.

## How to interpret the evidence

[OpenAI describes a blind comparison](https://openai.com/index/gdpval/) and the [GDPval paper](https://cdn.openai.com/pdf/d5eb7428-c4e9-4a33-bd86-86dd4bcf12ce/GDPval.pdf) discusses masking and stylistic clues. Our inputs are publicly released artifacts. The original evaluation inputs, judge access to raw headers, actual use of cues and effects on published scores are unknown. A grader that receives extracted text would have no access to these ZIP bytes through that text. See the [gbench example](https://github.com/google-deepmind/gbench/blob/main/docs/evals/gdpval.md).

The label is **archive provenance**. Human or machine authorship is unverified. F0087 and F0089 are two official Word files for one task and have different flag classes. A change of writer or packaging process can reverse the apparent cue. No claim about misconduct, ability or a model leaderboard follows.

## Sampling and reproducibility

* The [September 2025](https://huggingface.co/datasets/openai/gdpval/tree/a3848a2a812d5d4d0f08003fac3c8eac40805962) and [February 2026](https://huggingface.co/datasets/openai/gdpval/tree/11e7900cdcac61bc4daf59e65feb238acda98fbf) releases share 220 task IDs and prompt texts. Attachment object multisets changed for 40 tasks. At 62 previously listed paths in 20 tasks the served object changed. This comparison alone cannot show why or whether a difference mattered to solving the task.
* We chose the rule after inspecting the public expert collection and two pilot repositories. The local design record is protocol.md. The historical path challenge/protocol.md in frozen.txt refers to this copy. It records a local timestamp and digests. There was no external preregistration. Gold had already been seen. Validation holds out submission repositories.
* gdps.raw retains only public IDs, revisions and modification times from the first 100 [Hub search results](https://huggingface.co/api/datasets?search=gdpval&limit=100). The search is neither exhaustive nor random. Of 86 candidates after namespace and date exclusions, 22 supplied matches. selection.csv records all dispositions. Snapshot dates refer to repository metadata. An earlier snapshot does not prove what the contributor knew. Count the first listed file per repository, task and extension on each side. Seven of 1,047 validation candidates had an ineligible first header. No replacement was promoted. Nine of 1,375 validation file references lacked an ordinary ZIP local header.
* Of 142 pairs for 18 task IDs absent from matched pilot submissions, 111 were correct and 31 tied (89.1% half credit). The subset with unchanged attachment object multisets scored 96.1% on 835 pairs. Additional splits in findings.json are descriptive. Exact hashes, file order and exclusions are in files.csv, sources.csv, objects.csv and pairs.csv. attachments.csv and versions.csv support the release comparison.

## Reproduce from this directory

Use Python 3.10+ with assertions enabled. The standard library suffices for the offline checks and byte measurement.

```sh
python3 check.py
python3 second_count.py
python3 replicate/verify_observations.py
python3 article.py
python3 check.py
```

The first check verifies the enclosed digests and reconstructs the counts, pair list and controls. The SQLite count parses the seven-byte prefixes separately. The Gemini Carbon replication uses a separate observation table derived from the same measurements. These are separate calculations on shared evidence. An offline recount cannot remeasure the original archives.

Optional network tests use public Hugging Face links subject to repository availability, terms and rate limits. The source documents are excluded from this bundle. The first command checks one pair. The second inspects the two official counterexamples. The third downloads and remeasures the entire manifest, checks the recorded Git blob or LFS identifier and repacks valid containers in memory.

```sh
python3 measure.py
python3 measure.py --ids F0087 F0089
python3 measure.py --all
```

Optional selection rebuild with DuckDB and Requests installed in your own Python environment uses the pinned search snapshot and public repository metadata and train tables. Use an empty cache directory. Later access changes may prevent a full online rerun.

```sh
python3 reselect.py ../gdpval-cache
```

The most useful follow-up is a consented, randomized comparison using the actual grading interface, identical document contents and swapped packaging. A measurable change in preference would be separate evidence.
