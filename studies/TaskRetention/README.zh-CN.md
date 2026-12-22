# 上一批系统做过的题，下一批都能做吗？

[English](README.md) · [简体中文](README.zh-CN.md) · [本科目全部研究](../../README.zh-CN.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.zh-CN.md)

至少成功一次的任务从 2025 年的 206 道增加到 2026 年的 **214 道**，共 228 道。其中有 1 道题在 2025 年有通过记录，2026 年这一批却无人通过。

按至少一次成功的标准查看第 71 题。2025 年有一个系统在 6 次尝试中通过 3 次，2026 年的 5 个系统各试 6 次，均未通过。汇总表区分了当批覆盖与历年累计覆盖。

**结论边界**　这是探索性比较。两批系统不同，不能据此断言单个模型退步。另列等尝试预算和其他通过门槛的结果。

## 数据与方法

[itemfrontier_regressions.csv](evidence/itemfrontier_regressions.csv) · [itemfrontier_summary.csv](evidence/itemfrontier_summary.csv) · [itemfrontier_equal_budget.csv](evidence/itemfrontier_equal_budget.csv)

[证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/TaskRetention/TaskRetention-evidence.zip) · [浏览全部文件](evidence/)

匿名表取自 [METR Time Horizons 1.1](https://metr.org/time-horizons/) 和[逐题结果](https://metr.org/assets/task_results_1_1.yaml)。另见[来源与校验值](evidence/sources.csv)及[成功率增量分解](../NewGround/README.zh-CN.md)。

用 Python 3 在解压后的专题目录或 evidence 目录中执行。

~~~sh
python3 analyze_itemfrontier.py
~~~
