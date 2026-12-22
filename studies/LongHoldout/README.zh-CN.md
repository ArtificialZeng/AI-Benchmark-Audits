# 七道任务改变了长任务预测

[English](README.md) · [简体中文](README.zh-CN.md) · [本科目全部研究](../../README.zh-CN.md) · [AI4Science](https://github.com/ArtificialZeng/ArtificialZeng/blob/main/README.zh-CN.md)

把参考时长 2 至不足 4 小时的七道任务纳入拟合后，**23 个系统**的预测成功率全部下降，平均下降 21.59 个百分点。

测试集固定为参考时长至少 4 小时的 55 道任务。第一次只用不足 2 小时的题拟合曲线，第二次补入七道中等时长的题。被评测的 AI 系统保持不变。

**结论边界**　这是事后探索。原始留出测试与固定测试集的补充分析分开列出。预测值下降本身不代表预测更准确。

## 数据与方法

[longholdout_fixed_test_summary.csv](evidence/LongHoldout/longholdout_fixed_test_summary.csv) · [longholdout_summary.csv](evidence/LongHoldout/longholdout_summary.csv)

[离线报告](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/LongHoldout/evidence/LongHoldout/LongHoldout.html) · [证据包 ZIP](https://github.com/ArtificialZeng/AI-Benchmark-Audits/raw/refs/heads/main/studies/LongHoldout/LongHoldout-evidence.zip) · [浏览全部文件](evidence/LongHoldout/)

[完整研究说明与来源](evidence/LongHoldout/README.zh-CN.md) · 下载 HTML 后用浏览器在本地打开。
