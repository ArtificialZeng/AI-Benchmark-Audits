# 三条音轨同时停在 32 MiB

<!-- study-navigation -->
[English](README.md) · [简体中文](README.zh-CN.md) · [AI 评测复现](../../README.zh-CN.md)

**两道 GDPval 任务中的三条 WAV 音轨都停在 33,554,432 字节。旧版鼓轨还有 20.635 秒，另两条按文件头各短 87.495 秒。**

三份文件以外还有更大的附件。五个指定编辑点都在截断前。不能推断全库存在统一上限，也无法判断成绩是否改变。

[数据](lengths.csv) · [离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/At32MiB/At32MiB.html) · [SHA256SUMS](SHA256SUMS)

## 复算

在本目录使用 Python 3.10 或以上版本运行，保留断言。英文页提供方法和来源。

~~~sh
python3 check.py
~~~

保存 HTML 文件后用浏览器打开，在页首切换到中文。
