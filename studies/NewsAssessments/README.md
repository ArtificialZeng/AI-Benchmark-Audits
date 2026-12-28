# AI answers about the news

[English](README.md) · [简体中文](README.zh-CN.md) · [AI evaluation](../../README.md) · [Bilingual CSV](records.csv)

> Gemini (Carbon, High) analysed public sources for these notes. The figures have not been independently recalculated for publication. Some records revisit the same data or report results from the cited authors.

- [192 · How often did news answers from AI assistants have serious quotation problems?](#r192)
- [193 · Edge led on summary accuracy, but researchers collected fewer of its summaries](#r193)
- [194 · At least 18% of correct multiple-choice news answers received no credit without the options](#r194)

<a id="r192"></a>

## 192 · How often did news answers from AI assistants have serious quotation problems?

Journalists flagged **128 answers** from four AI assistants for significant problems with the accuracy of direct quotations. Those answers made up 12.16% of the answers that contained quotes and 4.72% of all the core answers evaluated.

An assistant that quotes people less often has fewer opportunities to get quotations wrong. The first rate describes what readers encounter when an answer includes a quotation. The second describes what they encounter across the full set of answers.

| Answers reviewed · 统计范围 | Flagged · 严重问题回答数 | Total · 回答数 | Share · 占比 |
|---|---:|---:|---:|
| With direct quotes · 含直接引语 | 128 | 1,053 | 12.16% |
| All core answers evaluated · 全部受评核心回答 | 128 | 2,709 | 4.72% |

An answer can contain several quotations and still count only once. These figures cannot tell us the error rate per quotation or the overall accuracy of a product. The study collected responses in late May and early June 2025. Later versions may perform differently.

### Sources · 来源

[EBU and BBC, *News Integrity in AI Assistants*](https://www.ebu.ch/files/live/sites/ebu/files/Publications/MIS/open/EBU-MIS-BBC_News_Integrity_in_AI_Assistants_Report_2025.pdf), October 2025, PDF p. 21 and Appendix 3, pp. 66–68.

---

<a id="r193"></a>

## 193 · Edge led on summary accuracy, but researchers collected fewer of its summaries

In a study of AI news summaries, Microsoft Edge had the highest average accuracy for each of 15 news outlets in the final sample. Yet the researchers retained **14,575 Edge summaries from 15,000 articles**, fewer than they retained for either Google Chrome or Perplexity Comet.

The first automated collection produced a much larger gap. Further attempts brought the retention rate above 97% for all three browsers. The researchers made three collection attempts across the study for Edge and Comet and two for Chrome.

| Browser · 浏览器 | First round · 首轮保留 | All rounds · 补采后保留 | Collection rounds · 采集轮次 |
|---|---:|---:|---:|
| Microsoft Edge | 9,552 | 14,575 | 3 |
| Google Chrome | 13,728 | 14,800 | 2 |
| Perplexity Comet | 12,628 | 14,973 | 3 |

The researchers obtained summaries from all three browsers for 14,365 articles. After further filtering, they compared accuracy on 13,777 articles. The results for that shared sample cannot establish which browser would have scored highest across all 15,000. Script timeouts, collection dates and browser versions can affect how many summaries researchers retain.

### Sources · 来源

[AI-Powered Browsers Are Broadly Accurate News Summarizers That Reduce Political Bias and Negative Affect](https://arxiv.org/pdf/2607.18931v1), preprint, July 2026, Tables A.2, A.3 and B.7, PDF pp. 14 and 22.

---

<a id="r194"></a>

## 194 · At least 18% of correct multiple-choice news answers received no credit without the options

On 6 April 2026, researchers tested six AI models on news questions in two formats. Across 850 paired model–question observations, the models answered 86.9% of the five-option questions correctly. Three AI judges gave the free responses scores ranging from 70.2% to 71.1%.

**Why a lower bound?** Imagine that every free response awarded credit also had a correct multiple-choice answer. Even with this maximum overlap and the most generous judge, about 18% of the multiple-choice successes would still lack a corresponding free-response success. If any free responses earned credit where the multiple-choice answer was wrong, that share would be larger.

| Answer format · 作答方式 | Scored correct · 获判正确的比例 |
|---|---:|
| Five options · 五选一 | 86.9% |
| Free response · 自由作答 | 70.2%–71.1% |

Five models contributed 150 pairs each and one contributed 100. The free-response range reflects differences among judges. They did not all agree on 45 of the 850 observations. The published excerpt lacks the question-by-question cross-tabulation. It cannot tell us the exact overlap or how often a scoring disagreement reflected a factual mistake.

### Sources · 来源

[Evaluating Commercial AI Chatbots as News Intermediaries](https://arxiv.org/pdf/2605.22785), May 2026 preprint, section 2.5 and Figure 3, PDF p. 6.
