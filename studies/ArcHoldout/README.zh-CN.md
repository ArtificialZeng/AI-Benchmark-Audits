# 六个游戏能解释不同模型的大部分提分吗？

[English](README.md) · [简体中文](README.zh-CN.md) · [项目目录](../../README.zh-CN.md)

**九款模型中只有三款达标。** 我们事先规定，切换到厂商适配接口后，同一组六个 ARC-AGI-3 公开游戏必须贡献至少一半净提分。九款模型中至少七款要达标，且三家厂商各有一款达标。实际每家各有一款达标，总数未过关。

[上一项研究](../ArcEnvironmentGains/README.zh-CN.md)用三个系列的 XHigh 档选出 **BP35、G50T、LF52、M0R0、TU93、WA30**。这次先锁定六个游戏，再看另外九款模型的 Medium 档。模型和推理档位一起变化，无法单独归因。

## 如何判断达标

对每款模型的 25 个公开游戏，逐项用厂商适配分数减去标准分数。差值为负也计入，例如 Claude Fable 5.2 在 WA30 上的退步。总和为正且六项贡献至少一半才算达标。每项原始分数在 0 到 1 之间，合计可以超过 1。判定使用原始小数。

| 官方结果页 | 净提分总和 | 六项净提分 | 六项占比 | 达标 |
| --- | ---: | ---: | ---: | :---: |
| [anthropic-claude-fable-5-2](https://arcprize.org/results/anthropic-claude-fable-5-2) | 3.985324 | 3.585703 | 89.9727% | 是 |
| [anthropic-claude-sonnet-5-5](https://arcprize.org/results/anthropic-claude-sonnet-5-5) | 2.542402 | 0.245010 | 9.6369% | 否 |
| [google-gemini-4-argon](https://arcprize.org/results/google-gemini-4-argon) | 10.941619 | 4.433442 | 40.5191% | 否 |
| [google-gemini-4-carbon](https://arcprize.org/results/google-gemini-4-carbon) | 6.511115 | 4.115239 | 63.2033% | 是 |
| [openai-gpt-6-1-sol](https://arcprize.org/results/openai-gpt-6-1-sol) | 17.100372 | 5.136571 | 30.0378% | 否 |
| [openai-gpt-6-3-astra](https://arcprize.org/results/openai-gpt-6-3-astra) | 8.891098 | 4.859564 | 54.6565% | 是 |
| [openai-gpt-6-astra](https://arcprize.org/results/openai-gpt-6-astra) | 11.402955 | 4.778431 | 41.9052% | 否 |
| [openai-gpt-6-luna](https://arcprize.org/results/openai-gpt-6-luna) | 0.062809 | 0.000000 | 0.0000% | 否 |
| [openai-gpt-6-sol](https://arcprize.org/results/openai-gpt-6-sol) | 1.719291 | 0.163105 | 9.4867% | 否 |

同一组六项在 Fable 5.2 上贡献近九成，在 Sonnet 5.5 上不到一成。占比只描述提分分布。例如 Luna 的总增益很小，完全来自另外十九个游戏。

## 换一组六项能否达标

据 Gemini 报告，**即使看完九款模型再选，最好的共同组合也仅覆盖四款**。177,100 个组合里只有一组做到这一点，它把 M0R0 和 WA30 换成 SK48 和 TN36。共有 408 组能覆盖至少三款且三家各有代表。这个计数只能描述这份表，无法给出未来模型的达标概率。

## 证据边界

- 表中链接指向各型号的官方结果页。程序冻结了 `tasks.v3` 中 `medium` 和 `provider-adapter-medium` 两列的 225 对分数。独立复核者可用相同快照比对页面摘要和逐项分数。
- [ARC Prize 官方说明](https://docs.arcprize.org/theory/intro-to-games)区分了 25 个公开演示环境与用于排名的 55 个半私有环境。这里的结果不能用来分解榜单提分。
- 九款中有五款来自同一厂商，相关模型可能表现相近。选题和检验使用了同一组游戏，这次只留出了模型。
- 导出报告有部分编号重新起算，包括末尾的游戏排名。请按游戏代号对齐，报告文本保留导出时的编号。

## 核验状态

Gemini 提供了 [Python 核验程序](verify.py)和[报告输出](reported-output.txt)。已核对冻结输入、脚本摘要及语法，尚未独立运行或通过外部科学审查。在本目录用 Python 3.11 或以上版本运行 `python3 verify.py`，只需标准库。[文件校验清单](SHA256SUMS)仅覆盖本目录。
