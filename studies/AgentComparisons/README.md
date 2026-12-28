# AI agents across tasks, tools and repeated runs

[English](README.md) · [简体中文](README.zh-CN.md) · [AI evaluation](../../README.md) · [Bilingual CSV](records.csv)

> Gemini (Carbon, High) analysed public sources for these notes. The figures have not been independently recalculated for publication. Some records revisit the same data or report results from the cited authors.

- [129 · When a different agent changes the winner](#r129)
- [153 · Expert review and rework reverse the model ranking](#r153)
- [246 · How often did voice agents succeed on all three runs after passing at least once?](#r246)

<a id="r129"></a>

## 129 · When a different agent changes the winner

In 17 of 205 matched comparisons, switching between general and specialised agents changed which model led. Both margins exceeded five percentage points.

**Scope**

The tests cover three historical benchmarks. Tools and costs differ across configurations, so model effects cannot be isolated.

**Sources**

HAL paper, 2025, appendix tables A14, A15 and A19.

[Source 1 · arxiv.org](https://arxiv.org/pdf/2510.11977#page=44) · [Source 2 · arxiv.org](https://arxiv.org/pdf/2510.11977#page=47) · [Source 3 · arxiv.org](https://arxiv.org/pdf/2510.11977#page=58)

---

<a id="r153"></a>

## 153 · Expert review and rework reverse the model ranking

The speed and cost rankings of four models reversed in GDPval’s scenarios. GPT-4o generated outputs fastest, but GPT-5 ranked first after one attempt, expert review and human rework on failure.

**Scope**

The table models alternative workflows. It cannot establish actual time savings in a workplace.

**Sources**

GDPval paper, 2025, appendix A.2.4 and table 2.

[Source 1 · cdn.openai.com](https://cdn.openai.com/pdf/d5eb7428-c4e9-4a33-bd86-86dd4bcf12ce/GDPval.pdf)

---

<a id="r246"></a>

## 246 · How often did voice agents succeed on all three runs after passing at least once?

In five simulated enterprise settings in DuplexWorld, the share of three-run combinations that included both a success and a failure ranged from 59.3% to 82.4% across five voice agents. The denominator for each agent includes only combinations with at least one success.

| System 系统 | At least one success 至少一次成功 | All three successful 三次全成 | Mixed results among combinations with a success 成功过但未三次全成 |
|---|---:|---:|---:|
| Grok Voice Think Fast 1.0 | 911 | 371 | 59.3% (540/911) |
| GPT-Realtime-2.1 | 941 | 344 | 63.4% (597/941) |
| Gemini-3.1-Flash-Live | 840 | 207 | 75.4% (633/840) |
| GPT-Realtime-2.1-mini | 517 | 91 | 82.4% (426/517) |
| Nova 2 Sonic | 31 | 10 | 67.7% (21/31) |

Each system ran 135 scenarios five times each. Choosing three of those five runs gives ten combinations per scenario and 1,350 per system. Two combinations such as runs 1–2–3 and 1–2–4 share two observations. They cannot be treated as independent calls.

Results varied by setting. For GPT-Realtime-2.1 in logistics, 87 of 190 combinations with a success also included a failure (45.8%). Nova 2 Sonic had only 31 combinations with a success across all five settings. Confidence intervals overlap, and the benchmark used simulated users and automated scoring. These figures cannot estimate the probability that a real customer will fail on a retry.

### Sources and scope · 来源与范围

[DuplexWorld preprint · 预印本](https://arxiv.org/abs/2608.10716), 11 August 2026, [Table 3 and Appendix H, equation 2](https://arxiv.org/pdf/2608.10716), PDF pp. 7 and 16. The comparison uses the five enterprise settings and excludes pathfinding.
