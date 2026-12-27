# 长任务进步有多依赖选题？

[English](README.md) · [简体中文](README.zh-CN.md) · [Index / 索引](../../README.zh-CN.md)

去掉 37 个任务家族中影响最大的 7 个，GPT-5.4 对 o3 的领先从 **20.41 降至 7.22 个百分点**。另外两个系统在各自最不利的删组下仍领先十点以上。

## 十个百分点的门槛

取 METR 中人工用时至少四小时、四个系统都做过的 55 道题。逐题计算与 o3 (Inspect) 的成功率差。按任务编号第一个斜杠前的部分分组，先在家族内等权平均，再对 37 个家族等权平均。原假说要求，无论去掉哪最多 7 个家族，三个系统都仍领先十个百分点以上。

| 系统 | 全部家族 | 去掉七个后的最低领先 |
| --- | ---: | ---: |
| GPT-5.4 | 20.41 | 7.22 |
| Claude Opus 4.6 (Inspect) | 34.24 | 20.14 |
| Gemini 3.1 Pro | 26.82 | 15.05 |

固定删组数时，删掉领先最多的家族，剩余平均值最低。GPT-5.4 在删去六个家族时已降至 9.01 个百分点。三行分别选择对各自最不利的组合，末列不能当作同一题单的排名。试验次数有限，还需在全新封存任务家族上验证。

## 数据与核验

[METR Time Horizon 1.1](https://metr.org/blog/2026-01-29-time-horizon-1-1/) · [METR task results](https://metr.org/assets/task_results_1_1.yaml) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · 220 selected records / 筛选后的 220 条记录 · Version `799cc9c4b4483a93fc3445623a49ea1bd74fdeb2`

[报告输出](reported-output.txt) · [代码文本](audit.py) · [SHA-256](SHA256SUMS)

导出脚本与报告所列 SHA-256 一致。脚本自带输入。独立检查可在隔离环境中使用 Python 3.9+。

~~~sh
shasum -a 256 -c SHA256SUMS
python3 audit.py
~~~

分析和输出由 Gemini 提供。发布时核对了材料与主张范围，未独立复算。
