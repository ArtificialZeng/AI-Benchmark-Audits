# AI 评测复现

[English](README.md) · [简体中文](README.zh-CN.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.zh-CN.md)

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

独立分析使用截至 2026 年 12 月 21 日 UTC 采集的公开数据。署名与数据许可见各专题。结论由本项目负责。
