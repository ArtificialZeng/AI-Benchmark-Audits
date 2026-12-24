# Who passed the superforecaster median on ForecastBench?

[English](README.md) · [简体中文](README.zh-CN.md) · [Reported output / 报告日志](reported-output.txt) · [Checksums / 校验](SHA256SUMS)

**All five December entries above the published median were absent from the July table under their exact entry names.** Four leads survive worst-case rounding. The boundary changes if we follow teams. One team already on the July table had a different December entry scoring 67.5, just 0.1 above the median.

| December 22 comparison | Overall index | CSV data row |
|---|---:|---:|
| Highest new entry, NeuroFusion, adaptive ensemble 1 | 68.4 | 1 |
| Superforecaster median forecast | 67.4 | 8 |
| Highest returning entry, Cassi-AI, Cassi-2026-05-10 | 66.8 | 17 |

## What stayed fixed?

The [July parity discussion](https://forecastingresearch.substack.com/p/ai-models-have-likely-reached-parity) concerned a particular leaderboard. To follow its entrants we match trimmed team, organization and model strings in the [tournament](https://forecastbench.org/tournament/). The July table has 239 competitors. Of these, 156 return and 83 are absent. December adds 521. The comparison retains anonymous entries, baselines and empty ranks, and removes both human aggregates from the competitor pool. Scores and question sets can change. A name change alone can yield a new entry.

The test fails if a returning entry ties or beats the median or if no new one beats it. Allow ±0.05 around each printed index. The best scores stay on opposite sides even if the three highest new entries are removed. Remove four and the next lead can vanish into a rounding tie. Rank-only and named-only comparisons agree on the main result.

A separate calculation reweights *printed Brier scores*, where smaller is better. The closest tie for a returning entry starting from equal weights occurs at a dataset weight of 3/14 and market weight of 11/14. This exercise does not reconstruct the official index.

## Audit files

[Input](fb01_transcript.txt) and [Python program](fb01_audit.py) match both reported digests. The log is from Gemini App. No independent numerical replication. ForecastBench can verify identities with stable submission IDs and full-precision scores. Matched questions and uncertainty estimates would be needed to claim a capability advantage.

| CSV | SHA-256 |
|---|---|
| [14 July 2026](https://raw.githubusercontent.com/forecastingresearch/forecastbench-datasets/0da9fc0523629692b4efcddb5d14a7152223b393/leaderboards/csv/leaderboard_tournament.csv) | `9996632a8261e920e5a11d8aebd443833007af5ccf3fd3fd6a8f23388bedb744` |
| [22 December 2026](https://raw.githubusercontent.com/forecastingresearch/forecastbench-datasets/9d537a5f9de92ab00241423c33106a5623633de2/leaderboards/csv/leaderboard_tournament.csv) | `42c27d8bdc33112eb64fbe9519a02588d2fbabffbfcd4a38bade522a59831f10` |

Karger et al., [ForecastBench datasets](https://github.com/forecastingresearch/forecastbench-datasets). Numeric projection and adapted outputs under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Names converted to IDs, selected columns rescaled. 选列、编号并按比例转为整数，衍生数据沿用原许可。

```sh
python3 fb01_audit.py --manifest
# Optional, after saving both linked CSVs
python3 fb01_audit.py --rebuild july.csv december.csv rebuilt.txt
cmp rebuilt.txt fb01_transcript.txt
```


| fb01_audit.py | SHA-256 |
|---|---|
| Reported / 报告 | `0e09caccedebb9e814a128647ee7c5017804c2549c2b5ad8775f9e5d62afc399` |
| Export / 导出 | `0e09caccedebb9e814a128647ee7c5017804c2549c2b5ad8775f9e5d62afc399` |
