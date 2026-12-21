# Office 文件里的第七个字节

<!-- study-navigation -->
[English](README.md) · [简体中文](README.zh-CN.md) · [AI 评测复现](../../README.zh-CN.md)

**1,040 对验证样本中，单字节规则选中已发布专家文件 962 次，错 1 次，另有 77 次无法区分。**

重新打包会抹去信号。这个字节反映打包方式，不能鉴定作者。公开资料也无法证明评分者曾看到该字节。验证集按提交来源区分，题目可能重复。

[数据](pairs.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/Byte07/Byte07.html) · [SHA256SUMS](SHA256SUMS)

## 复算

在本目录使用 Python 3.10 或以上版本运行，保留断言。英文页提供方法和来源。

~~~sh
python3 check.py
python3 second_count.py
python3 replicate/verify_observations.py
~~~

保存 HTML 文件后用浏览器打开，在页首切换到中文。
