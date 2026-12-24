# ForecastBench 上哪些条目超过了超级预测员中位数？

[English](README.md) · [简体中文](README.zh-CN.md) · [Reported output / 报告日志](reported-output.txt) · [Checksums / 校验](SHA256SUMS)

**十二月有五条记录的公布分数高于超级预测员中位数，按完整条目名称匹配，七月榜上都没有它们。** 考虑最不利舍入后还有四条严格领先。换成只认团队，七月已有的一个团队靠另一条记录拿到 67.5 分，比中位数高 0.1 分。

| 十二月二十二日 | 总指数 | 数据行 |
|---|---:|---:|
| 新增最高，NeuroFusion 的 adaptive ensemble 1 | 68.4 | 1 |
| 超级预测员预测中位数 | 67.4 | 8 |
| 续留最高，Cassi-AI 的 Cassi-2026-05-10 | 66.8 | 17 |

## 冻结了什么？

沿用[七月持平讨论](https://forecastingresearch.substack.com/p/ai-models-have-likely-reached-parity)对应的[锦标赛榜](https://forecastbench.org/tournament/)，去除两端空格后按团队、机构、模型三列精确匹配。七月 239 个参赛条目中，156 个续留，83 个缺席。十二月新增 521 个。含匿名、基线及空名次，排除两个人类汇总行。题目和分数均可变化，改名也可能被归为新增。

续留者追平或领先，或新增者无人领先，即推翻主张。每项公布分数均放宽正负 0.05 分，删除前三个新增者仍通过，删去第四个后就无法排除舍入造成的平局。仅保留有名次或非匿名条目时，主判断不变。

另对公布的两类 Brier 分数加权，越低越好。从等权开始，最近的续留者平局点是数据集权重 3/14、市场权重 11/14。这项敏感性分析不能还原官方总指数。

## 核验

[输入](fb01_transcript.txt)和[脚本](fb01_audit.py)的摘要均与 Gemini App 报告一致。日志来自该报告，数值待独立复现。主办方可用稳定提交编号和未舍入分数核实。判断预测能力还需要同题对照及不确定性估计。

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
