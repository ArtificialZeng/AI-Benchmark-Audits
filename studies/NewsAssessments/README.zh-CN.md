# AI 如何回答新闻问题

[English](README.md) · [简体中文](README.zh-CN.md) · [AI 评测](../../README.zh-CN.md) · [双语清单 CSV](records.csv)

> 这些记录由 Gemini（Carbon，High）依据公开资料整理，发布时未独立复算。部分记录使用同一批数据，或转述所引文献的研究结果。

- [192 · 新闻助手的直接引语有严重问题，按全部回答和含引语回答统计相差多少？](#r192)
- [193 · 同一组新闻上摘要准确率最高的浏览器，研究者采集到的有效摘要也最多吗？](#r193)
- [194 · AI 答对新闻选择题后，去掉选项有多少次未获判对？](#r194)

<a id="r192"></a>

## 192 · 新闻助手的直接引语有严重问题，按全部回答和含引语回答统计相差多少？

记者在四款 AI 助手的回答中发现，**128 条回答**存在严重的直接引语准确性问题。在含直接引语的回答中，这些回答占 12.16%。在全部受评核心回答中，它们占 4.72%。

较少使用直接引语的助手，出现这类错误的机会也较少。如果读者想知道看到引语时有多大概率碰到问题，应看第一行。若关心在整批回答中遇到这类问题的频率，应看第二行。

| Answers reviewed · 统计范围 | Flagged · 严重问题回答数 | Total · 回答数 | Share · 占比 |
|---|---:|---:|---:|
| With direct quotes · 含直接引语 | 128 | 1,053 | 12.16% |
| All core answers evaluated · 全部受评核心回答 | 128 | 2,709 | 4.72% |

一条回答可以包含多处引语，但只计一次。由此无法得知每条引语的错误率，也无法判断产品整体的事实准确率。研究人员在 2025 年 5 月下旬至 6 月上旬采集回答，结果只适用于当时的受测版本。

### Sources · 来源

[EBU and BBC, *News Integrity in AI Assistants*](https://www.ebu.ch/files/live/sites/ebu/files/Publications/MIS/open/EBU-MIS-BBC_News_Integrity_in_AI_Assistants_Report_2025.pdf), October 2025, PDF p. 21 and Appendix 3, pp. 66–68.

---

<a id="r193"></a>

## 193 · 同一组新闻上摘要准确率最高的浏览器，研究者采集到的有效摘要也最多吗？

在最终纳入比较的 15 家新闻媒体中，Microsoft Edge 的摘要平均准确率在每一家都排第一。研究从 15,000 篇报道出发，多轮采集后保留了 **14,575 份 Edge 摘要**，低于 Google Chrome 和 Perplexity Comet。

首轮自动采集的差距更大。经过补采，三款浏览器的保留率都超过 97%。研究者对 Edge 和 Comet 各进行了三轮采集，对 Chrome 进行了两轮。

| Browser · 浏览器 | First round · 首轮保留 | All rounds · 补采后保留 | Collection rounds · 采集轮次 |
|---|---:|---:|---:|
| Microsoft Edge | 9,552 | 14,575 | 3 |
| Google Chrome | 13,728 | 14,800 | 2 |
| Perplexity Comet | 12,628 | 14,973 | 3 |

三款浏览器都有摘要的报道为 14,365 篇。进一步筛选后，研究者用 13,777 篇报道比较准确率。这一共同样本的结果无法确定全部 15,000 篇报道上的排名。自动采集脚本超时、采集日期和浏览器版本都会影响保留数量，不能用未保留的数量估计用户实际遇到的失败率。

### Sources · 来源

[AI-Powered Browsers Are Broadly Accurate News Summarizers That Reduce Political Bias and Negative Affect](https://arxiv.org/pdf/2607.18931v1), preprint, July 2026, Tables A.2, A.3 and B.7, PDF pp. 14 and 22.

---

<a id="r194"></a>

## 194 · AI 答对新闻选择题后，去掉选项有多少次未获判对？

2026 年 4 月 6 日，研究人员让六个 AI 模型用两种方式回答新闻问题。850 个配对记录中，五选一的正确率为 86.9%。三位 AI 评分员给自由作答评出的得分率介于 70.2% 和 71.1% 之间。

**为什么只能给出下限？** 假设自由作答获判正确的记录，在选择题中也全部答对。即使两组正确记录尽可能重合，并采用给分最宽松的评分员，选择题答对的记录里仍有约 18% 在自由作答中未获判对。如果还有一些题是自由作答正确、选择题错误，那么这个比例会更高。

| Answer format · 作答方式 | Scored correct · 获判正确的比例 |
|---|---:|
| Five options · 五选一 | 86.9% |
| Free response · 自由作答 | 70.2%–71.1% |

五个模型各贡献 150 个配对记录，另一个贡献 100 个。自由作答的得分范围反映评分员之间的差异。850 条记录中有 45 条未获一致判断。所见论文节选未提供逐题交叉表，无法确定两种作答都正确的确切次数，也不能把所有未得分的回答归为事实错误。

### Sources · 来源

[Evaluating Commercial AI Chatbots as News Intermediaries](https://arxiv.org/pdf/2605.22785), May 2026 preprint, section 2.5 and Figure 3, PDF p. 6.
