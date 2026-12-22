# 试四次，换系统还是继续重试？

[English](README.md) · [简体中文](README.zh-CN.md) · [本科目全部研究](../../README.zh-CN.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.zh-CN.md)

每题共试四次，把尝试分给两个系统，在同一批 228 题上的预期覆盖变化分别为 **−2.47 题和 +0.62 题**。区别在于用哪些任务挑选系统。

固定 13 个候选系统，选择时排除待评分的整个任务家族。用有人类通过记录的 165 题选系统时，单系统重试占优。扩大选题范围后，两个系统分配尝试占优。不同家族选出的组合可以不同。

**结论边界**　历史回放以至少一次通过为准。配对和补充难度排序只描述这个样本，实际部署还涉及成本和实时表现。

## 数据与方法

[crossselect_summary.csv](evidence/OnePair/crossselect_summary.csv) · [one_pair.csv](evidence/OnePair/one_pair.csv) · [comparisons.csv](evidence/OnePair/comparisons.csv)

[离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/OnePair/evidence/OnePair/OnePair.html) · [证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/OnePair/OnePair-evidence.zip) · [浏览全部文件](evidence/OnePair/)

[完整研究说明与来源](evidence/OnePair/README.zh-CN.md) · 下载 HTML 后用浏览器在本地打开。

第三张表比较 73 道人类参考用时至少一小时的题目。五个后期系统等权、剔除并列后，按旧系统成绩判断两题难易的准确率为 85.06%，按人类时长为 63.50%。只保留实测时长子集时，优势缩小。
