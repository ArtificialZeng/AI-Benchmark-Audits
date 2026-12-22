#!/usr/bin/env python3
"""Build standalone offline bilingual interactive ClockCoverage.html.

Pure Python 3 standard library only. Reads strictly from the current directory:
  agents.csv, people.csv, results.csv, clockcoverage_neighborhood.csv,
  clockcoverage_slices.csv, clockcoverage_sensitivity.csv, clockcoverage_high_end_items.csv
Preserves anonymous item IDs (1..228) and family IDs (1..79); never reconstructs prompts.
English default with instant Simplified Chinese toggle (#zh or language button).
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build_payload():
    nb = list(csv.DictReader((ROOT / "clockcoverage_neighborhood.csv").open(encoding="utf-8")))
    sl = list(csv.DictReader((ROOT / "clockcoverage_slices.csv").open(encoding="utf-8")))
    se = list(csv.DictReader((ROOT / "clockcoverage_sensitivity.csv").open(encoding="utf-8")))
    hi = list(csv.DictReader((ROOT / "clockcoverage_high_end_items.csv").open(encoding="utf-8")))
    return {"nb": nb, "sl": sl, "se": se, "hi": hi}


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ClockCoverage — Direct Observational Support Around METR 50% Time Horizons</title>
<style>
:root{
  --paper:#f8f6f1;--card:#ffffff;--ink:#162028;--muted:#58636e;
  --rule:#ded6c8;--navy:#1e3a8a;--teal:#0f766e;--amber:#b45309;
  --crimson:#9f1239;--slate:#475569;--navy-soft:#eef2ff;--teal-soft:#ecfdf5;
  --amber-soft:#fef7e6;--crimson-soft:#fff1f3;--slate-soft:#f1f5f9;
  --serif:Georgia,"Iowan Old Style","Palatino Linotype","Songti SC","Noto Serif SC",serif;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.62 var(--sans);-webkit-font-smoothing:antialiased}
.wrap{max-width:1140px;margin:0 auto;padding:28px 20px 64px}
.masthead{border-bottom:2px solid var(--ink);padding-bottom:20px;margin-bottom:22px}
.masthead-top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:12px}
.kicker{font-size:0.78rem;letter-spacing:.11em;text-transform:uppercase;color:var(--navy);font-weight:700}
.top-actions{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
button,select{font:inherit;cursor:pointer;border:1px solid var(--rule);background:var(--card);color:var(--ink);border-radius:6px;padding:6px 11px;transition:background .15s,border-color .15s}
button:hover,select:hover{border-color:#8a8070}
button:focus-visible,select:focus-visible{outline:2px solid var(--navy);outline-offset:2px}
button.active{background:var(--ink);border-color:var(--ink);color:#fff;font-weight:600}
.masthead h1{font-family:var(--serif);margin:0 0 10px;font-size:clamp(1.7rem,3.3vw,2.5rem);line-height:1.15;letter-spacing:-0.02em;max-width:940px}
.deck{margin:0;color:var(--muted);font-size:1.01rem;max-width:900px;line-height:1.58}
.lead-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule);border-radius:8px;overflow:hidden;margin:18px 0 16px}
.lm{background:var(--card);padding:14px 16px}
.lm-k{font-size:0.74rem;color:var(--muted);text-transform:uppercase;letter-spacing:.04em;margin:0 0 4px;font-weight:600}
.lm-v{font-family:var(--serif);font-size:1.36rem;font-weight:700;margin:0 0 3px;line-height:1.2}
.lm-v.navy{color:var(--navy)}.lm-v.teal{color:var(--teal)}.lm-v.amber{color:var(--amber)}.lm-v.crimson{color:var(--crimson)}
.lm-s{font-size:0.81rem;color:var(--muted);margin:0}
.two-sides{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px;margin-bottom:20px}
.callout{border-radius:7px;padding:13px 16px;font-size:0.91rem;border:1px solid var(--rule)}
.callout.finding{background:var(--amber-soft);border-left:4px solid var(--amber)}
.callout.counter{background:var(--teal-soft);border-left:4px solid var(--teal)}
.callout h3{margin:0 0 5px;font-size:0.85rem;text-transform:uppercase;letter-spacing:.05em}
.callout p{margin:0}
.controls{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:14px 16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:12px 14px;margin-bottom:18px}
.ctrl{display:flex;flex-direction:column;gap:4px;font-size:0.79rem;color:var(--muted);font-weight:600}
.ctrl select{font-size:0.9rem;color:var(--ink);font-weight:500;width:100%}
.grid-2{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px;margin-bottom:20px}
.card{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:16px 18px}
.card h2{font-family:var(--serif);margin:0 0 4px;font-size:1.08rem}
.sub{margin:0 0 12px;font-size:0.82rem;color:var(--muted)}
svg.viz{width:100%;height:auto;display:block}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:0.81rem;color:var(--muted);margin-top:10px}
.leg{display:flex;align-items:center;gap:6px}
.sw{width:12px;height:12px;border-radius:3px;display:inline-block}
.table-card{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:18px;margin-bottom:20px;overflow-x:auto}
.table-card h2{font-family:var(--serif);margin:0 0 5px;font-size:1.1rem}
table{width:100%;border-collapse:collapse;font-size:0.84rem}
th,td{padding:7px 8px;border-bottom:1px solid var(--rule);text-align:right;white-space:nowrap}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
th{color:var(--muted);font-weight:600;font-size:0.77rem;background:#f5f2eb}
.pill{display:inline-block;padding:2px 7px;border-radius:4px;font-size:0.75rem;font-weight:600}
.pill.navy{background:var(--navy-soft);color:var(--navy)}
.pill.teal{background:var(--teal-soft);color:var(--teal)}
.pill.amber{background:var(--amber-soft);color:var(--amber)}
.pill.crimson{background:var(--crimson-soft);color:var(--crimson)}
.pill.slate{background:var(--slate-soft);color:var(--slate)}
.notes{background:var(--card);border:1px solid var(--rule);border-top:3px solid var(--ink);border-radius:8px;padding:16px 20px;margin-bottom:18px;font-size:0.9rem}
.notes h2{font-family:var(--serif);margin:0 0 8px;font-size:1.06rem}
.notes ul{margin:0;padding-left:18px}
.notes li{margin-bottom:7px}
footer{font-size:0.82rem;color:var(--muted);border-top:1px solid var(--rule);padding-top:12px}
footer a{color:var(--navy)}
@media(max-width:680px){th,td{padding:5px 6px;font-size:0.77rem}}
</style>
</head>
<body>
<div class="wrap">
  <header class="masthead">
    <div class="masthead-top">
      <span class="kicker" id="t-kicker"></span>
      <div class="top-actions">
        <button id="btn-unit" type="button"></button>
        <button id="btn-lang" type="button">中文</button>
      </div>
    </div>
    <h1 id="t-title"></h1>
    <p class="deck" id="t-deck"></p>
    <div class="lead-strip" id="lead-strip"></div>
    <div class="two-sides">
      <div class="callout finding"><h3 id="c-find-h"></h3><p id="c-find-p"></p></div>
      <div class="callout counter"><h3 id="c-cnt-h"></h3><p id="c-cnt-p"></p></div>
    </div>
  </header>

  <section class="controls" aria-label="Filters">
    <label class="ctrl"><span id="lbl-filter"></span>
      <select id="sel-filter">
        <option value="all"></option>
        <option value="no_preview"></option>
        <option value="post2025"></option>
        <option value="p50_ge_6h"></option>
      </select>
    </label>
    <label class="ctrl"><span id="lbl-band"></span>
      <select id="sel-band">
        <option value="2x"></option>
        <option value="1_5x"></option>
        <option value="3x"></option>
        <option value="p80"></option>
      </select>
    </label>
    <label class="ctrl"><span id="lbl-slice-mode"></span>
      <select id="sel-slice-mode">
        <option value="disjoint"></option>
        <option value="cumulative"></option>
      </select>
    </label>
    <label class="ctrl"><span id="lbl-slice-base"></span>
      <select id="sel-slice-base">
        <option value="both"></option>
        <option value="baseline"></option>
        <option value="all"></option>
      </select>
    </label>
  </section>

  <section class="grid-2">
    <div class="card">
      <h2 id="v1-title"></h2>
      <p class="sub" id="v1-sub"></p>
      <svg id="svg-support" class="viz" viewBox="0 0 500 320" role="img" aria-labelledby="v1-title"></svg>
      <div class="legend" id="leg-support"></div>
    </div>
    <div class="card">
      <h2 id="v2-title"></h2>
      <p class="sub" id="v2-sub"></p>
      <svg id="svg-sens" class="viz" viewBox="0 0 500 320" role="img" aria-labelledby="v2-title"></svg>
      <div class="legend" id="leg-sens"></div>
    </div>
  </section>

  <section class="table-card">
    <h2 id="tb1-title"></h2>
    <p class="sub" id="tb1-sub"></p>
    <table><thead id="tb1-head"></thead><tbody id="tb1-body"></tbody></table>
  </section>

  <section class="table-card">
    <h2 id="tb2-title"></h2>
    <p class="sub" id="tb2-sub"></p>
    <table><thead id="tb2-head"></thead><tbody id="tb2-body"></tbody></table>
  </section>

  <section class="table-card">
    <h2 id="tb3-title"></h2>
    <p class="sub" id="tb3-sub"></p>
    <table><thead id="tb3-head"></thead><tbody id="tb3-body"></tbody></table>
  </section>

  <section class="table-card">
    <h2 id="tb4-title"></h2>
    <p class="sub" id="tb4-sub"></p>
    <table><thead id="tb4-head"></thead><tbody id="tb4-body"></tbody></table>
  </section>

  <section class="notes">
    <h2 id="notes-title"></h2>
    <ul id="notes-list"></ul>
  </section>

  <footer id="t-footer"></footer>
</div>

<script>
const DATA = __DATA_JSON__;

const I18N = {
  en: {
    langBtn: "中文",
    unitHr: "Switch units: Minutes",
    unitMin: "Switch units: Hours",
    kicker: "METR Time Horizons 1.1 Audit · 23 Systems (Mar 2023 – Apr 2026) · 228 Tasks (79 Families)",
    title: "Official 50% time horizons reproduce cleanly from public counts, but horizons above 8 hours rest on thin measured-human baselines and estimated-duration tasks",
    deck: "A 50% time horizon (p50, reported in minutes/hours of human reference duration) is the point where a weighted logistic curve reaches a 50% pass rate — NOT uninterrupted machine wall-clock runtime. Across 228 tasks (162 measured human baselines up to 18.53 h; 66 estimated-duration tasks up to 30.00 h), all 23 official p50 figures reproduce within ≤0.18 minutes, while local measured support thins sharply at the top end.",
    lead: [
      ["Official Curve Reproducibility", "23 / 23 exact match", "Max |p50 diff| ≤ 0.18 min (0.017%) via 1/√N_fam MLE", "navy"],
      ["Benchmark Ceiling (228 Tasks)", "18.53 h measured / 30.0 h all", "Only 5 measured tasks ≥8 h (1 ≥16 h; 0 ≥24 h)", "amber"],
      ["Top Non-Preview (Opus 4.6, 11.98 h)", "9 measured / 40 in [½p50, 2p50]", "2 measured tasks >p50; 2p50 (23.96 h) > 18.53 h max", "crimson"],
      ["Strongest Counterexample (Sensitivity)", "Dropping estimates RAISES p50", "Measured-only fit is 1.11×–5.51× higher, not lower", "teal"]
    ],
    findH: "Core conclusion: Sparse direct measured support above 8 hours",
    findP: "Among 31 tasks ≥8 h, 26 rely on estimated human durations (10 with human log trials, including 3 with human passes; 16 with 0 trials) and only 5 have measured human baselines (max 18.53 h, Item 130). For Claude Opus 4.6 (p50 = 11.98 h = 718.8 min), only 2 measured tasks exceed p50 and 2×p50 (23.96 h) exceeds all measured baselines. For early preview Claude Mythos (p50 = 17.41 h = 1,044.8 min), [½p50, 2p50] holds just 2 measured tasks (1 above p50) and 2×p50 (34.83 h) exceeds the entire 30.00 h benchmark.",
    cntH: "Strongest counterexample: Estimated tasks pull official p50 DOWN, not up",
    cntP: "Thin measured support does NOT mean official horizons are inflated or misfit. Within every ≥1 h slice, estimated-duration tasks have LOWER AI pass rates than measured-baseline tasks of similar duration (e.g., at 8–16 h, Opus 4.6 passes 58.3% of measured tasks vs. 47.7% of estimated tasks). In a separate sensitivity refit on the 162 measured tasks alone (never replacing official p50), p50 rises for ALL 23 systems — jumping from 11.98 h to 48.57 h for Opus 4.6 into pure curve extrapolation beyond 18.53 h.",
    lblFilter: "Filter systems (23 total)",
    lblBand: "Neighborhood band",
    lblSliceMode: "Fixed hour-slice mode (1, 4, 8, 16, 24 h)",
    lblSliceBase: "Slice denominator view",
    fOpts: {
      all: "All 23 systems (2023-03 to 2026-04)",
      no_preview: "Exclude preview systems (21 systems: drops M07 & M23)",
      post2025: "2025–2026 systems only (14 systems, M10–M23)",
      p50_ge_6h: "Systems with official p50 ≥ 5.5 h (6 systems, M18–M23)"
    },
    bOpts: {
      "2x": "Primary [½·p50, 2·p50] around official p50",
      "1_5x": "Narrow [⅔·p50, 1.5·p50] around official p50",
      "3x": "Wide [⅓·p50, 3·p50] around official p50",
      "p80": "80% horizon control [½·p80, 2·p80]"
    },
    smOpts: {
      disjoint: "Disjoint brackets: <1h, 1–4h, 4–8h, 8–16h, 16–24h, ≥24h",
      cumulative: "Cumulative thresholds: ≥1h, ≥4h, ≥8h, ≥16h, ≥24h"
    },
    sbOpts: {
      both: "Show All-task pass% + Measured-baseline count",
      baseline: "Measured-baseline tasks only (162 tasks; ≥24h = NA)",
      all: "All tasks (228 tasks: measured + estimated)"
    },
    v1Title: "Local task support inside the selected horizon neighborhood",
    v1Sub: "Measured human-baseline tasks vs. estimated-duration tasks inside each system's local band.",
    legBase: "Measured baseline tasks (all have human passes)",
    legEst: "Estimated-duration tasks",
    v2Title: "Official p50 vs. leave-one-family-out range & measured-only sensitivity model",
    v2Sub: "Log2 scale (reference lines: 18.53 h max measured baseline; 30.00 h max all tasks). Sensitivity model never replaces official p50.",
    legOff: "Official p50 (with 79-family LOFO range)",
    legSens: "Separate measured-only sensitivity model (162 tasks)",
    tb1Title: "1. Per-system neighborhood audit around official p50 (1 row per system)",
    tb1Sub: "Note: Every measured-baseline task in this extract also has ≥1 human pass (162/162), so 'Measured' and 'Measured + Human Pass' coincide; 26 of 66 estimated tasks also have human trial logs.",
    tb1Cols: ["ID", "System (Date)", "Official p50", "Band [Lo, Hi]", "Band All (Fam)", "Band Measured / H+", "Band Est (w/ H-Log)", "Eff Wt%", "Left / Right (All)", "Above p50 (All / Meas)", "Above 2×p50 (All / Meas)", "Range Flag"],
    flagIn: "Within measured ≤18.53h",
    flag2xBase: "2×p50 > 18.53h meas max",
    flag2xAll: "2×p50 > 30.0h all max",
    tb2Title: "2. Fixed 1, 4, 8, 16, 24-hour duration slices by system",
    tb2Sub: "Weighted pass rate (%), task base (n), and distinct families (F). Zero-task slices (such as ≥24 h on measured baselines, n=0) are explicitly marked NA (indeterminate).",
    tb3Title: "3. Official curve verification & separate sensitivity models (never replacing official p50)",
    tb3Sub: "Compares official agents.csv values against full-sample MLE reconstruction, full-sample leave-one-family-out (LOFO) bounds, and separate refits on 162 measured tasks / 165 human-solved tasks.",
    tb3Cols: ["ID", "System", "Official Score / Recon", "Official p50", "Full MLE Recon", "Full 79-Fam LOFO [Min, Max]", "Separate Measured-Only (162)", "Measured / Official", "Human-Solved (165)"],
    tb4Title: "4. Complete anonymous inventory of high-end tasks ≥ 8 hours (31 tasks)",
    tb4Sub: "Distinguishes measured human baselines (5), estimated duration with human passes (3), estimated duration with 0-pass human trials (7), and estimated duration with 0 human trials (16).",
    tb4Cols: ["Anon Item", "Family", "Suite", "Timing Type", "Human Evidence Category", "Ref Duration", "Human Pos/Trials", "M18 GPT-5.2", "M19 Opus 4.6", "M21 Gemini 3.1", "M23 Mythos (Prev)"],
    catMap: {
      measured_baseline_with_human_pass: "Measured baseline + human pass",
      estimate_with_human_pass: "Estimate + human pass logged",
      estimate_with_human_trials_0_pass: "Estimate + human trials (0 pass)",
      estimate_no_human_trials: "Estimate + 0 human trials"
    },
    notesTitle: "Key distinctions, verification scope, and reporting boundaries",
    notes: [
      "What 'time horizon' means: p50 (and p80) is the human reference task duration at which a system's family-weighted logistic curve predicts a 50% (or 80%) pass probability. It is NOT continuous autonomous runtime, nor a guarantee of 50% success on arbitrary real-world work of that length.",
      "Three distinct human-data concepts: (1) Measured reference timing ('baseline', 162 tasks, 0.02 min to 1,111.89 min = 18.53 h — all 162 have ≥1 human pass in people.csv); (2) Estimated reference duration ('estimate', 66 tasks, 1.0 min to 1,800.0 min = 30.00 h — NOT all lack human trials: 26 have human trial logs in people.csv, including 3 RE-Bench 8 h tasks [Items 5, 6, 7] with human passes and 23 tasks where 1–8 human trials scored 0 passes, while 40 have 0 human trials); (3) Human ever passed ('positives > 0', 165 tasks = 162 baseline + 3 estimate).",
      "Exact full-sample reconstruction vs. separate sensitivity refit: Using family weight 1/√N_fam (rounded to 3 decimals in results.csv) and logistic regression on log2(minutes), full-sample MLE reproduces every official score to 6 decimals, slope/intercept within ≤0.001, and p50 within ≤0.18 min across all 23 systems (note: agents.csv 'crosscheck' is 0 for the 3 newest 2026 rows M21–M23, even though all 228 task rows are present and match MLE). Dropping the 66 estimated tasks changes both sample size and difficulty mix, so it is reported strictly as a separate sensitivity model.",
      "Absence of direct observation vs. fitting error: Zero measured tasks ≥24 h (and only 1 measured task ≥16 h, Item 130 at 18.53 h) means direct empirical pass rates on measured human baselines ≥24 h are indeterminate (NA). That reflects sparse top-end benchmark coverage — NOT data fabrication or arithmetic error in METR's curve fit. Conversely, keeping the harder estimated-duration tasks in the official fit stabilizes the upper tail (79-family LOFO shifts Opus 4.6 p50 by at most -14% / +18%, vs. wild 27 h–270 h extrapolation swings when fitting on 162 measured tasks alone).",
      "Preview & suite caveats: M23 (Claude Mythos Preview early, p50 = 17.41 h) and M07 (o1-preview, p50 = 20.3 min) are preview releases; excluding previews leaves M19 (Claude Opus 4.6, p50 = 11.98 h) as the highest released p50. All 228 task prompts remain strictly anonymized."
    ],
    footer: `Public entry points: <a href="https://metr.org/time-horizons/" target="_blank" rel="noopener">METR Time Horizons</a> and <a href="https://metr.org/assets/task_results_1_1.yaml" target="_blank" rel="noopener">task_results_1_1.yaml</a> (audited offline from <code>agents.csv</code>, <code>results.csv</code>, <code>people.csv</code>, <code>sources.csv</code>).`
  },
  zh: {
    langBtn: "English",
    unitHr: "切换单位：分钟 (min)",
    unitMin: "切换单位：小时 (h)",
    kicker: "METR Time Horizons 1.1 离线核查 · 23 个系统 (2023.03–2026.04) · 228 道匿名题 (79 个任务族)",
    title: "官方 50% 时间跨度可由公开计数精确复现，但超 8 小时跨度的直接实测基数极薄，主要依赖人工估时题锚定上尾",
    deck: "50% 时间跨度（p50，原表单位为人类参考分钟/折算小时）是按任务族加权拟合的通过率曲线达到 50% 处的人类参考时长，并非机器连续自主运行时间。在全部 228 题（162 道人类实测计时题上限 18.53 小时；66 道人工估时题上限 30.00 小时）上，23 个系统的官方 p50 均可精确重建（误差 ≤0.18 分钟），但高端邻域内的实测基数急剧收缩。",
    lead: [
      ["官方拟合曲线可复现性", "23 / 23 精确吻合", "按 1/√N_fam 拟合 p50 最大偏差 ≤0.18 分钟 (0.017%)", "navy"],
      ["题库参考时长天花板 (228题)", "实测 18.53h / 全题 30.0h", "≥8h 实测题仅 5 道（≥16h 仅 1 道；≥24h 为 0 道）", "amber"],
      ["最高正式版 (Opus 4.6, 11.98h)", "[½p50, 2p50] 含 9 实测 / 40 全题", ">p50 实测仅 2 题；2p50 (23.96h) 超出实测上限", "crimson"],
      ["最强反例（移去估时题敏感性）", "删去估时题反而大幅抬高 p50", "仅用 162 实测题重拟合为官方 1.11×–5.51×，而非缩水", "teal"]
    ],
    findH: "核心发现：8 小时以上的直接实测支撑高度稀疏",
    findP: "在 ≥8 小时的 31 道题中，26 道依赖人工估时（其中 10 道有人类尝试日志、含 3 道有人类通过；16 道为 0 人类尝试），仅 5 道有实测人类基线（最长 18.53 小时，题 130）。对正式版最高的 Claude Opus 4.6（p50 = 11.98 小时 = 718.8 分钟），高于 p50 的实测题仅 2 道，且 2×p50（23.96 小时）已超出全部实测题范围；对早期预览版 Claude Mythos（p50 = 17.41 小时 = 1,044.8 分钟），[½p50, 2p50] 内仅 2 道实测题（>p50 仅 1 道），2×p50（34.83 小时）已超出全题库 30 小时上限。",
    cntH: "最强反例：人工估时题压低并锚定了 p50，而非虚增官方数字",
    cntP: "直接实测支撑薄弱绝不等于“官方拟合有误或虚高”。在每一个 ≥1 小时的同时长区间内，人工估时题的 AI 通过率均显著低于同时长实测题（例如 8–16 小时段 Opus 4.6 在实测题通过率 58.3%，而在估时题仅 47.7%）。若单列仅用 162 道实测题的独立敏感性模型（严禁替代官方值），全部 23 个系统的拟合 p50 反而一致升高——Opus 4.6 会从 11.98 小时外推飙升至 48.57 小时。",
    lblFilter: "筛选系统范围（共 23 个）",
    lblBand: "邻域范围口径",
    lblSliceMode: "固定小时切片模式（1, 4, 8, 16, 24 小时）",
    lblSliceBase: "切片展示口径",
    fOpts: {
      all: "全部 23 个系统（2023-03 至 2026-04）",
      no_preview: "剔除预览系统（保留 21 个：剔除 M07 与 M23）",
      post2025: "仅看 2025–2026 发布系统（14 个，M10–M23）",
      p50_ge_6h: "官方 p50 ≥ 5.5 小时的长跨度系统（6 个，M18–M23）"
    },
    bOpts: {
      "2x": "主检验邻域：官方 p50 的 [½·p50, 2·p50]",
      "1_5x": "窄邻域对照：官方 p50 的 [⅔·p50, 1.5·p50]",
      "3x": "宽邻域对照：官方 p50 的 [⅓·p50, 3·p50]",
      "p80": "80% 时间跨度对照：[½·p80, 2·p80]"
    },
    smOpts: {
      disjoint: "分段区间：<1h, 1–4h, 4–8h, 8–16h, 16–24h, ≥24h",
      cumulative: "累计阈值：≥1h, ≥4h, ≥8h, ≥16h, ≥24h"
    },
    sbOpts: {
      both: "同时显示：全题加权通过率 + 实测题基数",
      baseline: "仅看实测计时题（162 题；≥24h 因 0 题标为 NA）",
      all: "全部题目（228 题：实测 + 人工估时）"
    },
    v1Title: "各系统选定邻域内的直接题目支撑结构",
    v1Sub: "对比每个系统邻域内的实测计时题（均有人类通过记录）与人工估时题数量。",
    legBase: "实测计时题（baseline，全部有人类通过）",
    legEst: "人工估时题（estimate）",
    v2Title: "官方 p50、按任务族留一范围与“仅实测题”独立敏感性模型对照",
    v2Sub: "对数坐标（竖线标出实测上限 18.53 小时与全题上限 30.00 小时；对照模型严禁替代官方 p50）。",
    legOff: "官方公布 p50（含 79 族留一 LOFO 波动区间）",
    legSens: "独立敏感性模型：仅 162 道实测题重拟合",
    tb1Title: "1. 各系统官方 p50 邻域直接观察支持核查表（每系统一行）",
    tb1Sub: "注：本数据中全部 162 道实测计时题（baseline）均有人类成功记录（162/162），故“实测题”与“实测且人类曾通过题”数量一致；66 道人工估时题中亦有 26 道含人类尝试日志。",
    tb1Cols: ["编号", "系统（发布日）", "官方 p50", "邻域 [下界, 上界]", "邻域全题(族)", "邻域实测 / 人类通过", "邻域估时(含人类日志)", "有效权重%", "左半 / 右半(全题)", ">p50 (全题 / 实测)", ">2p50 (全题 / 实测)", "范围标记"],
    flagIn: "位于实测范围 ≤18.53h 内",
    flag2xBase: "2×p50 超出实测上限 18.53h",
    flag2xAll: "2×p50 超出全题上限 30.0h",
    tb2Title: "2. 固定 1、4、8、16、24 小时时长切片通过率与有效基数表",
    tb2Sub: "展示加权通过率（%）、题目基数（n）与有效任务族数（F）。当切片内样本为 0（如 ≥24h 实测题 n=0）时明确记为 NA（不可判）。",
    tb3Title: "3. 全样本官方口径重建核验与独立敏感性模型对照表（严禁替代官方值）",
    tb3Sub: "先验证公开权重与计数能否精确重建全样本官方参数，再单列全样本 79 族留一（LOFO）区间与仅实测题（162 题）/ 人类曾通过题（165 题）独立对照模型。",
    tb3Cols: ["编号", "系统", "官方总分 / 重建分", "官方 p50", "全样本重建 p50", "全样本 79 族留一 [最小, 最大]", "独立对照：仅实测题(162)", "仅实测 / 官方比", "人类曾通过题(165)"],
    tb4Title: "4. 8 小时及以上超长匿名题目完整清单（共 31 题）",
    tb4Sub: "严格区分四类人类证据：实测计时且人类通过（5 题）、人工估时且人类通过（3 题）、人工估时有人类尝试但 0 通过（7 题）、人工估时且 0 人类尝试（16 题）。",
    tb4Cols: ["匿名题号", "任务族", "来源集", "计时标签", "人类证据细分", "参考时长", "人类成功/尝试", "M18 GPT-5.2", "M19 Opus 4.6", "M21 Gemini 3.1", "M23 Mythos(预览)"],
    catMap: {
      measured_baseline_with_human_pass: "实测计时 + 人类曾通过",
      estimate_with_human_pass: "人工估时 + 人类曾通过",
      estimate_with_human_trials_0_pass: "人工估时 + 人类尝试0通过",
      estimate_no_human_trials: "人工估时 + 无人类尝试日志"
    },
    notesTitle: "关键概念区分、版本核查与报道边界",
    notes: [
      "“50% 时间跨度”的真实含义：p50（及 p80）是按人类参考时长对任务做加权 Logistic 拟合后，预计通过率达到 50%（或 80%）处对应的人类参考时长，绝不是 AI 连续自主运行的机器时钟时间，也不代表现实工作中任意同长任务都有一半成功率。",
      "严格区分三组不同概念：（1）参考时间来自实测（baseline，162 题，时长 0.02 分钟至 1,111.89 分钟 = 18.53 小时；people.csv 中这 162 题全部有 ≥1 次人类通过）；（2）参考时间为人工估时（estimate，66 题，时长 1.0 分钟至 1,800.0 分钟 = 30.00 小时——切勿把估时题全部说成没有人类尝试：其中 26 题有人类尝试日志，含 3 道 RE-Bench 8 小时题 [题 5、6、7] 有人类通过、23 道题有 1–8 次人类尝试但 0 通过，其余 40 道为 0 人类尝试）；（3）人类记录有过通过（positives > 0，共 165 题 = 162 实测 + 3 估时）。",
      "全样本精确重建 vs. 独立敏感性模型：按任务族权重 1/√N_fam（results.csv 中四舍五入至 3 位小数）对 log2(minutes) 做加权 Logistic 极大似然拟合，可精确复现全部 23 个系统的官方 score（6 位小数一致）、slope/intercept（偏差 ≤0.001）与 p50（偏差 ≤0.18 分钟）。注：agents.csv 中最新 3 个 2026 系统（M21–M23）的 crosscheck 字段记为 0，但 results.csv 中实际完整包含其 228 题记录且与官方系数完全吻合。移去 66 道估时题会同时改变样本容量与难度分布，故必须作为独立敏感性模型单列。",
      "区分“缺乏直接经验支撑”与“拟合计算有误”：≥24 小时实测题为 0 道（≥16 小时实测题仅 1 道，即 18.53 小时的题 130），意味着无法在 ≥24 小时实测人类基线上直接做非参数经验比较（表中明确标 NA）；这是超长端题库样本稀疏所致，绝非数据造假或官方拟合算错。相反，由于较难的人工估时题集中在长时长端，保留它们使全样本拟合在按族留一（LOFO）下保持稳定（Opus 4.6 仅波动 -14% 至 +18%），而删去它们后仅靠 162 道高通过率实测题会使曲线外推至 48.6 小时（LOFO 波动达 27.4 至 269.8 小时）。",
      "预览系统与匿名边界：M23（Claude Mythos Preview early，p50 = 17.41 小时）与 M07（o1-preview）属预览系统；剔除预览系统后正式发布系统的最高 p50 为 M19 Claude Opus 4.6（11.98 小时）。全部题目严格保留匿名题号，未还原任何题面。"
    ],
    footer: `公开数据入口：<a href="https://metr.org/time-horizons/" target="_blank" rel="noopener">METR Time Horizons</a> 与 <a href="https://metr.org/assets/task_results_1_1.yaml" target="_blank" rel="noopener">task_results_1_1.yaml</a>（完全基于本地 <code>agents.csv</code>、<code>results.csv</code>、<code>people.csv</code>、<code>sources.csv</code> 离线核查）。`
  }
};

let state = {
  lang: (location.hash === "#zh") ? "zh" : "en",
  unit: "hr",
  filter: "all",
  band: "2x",
  sliceMode: "disjoint",
  sliceBase: "both"
};

const $ = (id) => document.getElementById(id);

function fmtDur(minVal) {
  const m = Number(minVal);
  if (state.unit === "min") {
    return m >= 100 ? `${m.toFixed(1)} min` : `${m.toFixed(2)} min`;
  }
  const h = m / 60.0;
  if (h < 0.2) return `${(m).toFixed(1)}m (${h.toFixed(2)}h)`;
  return `${h.toFixed(2)} h`;
}

function filteredModels() {
  return DATA.nb.filter(r => {
    const m = Number(r.model);
    if (state.filter === "no_preview" && r.is_preview === "YES") return false;
    if (state.filter === "post2025" && m < 10) return false;
    if (state.filter === "p50_ge_6h" && Number(r.official_p50_min) < 330.0) return false;
    return true;
  });
}

function populateControls() {
  const t = I18N[state.lang];
  for (const [k, v] of Object.entries(t.fOpts)) document.querySelector(`#sel-filter option[value="${k}"]`).textContent = v;
  for (const [k, v] of Object.entries(t.bOpts)) document.querySelector(`#sel-band option[value="${k}"]`).textContent = v;
  for (const [k, v] of Object.entries(t.smOpts)) document.querySelector(`#sel-slice-mode option[value="${k}"]`).textContent = v;
  for (const [k, v] of Object.entries(t.sbOpts)) document.querySelector(`#sel-slice-base option[value="${k}"]`).textContent = v;
}

function drawSupportChart(rows, t) {
  const svg = $("svg-support");
  const W = 500, H = 320, ml = 138, mr = 36, mt = 14, mb = 26;
  const pw = W - ml - mr, ph = H - mt - mb;
  const items = rows.map(r => {
    let allN = Number(r.nb_all_items), baseN = Number(r.nb_baseline_items);
    if (state.band === "1_5x") { allN = Number(r.narrow_1_5x_all); baseN = Number(r.narrow_1_5x_baseline); }
    else if (state.band === "3x") { allN = Number(r.wide_3x_all); baseN = Number(r.wide_3x_baseline); }
    else if (state.band === "p80") { allN = Number(r.p80_2x_all); baseN = Number(r.p80_2x_baseline); }
    return { id: `M${String(r.model).padStart(2,"0")}`, name: r.name.replace(" (Inspect)",""), baseN, estN: Math.max(0, allN - baseN), allN };
  });
  const maxN = Math.max(20, ...items.map(x => x.allN)) * 1.12;
  const xOf = (v) => ml + (v / maxN) * pw;

  let out = "";
  for (let g = 0; g <= 4; g++) {
    const val = Math.round((g / 4) * maxN);
    const xx = xOf(val);
    out += `<line x1="${xx.toFixed(1)}" y1="${mt}" x2="${xx.toFixed(1)}" y2="${H-mb}" stroke="#e6dfd3"></line>`;
    out += `<text x="${xx.toFixed(1)}" y="${H-8}" text-anchor="middle" font-size="9.5" fill="#58636e">${val}</text>`;
  }
  const bhBand = ph / Math.max(1, items.length);
  items.forEach((it, idx) => {
    const cy = mt + idx * bhBand + bhBand * 0.5;
    const bh = Math.min(13, bhBand * 0.72);
    const shortLbl = `${it.id} ${it.name}`.slice(0, 21);
    out += `<text x="${ml-6}" y="${(cy+3.2).toFixed(1)}" text-anchor="end" font-size="9.2" fill="#162028">${shortLbl}</text>`;
    const wB = xOf(it.baseN) - ml;
    const wE = xOf(it.baseN + it.estN) - xOf(it.baseN);
    if (wB > 0) out += `<rect x="${ml}" y="${(cy-bh/2).toFixed(1)}" width="${wB.toFixed(1)}" height="${bh.toFixed(1)}" fill="#0f766e" rx="1.5"></rect>`;
    if (wE > 0) out += `<rect x="${(ml+wB).toFixed(1)}" y="${(cy-bh/2).toFixed(1)}" width="${wE.toFixed(1)}" height="${bh.toFixed(1)}" fill="#d97706" opacity="0.82" rx="1.5"></rect>`;
    out += `<text x="${(ml+wB+wE+4).toFixed(1)}" y="${(cy+3.2).toFixed(1)}" font-size="8.8" fill="#162028">${it.baseN}/${it.allN}</text>`;
  });
  svg.innerHTML = out;
  $("leg-support").innerHTML =
    `<span class="leg"><span class="sw" style="background:#0f766e"></span>${t.legBase}</span>` +
    `<span class="leg"><span class="sw" style="background:#d97706"></span>${t.legEst}</span>`;
}

function drawSensChart(rows, t) {
  const svg = $("svg-sens");
  const W = 500, H = 320, ml = 138, mr = 24, mt = 14, mb = 26;
  const pw = W - ml - mr, ph = H - mt - mb;
  const seMap = {};
  for (const r of DATA.se) seMap[r.model] = r;

  const minLog = Math.log2(2.0), maxLog = Math.log2(7000.0);
  const xOf = (m) => ml + ((Math.log2(Math.max(2.0, m)) - minLog) / (maxLog - minLog)) * pw;

  let out = "";
  for (const [mTick, lbl] of [[4,"4m"],[15,"15m"],[60,"1h"],[240,"4h"],[960,"16h"],[3840,"64h"]]) {
    const xx = xOf(mTick);
    out += `<line x1="${xx.toFixed(1)}" y1="${mt}" x2="${xx.toFixed(1)}" y2="${H-mb}" stroke="#e6dfd3"></line>`;
    out += `<text x="${xx.toFixed(1)}" y="${H-8}" text-anchor="middle" font-size="9.2" fill="#58636e">${lbl}</text>`;
  }
  // Vertical ceilings: 1111.887m (18.53h measured max) and 1800m (30h all max)
  const xBaseMax = xOf(1111.887), xAllMax = xOf(1800.0);
  out += `<line x1="${xBaseMax.toFixed(1)}" y1="${mt}" x2="${xBaseMax.toFixed(1)}" y2="${H-mb}" stroke="#0f766e" stroke-dasharray="4,3" stroke-width="1.3"></line>`;
  out += `<line x1="${xAllMax.toFixed(1)}" y1="${mt}" x2="${xAllMax.toFixed(1)}" y2="${H-mb}" stroke="#9f1239" stroke-dasharray="4,3" stroke-width="1.3"></line>`;

  const bhBand = ph / Math.max(1, rows.length);
  rows.forEach((r, idx) => {
    const s = seMap[r.model];
    const cy = mt + idx * bhBand + bhBand * 0.5;
    const shortLbl = `M${String(r.model).padStart(2,"0")} ${r.name.replace(" (Inspect)","")}`.slice(0, 21);
    out += `<text x="${ml-6}" y="${(cy+3.2).toFixed(1)}" text-anchor="end" font-size="9.2" fill="#162028">${shortLbl}</text>`;
    const off = Number(s.official_p50_min);
    const lmin = Number(s.lofo_min_p50_min), lmax = Number(s.lofo_max_p50_min);
    const bsens = Number(s.sens_baseline_rewt_p50_min);
    out += `<line x1="${xOf(lmin).toFixed(1)}" y1="${cy.toFixed(1)}" x2="${xOf(lmax).toFixed(1)}" y2="${cy.toFixed(1)}" stroke="#1e3a8a" stroke-width="2.2"></line>`;
    out += `<circle cx="${xOf(off).toFixed(1)}" cy="${cy.toFixed(1)}" r="3.4" fill="#1e3a8a"></circle>`;
    out += `<circle cx="${xOf(bsens).toFixed(1)}" cy="${cy.toFixed(1)}" r="3.1" fill="#fff" stroke="#9f1239" stroke-width="1.8"></circle>`;
  });
  svg.innerHTML = out;
  $("leg-sens").innerHTML =
    `<span class="leg"><span class="sw" style="background:#1e3a8a"></span>${t.legOff}</span>` +
    `<span class="leg"><span class="sw" style="border:2px solid #9f1239;background:#fff"></span>${t.legSens}</span>`;
}

function render() {
  const t = I18N[state.lang];
  document.documentElement.lang = state.lang;
  $("btn-lang").textContent = t.langBtn;
  $("btn-unit").textContent = state.unit === "hr" ? t.unitHr : t.unitMin;
  $("t-kicker").textContent = t.kicker;
  $("t-title").textContent = t.title;
  $("t-deck").textContent = t.deck;
  $("lead-strip").innerHTML = t.lead.map(x =>
    `<div class="lm"><p class="lm-k">${x[0]}</p><p class="lm-v ${x[3]}">${x[1]}</p><p class="lm-s">${x[2]}</p></div>`
  ).join("");
  $("c-find-h").textContent = t.findH; $("c-find-p").textContent = t.findP;
  $("c-cnt-h").textContent = t.cntH; $("c-cnt-p").textContent = t.cntP;

  $("lbl-filter").textContent = t.lblFilter;
  $("lbl-band").textContent = t.lblBand;
  $("lbl-slice-mode").textContent = t.lblSliceMode;
  $("lbl-slice-base").textContent = t.lblSliceBase;

  const rows = filteredModels();
  $("v1-title").textContent = t.v1Title; $("v1-sub").textContent = t.v1Sub;
  $("v2-title").textContent = t.v2Title; $("v2-sub").textContent = t.v2Sub;
  drawSupportChart(rows, t);
  drawSensChart(rows, t);

  // Table 1: Neighborhood
  $("tb1-title").textContent = t.tb1Title;
  $("tb1-sub").textContent = t.tb1Sub;
  $("tb1-head").innerHTML = `<tr>${t.tb1Cols.map(c => `<th>${c}</th>`).join("")}</tr>`;
  $("tb1-body").innerHTML = rows.map(r => {
    const p50 = Number(r.official_p50_min);
    let lo = Number(r.band_lo_min), hi = Number(r.band_hi_min);
    let nAll = `${r.nb_all_items} (${r.nb_all_families}F)`;
    let nBase = `${r.nb_baseline_items} / ${r.nb_baseline_human_pos_items}`;
    let nEst = `${r.nb_estimate_items} (${r.nb_estimate_with_human_trials})`;
    if (state.band === "1_5x") {
      lo = p50 / 1.5; hi = p50 * 1.5;
      nAll = `${r.narrow_1_5x_all}`; nBase = `${r.narrow_1_5x_baseline} / ${r.narrow_1_5x_baseline}`; nEst = `${r.narrow_1_5x_all - r.narrow_1_5x_baseline}`;
    } else if (state.band === "3x") {
      lo = p50 / 3.0; hi = p50 * 3.0;
      nAll = `${r.wide_3x_all}`; nBase = `${r.wide_3x_baseline} / ${r.wide_3x_baseline}`; nEst = `${r.wide_3x_all - r.wide_3x_baseline}`;
    } else if (state.band === "p80") {
      const p80 = Number(r.official_p80_min);
      lo = p80 * 0.5; hi = p80 * 2.0;
      nAll = `${r.p80_2x_all}`; nBase = `${r.p80_2x_baseline} / ${r.p80_2x_baseline}`; nEst = `${r.p80_2x_all - r.p80_2x_baseline}`;
    }
    let flagHtml = `<span class="pill teal">${t.flagIn}</span>`;
    if (r.band_2p50_exceeds_max_all_30h === "YES") flagHtml = `<span class="pill crimson">${t.flag2xAll}</span>`;
    else if (r.band_2p50_exceeds_max_baseline_18_53h === "YES") flagHtml = `<span class="pill amber">${t.flag2xBase}</span>`;

    return `<tr>
      <td>M${String(r.model).padStart(2,"0")}</td>
      <td>${r.name} <span style="color:#58636e">(${r.date})</span></td>
      <td><strong>${fmtDur(p50)}</strong></td>
      <td>[${fmtDur(lo)}, ${fmtDur(hi)}]</td>
      <td>${nAll}</td>
      <td>${nBase}</td>
      <td>${nEst}</td>
      <td>${r.nb_all_weight_share_pct}%</td>
      <td>${r.left_band_all} / ${r.right_band_all}</td>
      <td>${r.above_p50_all} / ${r.above_p50_baseline}</td>
      <td>${r.above_2p50_all} / ${r.above_2p50_baseline}</td>
      <td>${flagHtml}</td>
    </tr>`;
  }).join("");

  // Table 2: Fixed 1, 4, 8, 16, 24h slices
  $("tb2-title").textContent = t.tb2Title;
  $("tb2-sub").textContent = t.tb2Sub;
  const sliceIds = state.sliceMode === "disjoint"
    ? [["bracket_lt_1h","<1h"],["bracket_1_to_4h","1–4h"],["bracket_4_to_8h","4–8h"],["bracket_8_to_16h","8–16h"],["bracket_16_to_24h","16–24h"],["bracket_ge_24h","≥24h"]]
    : [["cum_ge_1h","≥1h"],["cum_ge_4h","≥4h"],["cum_ge_8h","≥8h"],["cum_ge_16h","≥16h"],["cum_ge_24h","≥24h"]];
  const slByModel = {};
  for (const r of DATA.sl) {
    if (!slByModel[r.model]) slByModel[r.model] = {};
    slByModel[r.model][r.slice_id] = r;
  }
  $("tb2-head").innerHTML = `<tr><th>ID</th><th>System</th><th>Official p50</th>${sliceIds.map(x => `<th>${x[1]}</th>`).join("")}</tr>`;
  $("tb2-body").innerHTML = rows.map(r => {
    const sm = slByModel[r.model];
    const cells = sliceIds.map(([sid]) => {
      const s = sm[sid];
      if (state.sliceBase === "baseline") {
        if (Number(s.baseline_items) === 0) return `<td><span class="pill slate">NA (n=0)</span></td>`;
        return `<td>${s.baseline_weighted_pass_pct}% <span style="color:#58636e">(n=${s.baseline_items}, ${s.baseline_families}F)</span></td>`;
      }
      if (state.sliceBase === "all") {
        if (Number(s.all_items) === 0) return `<td><span class="pill slate">NA (n=0)</span></td>`;
        return `<td>${s.all_weighted_pass_pct}% <span style="color:#58636e">(n=${s.all_items}, ${s.all_families}F)</span></td>`;
      }
      const bStr = Number(s.baseline_items) === 0 ? "meas=0:NA" : `meas=${s.baseline_items}(${s.baseline_weighted_pass_pct}%)`;
      return `<td><strong>${s.all_weighted_pass_pct}%</strong> <span style="color:#58636e">[n=${s.all_items},${s.all_families}F | ${bStr}]</span></td>`;
    }).join("");
    return `<tr><td>M${String(r.model).padStart(2,"0")}</td><td>${r.name}</td><td>${fmtDur(r.official_p50_min)}</td>${cells}</tr>`;
  }).join("");

  // Table 3: Reconstruction & Sensitivity
  const seMap = {};
  for (const s of DATA.se) seMap[s.model] = s;
  $("tb3-title").textContent = t.tb3Title;
  $("tb3-sub").textContent = t.tb3Sub;
  $("tb3-head").innerHTML = `<tr>${t.tb3Cols.map(c => `<th>${c}</th>`).join("")}</tr>`;
  $("tb3-body").innerHTML = rows.map(r => {
    const s = seMap[r.model];
    const exFlag = s.sens_baseline_rewt_exceeds_max_base === "YES" ? ` <span class="pill crimson">>18.53h</span>` : "";
    return `<tr>
      <td>M${String(s.model).padStart(2,"0")}</td>
      <td>${s.name}</td>
      <td>${Number(s.official_score).toFixed(4)} / ${Number(s.reconstructed_score).toFixed(4)}</td>
      <td><strong>${fmtDur(s.official_p50_min)}</strong></td>
      <td>${fmtDur(s.reconstructed_p50_min)}</td>
      <td>[${fmtDur(s.lofo_min_p50_min)}, ${fmtDur(s.lofo_max_p50_min)}]</td>
      <td>${fmtDur(s.sens_baseline_rewt_p50_min)}${exFlag}</td>
      <td>${Number(s.sens_baseline_rewt_ratio).toFixed(2)}×</td>
      <td>${fmtDur(s.sens_human_pos_165_p50_min)}</td>
    </tr>`;
  }).join("");

  // Table 4: High-end items >= 8h
  $("tb4-title").textContent = t.tb4Title;
  $("tb4-sub").textContent = t.tb4Sub;
  $("tb4-head").innerHTML = `<tr>${t.tb4Cols.map(c => `<th>${c}</th>`).join("")}</tr>`;
  $("tb4-body").innerHTML = DATA.hi.map(r => {
    const pillCls = r.timing === "baseline" ? "teal" : (Number(r.human_positives) > 0 ? "navy" : (Number(r.human_trials) > 0 ? "amber" : "slate"));
    return `<tr>
      <td>Item ${r.item}</td>
      <td>F${r.family}</td>
      <td>${r.source}</td>
      <td>${r.timing}</td>
      <td><span class="pill ${pillCls}">${t.catMap[r.evidence_category]}</span></td>
      <td>${fmtDur(r.minutes)}</td>
      <td>${r.human_positives} / ${r.human_trials}</td>
      <td>${r.pass_M18_gpt5_2}%</td>
      <td>${r.pass_M19_opus4_6}%</td>
      <td>${r.pass_M21_gemini3_1}%</td>
      <td>${r.pass_M23_mythos_prev}%</td>
    </tr>`;
  }).join("");

  $("notes-title").textContent = t.notesTitle;
  $("notes-list").innerHTML = t.notes.map(n => `<li>${n}</li>`).join("");
  $("t-footer").innerHTML = t.footer;
}

$("btn-lang").addEventListener("click", () => {
  state.lang = state.lang === "en" ? "zh" : "en";
  history.replaceState(null, "", state.lang === "zh" ? "#zh" : "#en");
  populateControls();
  render();
});
$("btn-unit").addEventListener("click", () => {
  state.unit = state.unit === "hr" ? "min" : "hr";
  render();
});
$("sel-filter").addEventListener("change", e => { state.filter = e.target.value; render(); });
$("sel-band").addEventListener("change", e => { state.band = e.target.value; render(); });
$("sel-slice-mode").addEventListener("change", e => { state.sliceMode = e.target.value; render(); });
$("sel-slice-base").addEventListener("change", e => { state.sliceBase = e.target.value; render(); });
window.addEventListener("hashchange", () => {
  state.lang = (location.hash === "#zh") ? "zh" : "en";
  populateControls();
  render();
});

populateControls();
render();
</script>
</body>
</html>
"""


def main():
    payload = build_payload()
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(payload, separators=(",", ":")))
    out = ROOT / "ClockCoverage.html"
    out.write_text(html, encoding="utf-8")
    print(f"Wrote ClockCoverage.html ({len(html.encode('utf-8')):,} bytes)")


if __name__ == "__main__":
    main()
