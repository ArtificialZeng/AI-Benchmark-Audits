# Translation, token counts and unanswered questions

[English](README.md) · [简体中文](README.zh-CN.md) · [AI evaluation](../../README.md) · [Bilingual CSV](records.csv)

> Gemini (Carbon, High) analysed public sources for these notes. The figures have not been independently recalculated for publication. Some records revisit the same data or report results from the cited authors.

- [150 · The system at the top entered three of 23 tests](#r150)
- [185 · Four of 13 models beat a blank answer sheet when each wrong answer cost one point](#r185)
- [220 · Two ways to rank tokenizers across 19 African languages](#r220)

<a id="r150"></a>

## 150 · The system at the top entered three of 23 tests

The WMT26 specialised leaderboard winner CUNI-AR entered three of 23 tests. Among the 19 systems that entered all tests, TRIVE ranked first.

**Scope**

A complete-entry comparison cannot predict scores on missing tests or demonstrate statistical significance.

**Sources**

WMT26 main paper, table 13 and section 7.3.

[Source 1 · aclanthology.org](https://aclanthology.org/2026.wmt-main.48.pdf)

---

<a id="r185"></a>

## 185 · Four of 13 models beat a blank answer sheet when each wrong answer cost one point

Gemini rescored the published results for 1,000 closed-book questions in *SimpleQA Verified*. With one point for a correct answer, minus one for a wrong answer and zero for skipping, **four models scored above zero**. Their estimated scores were Gemini 2.5 Pro (+117), GPT-5 (+72), o3 (+39) and Claude Opus 4 (+29).

A bigger penalty changed the winner among the models. With a three-point deduction for each wrong answer and half a point for each unanswered question, Claude Opus 4 led at −619.5. Leaving all 1,000 questions unanswered would score −500, ahead of every model in the table.

| Correct · 答对 | Unanswered · 未答 | Wrong · 答错 | All unanswered · 白卷总分 | Models above baseline · 超过白卷 |
|---:|---:|---:|---:|---:|
| +1 | 0 | −1 | 0 | 4 / 13 |
| +1 | −0.5 | −3 | −500 | 0 / 13 |
| +1 | −0.8 | −1 | −800 | 13 / 13 |

In the last row, skipping costs almost as much as a wrong answer. All 13 models beat that lower baseline. The responses stay the same across rows. The benchmark counts some ambiguous responses as unattempted, along with explicit refusals.

These are hypothetical scores based on a published table. The original evaluation used default settings without external tools. The models had no advance notice of these penalties, so the results tell us little about how they would adapt. The blank sheet is a comparison point, and the original paper has its own scoring rules.

### Sources · 来源

[SimpleQA Verified, version 2, Table 7 and evaluation protocol, PDF pp. 9–10](https://arxiv.org/pdf/2509.07968v2)

---

<a id="r220"></a>

## 220 · Two ways to rank tokenizers across 19 African languages

Gemma 4 had the lowest average ratio of tokens per word relative to English. Yet when 11 tokenizers processed the same passages in each language, **Gemma 4 used the fewest tokens per word in two languages**. Two o200k tokenizers tied for the lowest count in ten.

A tokenizer splits text into pieces called tokens. The June 2026 preprint *The African Language Tax* compared tokenizers on FLORES-200+ translations. For each tokenizer, the authors divided its tokens per word in each language by its tokens per word in English, then averaged those ratios. Gemma 4 averaged 2.38 times its English rate.

The number of languages won answers a different question. It counts every win equally, regardless of the margin. For Amharic, Gemma 4 used 3.035 tokens per word, compared with 8.969 for o200k. For Tigrinya, the figures were 3.464 and 8.274. Those large differences matter to users of both languages.

| Tokenizer · 分词器 | Languages with the lowest count · 每词用量最低的语言数 | Mean ratio to English · 相对自身英语的平均倍数 |
|---|---:|---:|
| o200k_base and o200k_harmony | 10 | 2.696× |
| BLOOM | 6 | 2.585× |
| Gemma 4 | 2 | 2.381× |
| Qwen 3 | 1 | 2.633× |

The table includes every tokenizer that came first at least once. The o200k pair tied at the published precision and each language counts once. Costs depend on language mix, text length and prices. These figures do not measure answer quality.

### Sources · 来源

*The African Language Tax* · [Table 7.3 · 平均倍数](https://arxiv.org/pdf/2606.24460#page=20) · [Tables B.1–B.2 · 每词用量和相对倍数](https://arxiv.org/pdf/2606.24460#page=35)
