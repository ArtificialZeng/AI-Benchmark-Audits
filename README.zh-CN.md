# AI 评测复现

[English](README.md) · [简体中文](README.zh-CN.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.zh-CN.md)

## 公开数据研究记录

**4 个专题 · 10 条记录** · [总索引](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/research/README.zh-CN.md#field-ai-benchmark-audits)

| 专题 | 一项报告结果 | 记录 |
|---|---|---|
| [智能体的任务、工具与重复运行](studies/AgentComparisons/README.zh-CN.md) | 205 组同任务比较中，17 组出现领先者换位，两侧分差均超过 5 个百分点。 | [129](studies/AgentComparisons/README.zh-CN.md#r129) · [153](studies/AgentComparisons/README.zh-CN.md#r153) · [246](studies/AgentComparisons/README.zh-CN.md#r246) |
| [翻译、词元与未作答问题](studies/LanguageBenchmarks/README.zh-CN.md) | WMT26 专项榜第一名参加了 23 项中的 3 项。只比较参加全部项目的 19 个系统时，TRIVE 居首。 | [150](studies/LanguageBenchmarks/README.zh-CN.md#r150) · [185](studies/LanguageBenchmarks/README.zh-CN.md#r185) · [220](studies/LanguageBenchmarks/README.zh-CN.md#r220) |
| [AI 如何回答新闻问题](studies/NewsAssessments/README.zh-CN.md) | 同样 128 条有严重引语问题的回答，占含引语回答的 12.16%，占全部受评核心回答的 4.72%。 | [192](studies/NewsAssessments/README.zh-CN.md#r192) · [193](studies/NewsAssessments/README.zh-CN.md#r193) · [194](studies/NewsAssessments/README.zh-CN.md#r194) |
| [AI 专业任务中的专家复核瓶颈](studies/ReviewBottlenecks/README.zh-CN.md) | 在 GDPval 模型中，专家首次复核占 GPT-5 单轮人机尝试时长的 96.0%、成本的 99.1%；零秒推理也仅将试 1 次效率提至 1.137 倍。 | [263](studies/ReviewBottlenecks/README.zh-CN.md#r263) |

这些记录由 Gemini（Carbon，High）依据公开资料整理，发布时未独立复算。部分记录使用同一批数据，或转述所引文献的研究结果。

## 半价适配能否比最佳标准档提分？

[ARC-AGI-3 预算检验](studies/ArcHalfCost/README.zh-CN.md) · 16 款中仅 1 款达到半价且多拿至少 10 个百分点。让八款达标需要约 74.7% 的预算。

## 将六个游戏放到九款新模型上检验

[六项提分占比](studies/ArcHoldout/README.zh-CN.md) · 预选组合在三款模型上贡献至少一半净提分，未达七款门槛。事后最优组合也只覆盖四款。仅限公开演示。

## ARC 的两个评测集

[六个环境能解释多少提分？](studies/ArcEnvironmentGains/README.zh-CN.md) · 三系列的演示集分析不能分解半私有榜单得分。原定四模型检验未决。

## 为什么需要跨组任务编号

[同一批匿名曲线，14 项或 1 项达标](studies/TaskPairing/README.zh-CN.md) · 合成例只改变配对就能让达标数相差 13 项。真实达标数未知。

## 同一条连续均值曲线

[达标数可以取遍 0 至 14](studies/TeamScalingCounts/README.zh-CN.md) · 15 套合成例共用所有小团队逐项轨迹与百智能体全程均值。真实达标数未知。

## 百智能体的提速和输出预算

[同一组均值能对应多少项达标？](studies/TeamScaling/README.zh-CN.md) · 匹配 54 个作图点和 14 个系数的两组合成结果分别为 0/14 和 14/14。原实验的逐项表现未知。

## 物理评测

[三次物理答题机会要分给两套 AI 吗？](studies/PhysicsTrialMix/README.zh-CN.md) · 在 56 道题上，公开汇总数据容许两项覆盖率都提高至少 4.96 个百分点，也容许两项同时下降。

## 新研究 · 长任务评测

[一次对四次](studies/OneAgainstFour/README.zh-CN.md) · 在 73 道 METR 长任务上，Claude 新版一次对旧版四次领先 **18.49 个百分点**。GPT 组领先 **0.52 个百分点**，改为家族等权后落后 **0.40 个百分点**。

[长任务进步有多依赖选题？](studies/LongTaskFamilies/README.zh-CN.md) · 去掉 37 个任务家族中影响最大的 7 个，GPT-5.4 对 o3 的领先从 **20.41 降至 7.22 个百分点**。另外两个系统在各自最不利的删组下仍领先十点以上。

## 小型开放模型的一年追赶率

[等一年，小型开放模型能追上当天的最强 AI 分数吗？](studies/OneYearCatchUp/README.zh-CN.md) · 按期追平的目标日占比从 **98.49% 降至 31.12%**。假设只把一条纪录调高 0.6 分，后一个比例就会超过半数。

## SWE-rebench 末批一百题

[榜首三次失手时，DeepSeek 至少在哪几题反复成功？](studies/RepeatSolves/README.zh-CN.md) · 假定各轮评测使用相同题目，公开分组总数给出的下界为三题，全部来自两个很小的分组。

## FrontierEcon

[按严谨性选稿，为什么几乎全部净增益都来自两篇论文？](studies/FrontierEconSelection/README.zh-CN.md) · 30 篇论文的严格评分平均提高 0.97 个百分点，两篇贡献 96.9% 的净增益。源码校验有差异，待复核。

## FantasticML

[转到未见领域，两款模型能保住 45 项胜出中的 41 项吗？](studies/FantasticMLHoldout/README.zh-CN.md) · 看完全表再选能覆盖 41 项。每次用其他六个领域选模型，七轮留出合计覆盖 34 至 39 项。

## Vending-Bench 3

[换个结算日，领先还能保持吗？](studies/VendingSettlement/README.zh-CN.md) · 报告显示，Astra 在最后 90 日均保持均值领先，但一种固定配对下的胜率仅为五成。待独立复算。

## ARC-AGI-3 厂商适配器

[同模型同档位比较](studies/AdapterPairs/README.zh-CN.md) · 标准分至少 0.50 的 27 对中 26 对提分且省钱，全部样本则为 78 对中 55 对。待复现。

## 两期 ForecastBench 对照

[两期 ForecastBench 对照](studies/ForecastRoster/README.zh-CN.md) · 超过十二月超级预测员中位数的都是新增条目。其中有七月已经参赛的团队。待复现。

## HLE 修订版的提分

[表 2 与正文对照](studies/HLEAttribution/README.zh-CN.md) · 七个模型中有六个的全卷提分不一致。两组数字会改变半个百分点容差下的归因判断。数值待独立复现。

## 如何读懂 AI 任务时长评测

**本节共 13 个专题** · 六项分析使用同一份 METR Time Horizons 1.1 档案，分别研究同一批系统和任务的不同问题。

| 研究 | 主要发现 | 证据 |
| --- | --- | --- |
| [AI 完成任务的时间跨度多久翻一倍？](studies/HorizonPace/README.zh-CN.md) | 按 23 个系统的发布时间拟合，50% 成功率对应的任务时长约 **122 天翻倍**。去掉最早一个系统，2025 年后的加速就变成了减速。 | [CSV](studies/HorizonPace/evidence/HorizonPace/horizonpace_published_trends.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/HorizonPace/evidence/HorizonPace/HorizonPace.html) · [证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/HorizonPace/HorizonPace-evidence.zip) |
| [长任务里有多少人类实测计时？](studies/ClockCoverage/README.zh-CN.md) | 228 道任务中，人类实测参考时间达到 8 小时的只有 **5 道**，其中仅 1 道达到 16 小时。 | [CSV](studies/ClockCoverage/evidence/ClockCoverage/clockcoverage_high_end_items.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/ClockCoverage/evidence/ClockCoverage/ClockCoverage.html) · [证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/ClockCoverage/ClockCoverage-evidence.zip) |
| [七道任务改变了长任务预测](studies/LongHoldout/README.zh-CN.md) | 把参考时长 2 至不足 4 小时的七道任务纳入拟合后，**23 个系统**的预测成功率全部下降，平均下降 21.59 个百分点。 | [CSV](studies/LongHoldout/evidence/LongHoldout/longholdout_fixed_test_summary.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/LongHoldout/evidence/LongHoldout/LongHoldout.html) · [证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/LongHoldout/LongHoldout-evidence.zip) |
| [成功率的增量从哪里来？](studies/NewGround/README.zh-CN.md) | 2025 至 2026 两批系统的平均单次成功率提高 **8.76 个百分点**，其中 0.90 个百分点来自此前没有成功记录的 9 道任务。 | [CSV](studies/NewGround/evidence/NewGround/newground_decomposition.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/NewGround/evidence/NewGround/NewGround.html) · [证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/NewGround/NewGround-evidence.zip) |
| [上一批系统做过的题，下一批都能做吗？](studies/TaskRetention/README.zh-CN.md) | 至少成功一次的任务从 2025 年的 206 道增加到 2026 年的 **214 道**，共 228 道。其中有 1 道题在 2025 年有通过记录，2026 年这一批却无人通过。 | [CSV](studies/TaskRetention/evidence/itemfrontier_regressions.csv) · [证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/TaskRetention/TaskRetention-evidence.zip) |
| [试四次，换系统还是继续重试？](studies/OnePair/README.zh-CN.md) | 每题共试四次，把尝试分给两个系统，在同一批 228 题上的预期覆盖变化分别为 **−2.47 题和 +0.62 题**。区别在于用哪些任务挑选系统。 | [CSV](studies/OnePair/evidence/OnePair/crossselect_summary.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/OnePair/evidence/OnePair/OnePair.html) · [证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/OnePair/OnePair-evidence.zip) |

## 评测实际拿到了哪些文件？

从任务表追到真实下载内容，再看音轨完整性和 Office 打包方式如何影响复现。

![AI 评测复现](overview.zh-CN.svg)

## 多项选择题文本

| 专题 | 主要发现 | 证据 |
| --- | --- | --- |
| [MMMLU 选项](studies/ChoiceAudit/README.zh-CN.md) | MMMLU 的 14 份语言文件共 196,588 行，**244 行**的标注答案与另一选项文字完全相同。仅凭重复无法推断分数变化。 | [数据](studies/ChoiceAudit/collisions.csv) |

## GDPval 文件

| 专题 | 主要发现 | 证据 |
| --- | --- | --- |
| [固定题库为何仍会取到不同的附件](studies/MovingInputs/README.zh-CN.md) | Inspect Evals 读取旧版任务表，附件链接却指向新版。220 道题中有 12 道收到的文件组合与两版都不一致。 | [数据](studies/MovingInputs/tasks.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/MovingInputs/MovingInputs.html) |
| [三条音轨同时停在 32 MiB](studies/At32MiB/README.zh-CN.md) | 两道 GDPval 任务中的三条 WAV 音轨都停在 33,554,432 字节。旧版鼓轨还有 20.635 秒，另两条按文件头各短 87.495 秒。 | [数据](studies/At32MiB/lengths.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/At32MiB/At32MiB.html) |
| [Office 文件里的第七个字节](studies/Byte07/README.zh-CN.md) | 1,040 对验证样本中，单字节规则选中已发布专家文件 962 次，错 1 次，另有 77 次无法区分。 | [数据](studies/Byte07/pairs.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/Byte07/Byte07.html) |

## 结论边界

* **MovingInputs**　用正式版 Inspect 的文件读取函数重放了 62 对文件。内容检测只在 4 道题的 5 份文件中发现差异。补丁让 262 条链接都指向旧版提交，未测模型得分。
* **At32MiB**　三份文件以外还有更大的附件。五个指定编辑点都在截断前。不能推断全库存在统一上限，也无法判断成绩是否改变。
* **Byte07**　重新打包会抹去信号。这个字节反映打包方式，不能鉴定作者。公开资料也无法证明评分者曾看到该字节。验证集按提交来源区分，题目可能重复。

## 离线复算

下载[完整仓库](https://github.com/ArtificialZeng/AI-Benchmark-Audits/archive/refs/heads/main.zip)，解压后在浏览器中打开 HTML。在仓库根目录运行以下命令，需 Python 3.10 或以上版本。各专题列出来源、版本和校验值。

~~~sh
(cd studies/MovingInputs && python3 verify.py)
(cd studies/At32MiB && python3 check.py)
(cd studies/Byte07 && python3 check.py && python3 second_count.py && python3 replicate/verify_observations.py)
~~~

独立分析使用公开数据，采集日期见各专题。署名与数据许可见各专题。结论由本项目负责。
