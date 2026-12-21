# 固定题库为何仍会取到不同的附件

<!-- study-navigation -->
[English](README.md) · [简体中文](README.zh-CN.md) · [AI 评测复现](../../README.zh-CN.md)

**Inspect Evals 读取旧版任务表，附件链接却指向新版。220 道题中有 12 道收到的文件组合与两版都不一致。**

用正式版 Inspect 的文件读取函数重放了 62 对文件。内容检测只在 4 道题的 5 份文件中发现差异。补丁让 262 条链接都指向旧版提交，未测模型得分。

[数据](tasks.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/MovingInputs/MovingInputs.html) · [SHA256SUMS](SHA256SUMS)

[补丁](PinGDPval.patch) · [真实读取重放](replay.py) · [逐文件核验](content.csv)

## 复算

在本目录使用 Python 3.10 或以上版本运行，保留断言。英文页提供方法和来源。

~~~sh
python3 verify.py
~~~

保存 HTML 文件后用浏览器打开，在页首切换到中文。
