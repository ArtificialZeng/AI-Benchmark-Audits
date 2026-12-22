#!/usr/bin/env python3
"""Build standalone offline bilingual interactive NewGround.html.

Pure Python 3 standard library only. Reads strictly from the current directory:
  agents.csv, people.csv, results.csv, sources.csv
Preserves anonymous item IDs (1..228) and family IDs (1..79); never reconstructs prompts.
English default with instant Simplified Chinese toggle (#zh or language button).
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build_payload():
    agents = []
    with (ROOT / "agents.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            agents.append({
                "m": int(r["model"]),
                "n": r["name"],
                "d": r["date"],
                "k": r["key"],
                "y": int(r["date"][:4]),
            })
    agents.sort(key=lambda x: x["m"])

    people = {}
    with (ROOT / "people.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            people[int(r["item"])] = [int(r["trials"]), int(r["positives"])]

    items = {}
    cells = defaultdict(dict)
    with (ROOT / "results.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            it = int(r["item"])
            mid = int(r["model"])
            if it not in items:
                tr, pos = people[it]
                items[it] = {
                    "i": it,
                    "f": int(r["family"]),
                    "t": r["timing"],
                    "s": r["source"],
                    "min": round(float(r["minutes"]), 3),
                    "ht": tr,
                    "hp": pos,
                }
            cells[it][mid] = [int(r["wins"]), int(r["runs"])]

    item_list = []
    for it in sorted(items.keys()):
        obj = items[it]
        # Store compact array of [model, wins, runs]
        obj["c"] = [[m, cells[it][m][0], cells[it][m][1]] for m in sorted(cells[it].keys())]
        item_list.append(obj)

    return {"agents": agents, "items": item_list}


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NewGround — Breakthroughs vs. Reliability in AI Benchmark Gains</title>
<style>
:root{
  --paper:#f8f6f1;--card:#ffffff;--ink:#172026;--muted:#58636e;
  --rule:#ded7ca;--navy:#1e3a8a;--teal:#0f766e;--amber:#b45309;
  --crimson:#9f1239;--slate:#475569;--navy-soft:#eef2ff;--teal-soft:#ecfdf5;
  --amber-soft:#fef7e6;--crimson-soft:#fff1f3;--slate-soft:#f1f5f9;
  --serif:Georgia,"Iowan Old Style","Palatino Linotype","Songti SC","Noto Serif SC",serif;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.62 var(--sans);-webkit-font-smoothing:antialiased}
.wrap{max-width:1100px;margin:0 auto;padding:28px 20px 64px}
.masthead{border-bottom:2px solid var(--ink);padding-bottom:20px;margin-bottom:22px}
.masthead-top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:12px}
.kicker{font-size:0.78rem;letter-spacing:.11em;text-transform:uppercase;color:var(--navy);font-weight:700}
.top-actions{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
button,select{font:inherit;cursor:pointer;border:1px solid var(--rule);background:var(--card);color:var(--ink);border-radius:6px;padding:6px 11px;transition:background .15s,border-color .15s}
button:hover,select:hover{border-color:#8d8373}
button:focus-visible,select:focus-visible{outline:2px solid var(--navy);outline-offset:2px}
button.active{background:var(--ink);border-color:var(--ink);color:#fff;font-weight:600}
.masthead h1{font-family:var(--serif);margin:0 0 10px;font-size:clamp(1.7rem,3.4vw,2.55rem);line-height:1.15;letter-spacing:-0.02em;max-width:900px}
.deck{margin:0;color:var(--muted);font-size:1.02rem;max-width:860px;line-height:1.58}
.lead-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule);border-radius:8px;overflow:hidden;margin:20px 0 16px}
.lm{background:var(--card);padding:14px 16px}
.lm-k{font-size:0.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:.04em;margin:0 0 4px;font-weight:600}
.lm-v{font-family:var(--serif);font-size:1.4rem;font-weight:700;margin:0 0 3px;line-height:1.2}
.lm-v.navy{color:var(--navy)}.lm-v.teal{color:var(--teal)}.lm-v.amber{color:var(--amber)}.lm-v.crimson{color:var(--crimson)}
.lm-s{font-size:0.82rem;color:var(--muted);margin:0}
.caution{background:var(--amber-soft);border:1px solid #e7c888;border-left:4px solid var(--amber);border-radius:6px;padding:12px 16px;margin-bottom:20px;font-size:0.92rem}
.caution strong{color:#78350f}
.controls{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:14px 16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px 14px;margin-bottom:18px}
.ctrl{display:flex;flex-direction:column;gap:4px;font-size:0.79rem;color:var(--muted);font-weight:600}
.ctrl select{font-size:0.9rem;color:var(--ink);font-weight:500;width:100%}
.grid-2{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:16px;margin-bottom:20px}
.card{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:16px 18px}
.card h2{font-family:var(--serif);margin:0 0 4px;font-size:1.08rem}
.sub{margin:0 0 12px;font-size:0.83rem;color:var(--muted)}
svg.viz{width:100%;height:auto;display:block}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:0.81rem;color:var(--muted);margin-top:10px}
.leg{display:flex;align-items:center;gap:6px}
.sw{width:12px;height:12px;border-radius:3px;display:inline-block}
.table-card{background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:18px;margin-bottom:20px;overflow-x:auto}
.table-card h2{font-family:var(--serif);margin:0 0 6px;font-size:1.1rem}
table{width:100%;border-collapse:collapse;font-size:0.87rem}
th,td{padding:8px 9px;border-bottom:1px solid var(--rule);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}
th{color:var(--muted);font-weight:600;font-size:0.79rem;background:#f5f2eb}
tr.total-row td{font-weight:700;background:#faf8f3;border-top:2px solid var(--ink)}
.pill{display:inline-block;padding:2px 8px;border-radius:4px;font-size:0.78rem;font-weight:600}
.pill.navy{background:var(--navy-soft);color:var(--navy)}
.pill.teal{background:var(--teal-soft);color:var(--teal)}
.pill.amber{background:var(--amber-soft);color:var(--amber)}
.pill.slate{background:var(--slate-soft);color:var(--slate)}
.pill.crimson{background:var(--crimson-soft);color:var(--crimson)}
.notes{background:var(--card);border:1px solid var(--rule);border-top:3px solid var(--ink);border-radius:8px;padding:16px 20px;margin-bottom:18px;font-size:0.9rem}
.notes h2{font-family:var(--serif);margin:0 0 8px;font-size:1.06rem}
.notes ul{margin:0;padding-left:18px}
.notes li{margin-bottom:7px}
footer{font-size:0.82rem;color:var(--muted);border-top:1px solid var(--rule);padding-top:12px}
footer a{color:var(--navy)}
@media(max-width:680px){th,td{padding:6px 6px;font-size:0.79rem}}
</style>
</head>
<body>
<div class="wrap">
  <header class="masthead">
    <div class="masthead-top">
      <span class="kicker" id="t-kicker"></span>
      <div class="top-actions">
        <button id="btn-reset" type="button"></button>
        <button id="btn-lang" type="button">中文</button>
      </div>
    </div>
    <h1 id="t-title"></h1>
    <p class="deck" id="t-deck"></p>
    <div class="lead-strip" id="lead-strip"></div>
    <div class="caution" id="t-caution"></div>
  </header>

  <section class="controls" aria-label="Interactive specification controls">
    <label class="ctrl"><span id="lbl-k"></span>
      <select id="sel-k">
        <option value="1">pass@1 (k = 1, 228 items × 14 systems)</option>
        <option value="2">pass@2 (k = 2, 228 items × 14 systems)</option>
        <option value="4a">pass@4 (k = 4, 220 items × 14 systems)</option>
        <option value="4b">pass@4 (k = 4, 228 items × 11 systems)</option>
      </select>
    </label>
    <label class="ctrl"><span id="lbl-subset"></span>
      <select id="sel-subset">
        <option value="all"></option>
        <option value="human_solved"></option>
        <option value="baseline"></option>
        <option value="estimate"></option>
        <option value="human_zero"></option>
        <option value="human_untested"></option>
      </select>
    </label>
    <label class="ctrl"><span id="lbl-wt"></span>
      <select id="sel-wt">
        <option value="item"></option>
        <option value="family"></option>
      </select>
    </label>
    <label class="ctrl"><span id="lbl-thresh"></span>
      <select id="sel-thresh">
        <option value="strict"></option>
        <option value="weak"></option>
        <option value="pooled"></option>
        <option value="insample25"></option>
      </select>
    </label>
    <label class="ctrl"><span id="lbl-drop-sys"></span>
      <select id="sel-drop-sys"></select>
    </label>
    <label class="ctrl"><span id="lbl-drop-fam"></span>
      <select id="sel-drop-fam"></select>
    </label>
  </section>

  <section class="grid-2">
    <div class="card">
      <h2 id="c1-title"></h2>
      <p class="sub" id="c1-sub"></p>
      <svg id="svg-bars" class="viz" viewBox="0 0 480 260" role="img" aria-labelledby="c1-title"></svg>
      <div class="legend" id="leg-bars"></div>
    </div>
    <div class="card">
      <h2 id="c2-title"></h2>
      <p class="sub" id="c2-sub"></p>
      <svg id="svg-rates" class="viz" viewBox="0 0 480 260" role="img" aria-labelledby="c2-title"></svg>
      <div class="legend" id="leg-rates"></div>
    </div>
  </section>

  <section class="table-card">
    <h2 id="tbl1-title"></h2>
    <p class="sub" id="tbl1-sub"></p>
    <table>
      <thead id="tbl1-head"></thead>
      <tbody id="tbl1-body"></tbody>
    </table>
  </section>

  <section class="table-card">
    <h2 id="tbl2-title"></h2>
    <p class="sub" id="tbl2-sub"></p>
    <table>
      <thead id="tbl2-head"></thead>
      <tbody id="tbl2-body"></tbody>
    </table>
  </section>

  <section class="table-card">
    <h2 id="tbl3-title"></h2>
    <p class="sub" id="tbl3-sub"></p>
    <table>
      <thead id="tbl3-head"></thead>
      <tbody id="tbl3-body"></tbody>
    </table>
  </section>

  <section class="notes">
    <h2 id="notes-title"></h2>
    <ul id="notes-list"></ul>
  </section>

  <footer id="t-footer"></footer>
</div>

<script>
const PAYLOAD = __PAYLOAD_JSON__;

function comb(n, k) {
  if (k < 0 || k > n) return 0;
  if (k === 0 || k === n) return 1;
  let r = 1;
  for (let i = 1; i <= k; i++) r = r * (n - i + 1) / i;
  return r;
}
function passAtK(w, n, k) {
  if (n < k) return null;
  if (n - w < k) return 1.0;
  return 1.0 - comb(n - w, k) / comb(n, k);
}

const CELL_MAP = {};
for (const it of PAYLOAD.items) {
  const m = {};
  for (const [mid, w, n] of it.c) m[mid] = [w, n];
  CELL_MAP[it.i] = m;
}
const FAMILIES = Array.from(new Set(PAYLOAD.items.map(x => x.f))).sort((a,b) => a - b);

const I18N = {
  en: {
    langBtn: "中文",
    resetBtn: "Reset to primary spec",
    kicker: "METR Time Horizons 1.1 Public Counts · Out-of-Sample Cohort Decomposition",
    title: "Most 2025→2026 AI pass-rate gains came from tasks unsolved before 2025 — mostly by stabilizing 2025 breakthroughs rather than first-time 2026 solves",
    deck: "Using 9 pre-2025 systems solely to freeze historical task groups (avoiding regression-to-the-mean) and scoring on all 228 common tasks across 9 systems in 2025 vs. 5 systems in 2026, equal-system-weighted pass@1 rose +8.76 percentage points (75.49% → 84.25%). Pre-2025 zero-pass tasks contributed 53.5% (+4.68 pp) of the net gain, yet 87.4% of that slice (+4.09 pp) came from raising reliability on tasks already broken open in 2025, while first-time 2026 solves contributed +0.59 pp (+0.90 pp including partial-history tasks).",
    caution: "<strong>Editorial &amp; methodological caution:</strong> Do not frame 53.5% as \"brand-new 2026 discoveries,\" and do not extrapolate benchmark counts to workplace productivity, industry causality, or training dynamics. Across 228 tasks, 22 tasks had zero wins through end-2025: 9 recorded a first success in 2026 (only 2 in human-baselined tasks) and 13 remained at 0/228. Meanwhile, 22 tasks declined from 2025 to 2026 (-0.70 pp gross drag).",
    lead: [
      ["2025 → 2026 Net Gain (pass@1)", "+8.76 pp", "75.49% → 84.25% across 228 common tasks", "navy"],
      ["Pre-2025 Zero-Pass Group (40)", "+4.68 pp (53.5%)", "+4.09 pp 2025-active scaling + 0.59 pp 2026-first", "crimson"],
      ["Pre-2025 Occasional ≤1/2 (24)", "+1.72 pp (19.7%)", "Mean pass@1 rose 65.42% → 81.80%", "teal"],
      ["Zero Through End-2025 (Separate)", "9 / 22 solved in 2026", "13 items still 0 wins across all 23 systems", "amber"]
    ],
    lblK: "Attempt budget & common panel",
    lblSubset: "Task subset",
    lblWt: "Task weighting",
    lblThresh: "Historical grouping rule",
    lblDropSys: "Leave-one-system-out check",
    lblDropFam: "Leave-one-family-out check",
    kOpts: {
      "1": "pass@1 (primary: 228 tasks × 14 post-2024 systems)",
      "2": "pass@2 (228 tasks × 14 post-2024 systems)",
      "4a": "pass@4 Panel A (220 tasks with runs≥4 × 14 systems)",
      "4b": "pass@4 Panel B (all 228 tasks × 11 systems with runs≥4)"
    },
    subOpts: {
      all: "All common tasks (up to 228)",
      human_solved: "Human ever solved (positives > 0, 165 tasks)",
      baseline: "Measured human timing (baseline, 162 tasks)",
      estimate: "Estimated human duration (estimate, 66 tasks)",
      human_zero: "Human tested with 0 positives (23 tasks)",
      human_untested: "No human trials recorded (40 tasks)"
    },
    wtOpts: {
      item: "Equal weight per task (primary)",
      family: "Equal weight per task family (79 families)"
    },
    thOpts: {
      strict: "Pre-2025 strict >1/2 + partial history separate (primary)",
      weak: "Pre-2025 weak ≥1/2 (moves 14 exact-1/2 tasks to majority)",
      pooled: "Pool 18 partial-history tasks by observed pre-2025 max",
      insample25: "Biased control: group by 2025 scoring cohort itself"
    },
    keepAllSys: "Keep all systems (no exclusion)",
    keepAllFam: "Keep all 79 families (no exclusion)",
    grpNames: {
      zero_pass: "Pre-2025 Zero-Pass (0 wins)",
      occ_le_half: "Pre-2025 Occasional (0 < max ≤ 1/2)",
      occ_lt_half: "Pre-2025 Occasional (0 < max < 1/2)",
      maj_gt_half: "Pre-2025 Majority (≥1 system > 1/2)",
      maj_ge_half: "Pre-2025 At-Least-Half (≥1 system ≥ 1/2)",
      hist_partial: "Pre-2025 Partial Record (<9 systems)",
      zero_25: "[Biased] 2025 Zero-Pass (in-sample)",
      occ_le_half_25: "[Biased] 2025 Occasional (0 < max ≤ 1/2)",
      maj_gt_half_25: "[Biased] 2025 Majority (> 1/2)"
    },
    c1Title: "Contribution to 2025→2026 net pass-rate gain (pp)",
    c1Sub: "Stacked by tasks already active in 2025 vs. first-time 2026 successes, with negative-item drag shown.",
    legActive25: "Gain on tasks already >0 in 2025",
    legFirst26: "Gain from first-time 2026 successes (0 in 2025)",
    legNeg: "Gross negative drag (2026 < 2025 tasks)",
    c2Title: "Group mean expected pass rate: 2025 vs. 2026 (%)",
    c2Sub: "Within-group average across systems under the selected budget and filters.",
    leg25: "2025 cohort mean (models 10–18)",
    leg26: "2026 cohort mean (models 19–23)",
    tbl1Title: "Decomposition of 2025→2026 net change on fixed common panel",
    tbl1Sub: (nIt, nF, n25, n26, net) => `Active panel: ${nIt} common tasks across ${nF} families · ${n25} systems in 2025 vs. ${n26} systems in 2026 · Total net change: ${net >= 0 ? "+" : ""}${net.toFixed(2)} pp.`,
    tbl1Cols: ["Historical Group", "Tasks", "Weight", "2025 Mean", "2026 Mean", "Net Contrib", "Share of Gain", "2026-First Slice", "2025-Active Slice", "Pos / Flat / Neg Tasks", "Neg Drag"],
    totalLbl: "All included tasks",
    tbl2Title: "Separate metric: tasks with zero wins through end-2025 (models 1–18)",
    tbl2Sub: "Strictly separated from the pre-2025 decomposition above. Lists all 22 anonymous tasks with 0 wins across all observed systems through 2025-12-31.",
    tbl2Cols: ["Anon Item", "Family", "Source", "Human Timing", "Duration (min)", "Human Pos/Trials", "Obs ≤2025 Sys (Runs)", "2026 Wins/Runs", "2026 Winning Systems", "2026 Mean pass@1", "Status"],
    stNew: "New 2026 solve",
    stZero: "Still 0 in 2026",
    tbl3Title: "Fragility & boundary summary across alternative specifications",
    tbl3Sub: "Shows how key shares shift across budgets, human baselines, date cutoffs, system/family exclusions, and biased in-sample grouping.",
    tbl3Cols: ["Specification / Check", "Panel", "Net Gain", "Zero-Pass Share", "Occasional Share", "Majority Share", "Partial-Hist Share"],
    tbl3Rows: [
      ["Primary: pass@1, item-equal, strict >1/2", "228 tasks × (9 vs 5 sys)", "+8.76 pp", "53.5% (+4.68 pp)", "19.7% (+1.72 pp)", "14.6% (+1.28 pp)", "12.3% (+1.08 pp)"],
      ["Budget pass@2 (without replacement)", "228 tasks × (9 vs 5 sys)", "+8.24 pp", "61.5% (+5.06 pp)", "15.6% (+1.28 pp)", "10.1% (+0.83 pp)", "12.8% (+1.06 pp)"],
      ["Budget pass@4 Panel A (all 14 systems)", "220 tasks × (9 vs 5 sys)", "+7.31 pp", "66.2% (+4.84 pp)", "9.1% (+0.67 pp)", "8.4% (+0.62 pp)", "16.2% (+1.19 pp)"],
      ["Budget pass@4 Panel B (all 228 tasks)", "228 tasks × (6 vs 5 sys)", "+5.42 pp", "77.2% (+4.18 pp)", "5.7% (+0.31 pp)", "2.9% (+0.16 pp)", "14.2% (+0.77 pp)"],
      ["Weak threshold ≥1/2 (14 exact-1/2 moved)", "228 tasks × (9 vs 5 sys)", "+8.76 pp", "53.5% (+4.68 pp)", "8.3% (+0.73 pp)", "25.9% (+2.27 pp)", "12.3% (+1.08 pp)"],
      ["Family-equal weighting (79 families)", "228 tasks × (9 vs 5 sys)", "+12.97 pp", "55.6% (+7.22 pp)", "25.4% (+3.29 pp)", "9.5% (+1.23 pp)", "9.5% (+1.23 pp)"],
      ["Human-solved tasks only (positives > 0)", "165 tasks × (9 vs 5 sys)", "+6.53 pp", "56.1% (+3.66 pp)", "24.2% (+1.58 pp)", "18.5% (+1.21 pp)", "1.3% (+0.08 pp)"],
      ["Measured human timing (baseline)", "162 tasks × (9 vs 5 sys)", "+6.02 pp", "52.6% (+3.17 pp)", "25.5% (+1.54 pp)", "20.4% (+1.23 pp)", "1.4% (+0.08 pp)"],
      ["Estimated human duration (estimate)", "66 tasks × (9 vs 5 sys)", "+15.47 pp", "54.3% (+8.39 pp)", "14.1% (+2.18 pp)", "9.0% (+1.38 pp)", "22.7% (+3.51 pp)"],
      ["Leave-one-system-out range (23 checks)", "228 tasks, drop 1 sys", "+7.40 to +9.65 pp", "51.6% to 57.5%", "17.2% to 22.8%", "11.3% to 16.2%", "10.4% to 13.7%"],
      ["Leave-one-family-out range (79 checks)", "219–227 tasks", "+7.94 to +8.92 pp", "49.2% to 58.6%", "17.2% to 22.6%", "13.6% to 15.8%", "9.8% to 13.2%"],
      ["Alt date split: Hist ≤2024-10 (pre-o1)", "228 tasks × (6 vs 9 sys)", "+12.04 pp", "42.2% (+5.08 pp)", "28.1% (+3.38 pp)", "16.3% (+1.96 pp)", "13.5% (+1.62 pp)"],
      ["Biased control: group by 2025 itself", "228 tasks (in-sample!)", "+8.76 pp", "10.2% (+0.89 pp)", "16.8% (+1.47 pp)", "73.0% (+6.39 pp)", "— (none missing)"]
    ],
    notesTitle: "Methodological boundaries, counterexamples, and what this data cannot answer",
    notes: [
      "Why out-of-sample pre-2025 grouping is mandatory: Defining 'zero-pass' on the 2025 scoring baseline itself shrinks the apparent zero-pass share from 53.5% to 10.2% while inflating the >1/2 group to 73.0% due to truncation and regression-to-the-mean. Using pre-2025 systems (models 1–9) keeps group assignment strictly out-of-sample.",
      "Group improvement vs. first-time success: Of the 40 complete pre-2025 zero-pass tasks, 23 were already solved at least once in 2025 (driving +4.09 pp as 2026 systems made them more reliable), 6 were solved for the first time in 2026 (+0.59 pp), and 11 remained at 0 wins through 2026 (plus 1 task, Item 71, that had 1 win in 2025 and 0 in 2026).",
      "Threshold & partial-history sensitivity: Exactly 14 complete-history tasks peaked at 1/2 before 2025. Treating 1/2 as 'at least half' (≥1/2) instead of 'not over half' (≤1/2) cuts the occasional group's share of net gain from 19.7% to 8.3%. Another 18 tasks lacked 1–3 pre-2025 systems (M01 GPT-4 0314, M06 Claude 3.5 Sonnet Old, M07 o1-preview, M08 Claude 3.5 Sonnet New); missing cells are never treated as failures.",
      "Human-baseline contrast & negative items: Gains are much smaller on measured human-baselined tasks (+6.02 pp on 162 tasks) than on estimated-duration tasks (+15.47 pp on 66 tasks, 40 of which have 0 human trials). Among the 9 tasks newly solved in 2026 after 0 wins through 2025, only 2 (Items 130 and 131, both in Family 39) belong to measured human-solved baselines. Across all 228 tasks, 22 tasks had lower pass@1 in 2026 than in 2025 (led by Item 75 at -27.31 pp and Item 68 at -17.78 pp).",
      "What cannot be answered: Public summary counts across 23 uneven model releases (including an early preview M23) and 228 tasks (79 families from HCAST, SWAA, RE-Bench) cannot identify training mechanisms, reasoning causes, real-world software engineering productivity, or industry-wide causal trends. Task prompts remain strictly anonymized by item ID."
    ],
    footer: `Data entry points: <a href="https://metr.org/time-horizons/" target="_blank" rel="noopener">METR Time Horizons</a> and <a href="https://metr.org/assets/task_results_1_1.yaml" target="_blank" rel="noopener">task_results_1_1.yaml</a> (public count extracts in <code>agents.csv</code>, <code>results.csv</code>, <code>people.csv</code>, <code>sources.csv</code>). Standalone offline report.`
  },
  zh: {
    langBtn: "English",
    resetBtn: "重置为主口径",
    kicker: "METR Time Horizons 1.1 公开计数摘录 · 样本外历史分组精确分解",
    title: "2025→2026 通过率净增逾半来自 2024 年末前零通过题，但主因是将 2025 已破零题做稳，而非 2026 首次破零",
    deck: "仅用 2024 年末前发布的 9 个系统冻结历史分组（避免用计分样本定义零通过带来的均值回归偏差），在全部 228 道共同题上按系统等权对比 2025（9 系统）与 2026（5 系统）：单次尝试期望通过率 pass@1 由 75.49% 升至 84.25%（净增 +8.76 个百分点）。其中 2024 年末前完全零通过组（40 题）贡献 +4.68 个百分点（占净增 53.5%），但该组 87.4% 的增量（+4.09 个百分点）来自 2025 年已破零题的稳定性提升，2026 首次破零仅贡献 +0.59 个百分点（含历史部分缺失组为 +0.90 个百分点）。",
    caution: "<strong>审稿与方法警示：</strong>切勿将 53.5% 误读为“2026 全新攻克的未知任务”，亦不可将基准测试计数外推为产业因果、实地生产率或训练机制。单独统计截至 2025 年底完全零通过的 22 道题：2026 年首次有成功记录的为 9 题（其中仅 2 题有人类实测成功基线），另有 13 题在全部 23 个系统上仍为 0 胜。同时有 22 道题在 2026 的平均通过率低于 2025（毛拖累 -0.70 个百分点）。",
    lead: [
      ["2025 → 2026 总体净增 (pass@1)", "+8.76 百分点", "228 道共同题：75.49% → 84.25%", "navy"],
      ["2024末前零通过组 (40题)", "+4.68 百分点 (53.5%)", "2025已破零提稳 +4.09 / 2026首破 +0.59", "crimson"],
      ["2024末前偶发通过 ≤1/2 (24题)", "+1.72 百分点 (19.7%)", "组内平均 pass@1 由 65.42% 升至 81.80%", "teal"],
      ["截至2025底全零通过 (独立统计)", "2026 首破 9 / 22 题", "其余 13 题在全部 23 个系统上仍为 0 胜", "amber"]
    ],
    lblK: "尝试预算与共同面板",
    lblSubset: "题目子集筛选",
    lblWt: "题目加权方式",
    lblThresh: "历史分组与半数边界规则",
    lblDropSys: "逐系统剔除检验 (LOSO)",
    lblDropFam: "逐任务族剔除检验 (LOFO)",
    kOpts: {
      "1": "pass@1（主口径：228 题 × 14 个 2024 后系统）",
      "2": "pass@2（补充：228 题 × 14 个 2024 后系统）",
      "4a": "pass@4 面板 A（全 14 系统 runs≥4 的 220 共同题）",
      "4b": "pass@4 面板 B（全 228 题 × runs≥4 的 11 共同系统）"
    },
    subOpts: {
      all: "全部合格共同题（至多 228 题）",
      human_solved: "人类曾做成题（positives > 0，165 题）",
      baseline: "人类实测计时题（baseline，162 题）",
      estimate: "人类估时题（estimate，66 题）",
      human_zero: "人类实测但 0 成功题（23 题）",
      human_untested: "无人类实测记录题（trials = 0，40 题）"
    },
    wtOpts: {
      item: "按题目等权（主口径）",
      family: "按任务族等权（79 个任务族）"
    },
    thOpts: {
      strict: "严格过半 >1/2 + 历史缺失另列（主口径）",
      weak: "弱过半 ≥1/2（14 道恰好 1/2 题并入过半组）",
      pooled: "将 18 道历史部分缺失题按已观测最大值并入三组",
      insample25: "有偏对照：直接用 2025 计分样本自身定义分组"
    },
    keepAllSys: "保留全部系统（不剔除）",
    keepAllFam: "保留全部 79 个任务族（不剔除）",
    grpNames: {
      zero_pass: "2024末前零通过（全观测 0 胜）",
      occ_le_half: "2024末前偶发通过（0 < 最大值 ≤ 1/2）",
      occ_lt_half: "2024末前偶发通过（0 < 最大值 < 1/2）",
      maj_gt_half: "2024末前已有过半（≥1 台 > 1/2）",
      maj_ge_half: "2024末前至少达半（≥1 台 ≥ 1/2）",
      hist_partial: "2024末前记录不完整（<9 台观测）",
      zero_25: "[有偏对照] 2025 零通过（计分样本内分组）",
      occ_le_half_25: "[有偏对照] 2025 偶发通过（0 < 最大值 ≤ 1/2）",
      maj_gt_half_25: "[有偏对照] 2025 已有过半（> 1/2）"
    },
    c1Title: "各历史组对 2025→2026 总体净增的贡献（百分点）",
    c1Sub: "区分 2025 已破零题的持续提稳与 2026 首次有成功记录，并标出单题倒退毛拖累。",
    legActive25: "2025 已破零题的性能净增",
    legFirst26: "2026 首次破零题贡献（2025 为 0）",
    legNeg: "倒退题目毛拖累（2026 < 2025）",
    c2Title: "各历史组内期望通过率对比：2025 vs. 2026（%）",
    c2Sub: "当前选定尝试预算与筛选条件下的组内系统等权均值。",
    leg25: "2025 批次均值（系统 10–18）",
    leg26: "2026 批次均值（系统 19–23）",
    tbl1Title: "固定共同面板上的 2025→2026 通过率净增分解表",
    tbl1Sub: (nIt, nF, n25, n26, net) => `当前共同面板：${nIt} 道题（覆盖 ${nF} 个任务族）· 2025 批次 ${n25} 个系统 vs. 2026 批次 ${n26} 个系统 · 总体净变化：${net >= 0 ? "+" : ""}${net.toFixed(2)} 个百分点。`,
    tbl1Cols: ["历史分组", "题数", "权重占比", "2025 均值", "2026 均值", "净贡献(pp)", "占总净增比", "2026首破贡献", "2025已破零贡献", "升 / 平 / 降题数", "负项毛拖累"],
    totalLbl: "全部纳入题目合计",
    tbl2Title: "独立新增覆盖统计：截至 2025 年底完全零通过题（系统 1–18）在 2026 的表现",
    tbl2Sub: "严格独立于上方 2024 年末前分组分解。列出截至 2025-12-31 所有已观测系统上均为 0 胜的全部 22 道匿名题。",
    tbl2Cols: ["匿名题号", "任务族", "来源集", "人类计时口径", "时长(分)", "人类成功/尝试", "≤2025观测系统(总次数)", "2026 胜/总次数", "2026 获胜系统", "2026 平均pass@1", "2026 状态"],
    stNew: "2026 首次破零",
    stZero: "2026 仍为零通过",
    tbl3Title: "多口径脆弱性与边界汇总表",
    tbl3Sub: "展示尝试预算、半数阈值、人类基线、日期切分点、逐系统/逐族剔除及样本内分组偏差对结论的影响。",
    tbl3Cols: ["口径 / 敏感性检验", "固定共同面板", "总体净增", "零通过组占比", "偶发组占比", "过半组占比", "历史缺失组占比"],
    tbl3Rows: [
      ["主口径：pass@1、题目等权、严格 >1/2", "228 题 × (9 vs 5 系统)", "+8.76 pp", "53.5% (+4.68 pp)", "19.7% (+1.72 pp)", "14.6% (+1.28 pp)", "12.3% (+1.08 pp)"],
      ["尝试预算 pass@2（不放回超几何）", "228 题 × (9 vs 5 系统)", "+8.24 pp", "61.5% (+5.06 pp)", "15.6% (+1.28 pp)", "10.1% (+0.83 pp)", "12.8% (+1.06 pp)"],
      ["尝试预算 pass@4 面板 A（保留全 14 系统）", "220 题 × (9 vs 5 系统)", "+7.31 pp", "66.2% (+4.84 pp)", "9.1% (+0.67 pp)", "8.4% (+0.62 pp)", "16.2% (+1.19 pp)"],
      ["尝试预算 pass@4 面板 B（保留全 228 题）", "228 题 × (6 vs 5 系统)", "+5.42 pp", "77.2% (+4.18 pp)", "5.7% (+0.31 pp)", "2.9% (+0.16 pp)", "14.2% (+0.77 pp)"],
      ["弱过半阈值 ≥1/2（14 道恰好 1/2 并入过半）", "228 题 × (9 vs 5 系统)", "+8.76 pp", "53.5% (+4.68 pp)", "8.3% (+0.73 pp)", "25.9% (+2.27 pp)", "12.3% (+1.08 pp)"],
      ["按任务族等权（79 个任务族）", "228 题 × (9 vs 5 系统)", "+12.97 pp", "55.6% (+7.22 pp)", "25.4% (+3.29 pp)", "9.5% (+1.23 pp)", "9.5% (+1.23 pp)"],
      ["仅限人类曾做成题（positives > 0）", "165 题 × (9 vs 5 系统)", "+6.53 pp", "56.1% (+3.66 pp)", "24.2% (+1.58 pp)", "18.5% (+1.21 pp)", "1.3% (+0.08 pp)"],
      ["人类实测计时题（baseline）", "162 题 × (9 vs 5 系统)", "+6.02 pp", "52.6% (+3.17 pp)", "25.5% (+1.54 pp)", "20.4% (+1.23 pp)", "1.4% (+0.08 pp)"],
      ["人类估时题（estimate）", "66 题 × (9 vs 5 系统)", "+15.47 pp", "54.3% (+8.39 pp)", "14.1% (+2.18 pp)", "9.0% (+1.38 pp)", "22.7% (+3.51 pp)"],
      ["逐系统剔除范围（全部 23 个系统逐一剔除）", "228 题，每次删 1 系统", "+7.40 至 +9.65 pp", "51.6% 至 57.5%", "17.2% 至 22.8%", "11.3% 至 16.2%", "10.4% 至 13.7%"],
      ["逐任务族剔除范围（全部 79 族逐一剔除）", "219–227 题", "+7.94 至 +8.92 pp", "49.2% 至 58.6%", "17.2% 至 22.6%", "13.6% 至 15.8%", "9.8% 至 13.2%"],
      ["替代日期切分：≤2024-10（o1 发布前）定组", "228 题 × (6 vs 9 系统)", "+12.04 pp", "42.2% (+5.08 pp)", "28.1% (+3.38 pp)", "16.3% (+1.96 pp)", "13.5% (+1.62 pp)"],
      ["有偏对照：用 2025 计分样本自身定组", "228 题（样本内偏差！）", "+8.76 pp", "10.2% (+0.89 pp)", "16.8% (+1.47 pp)", "73.0% (+6.39 pp)", "—（无缺失）"]
    ],
    notesTitle: "方法学边界、重要反例与本数据不能回答的问题",
    notes: [
      "为何必须用 2024 年末前样本外定组：若直接用 2025 计分基线自身定义“零通过”，因随机误差截断与均值回归，零通过组贡献占比会从 53.5% 假性缩水至 10.2%，而 >1/2 组膨胀至 73.0%。用 2024 年末前系统（1–9）定组彻底消除了计分样本选择偏差。",
      "严格区分“整组性能提升”与“首次有成功记录”：在 2024 年末前完整观测零通过的 40 题中，23 题其实在 2025 年已首次破零（2026 系统将其平均单次通过率继续推高，贡献 +4.09 pp），仅 6 题是在 2026 才首次出现成功记录（贡献 +0.59 pp），另有 11 题至 2026 仍为 0 胜，还有 1 题（题 71）在 2025 曾赢 1 次而在 2026 回到 0 胜。",
      "恰好一半（1/2）阈值与历史缺失敏感性：2024 年末前完整观测题中恰有 14 题最高通过率等于 1/2。若改按 ≥1/2 划入过半组，偶发组占净增比会由 19.7% 骤降至 8.3%。另有 18 题在 2024 年末前缺 1–3 个系统（M01、M06、M07、M08），主口径将其单列且绝不把缺失充作失败。",
      "人类基线落差与倒退反例：在有人类实测计时的 162 题上净增仅 +6.02 pp，远低于人类估时的 66 题（+15.47 pp，其中 40 题无人类实测）。截至 2025 年底零通过并在 2026 首破的 9 题中，仅 2 题（题 130、131，同属任务族 39）有人类实测成功记录。全集 228 题中有 22 题在 2026 的平均 pass@1 低于 2025（最大降幅为题 75 的 -27.31 pp 与题 68 的 -17.78 pp）。",
      "不能回答的部分：本数据仅含 23 个非均衡发布系统（含早期预览系统 M23）在 228 道题（79 个任务族，来自 HCAST、SWAA、RE-Bench）上的公开成功次数，无法推断模型训练过程、能力涌现因果、真实软件工程生产率或行业普遍规律。全部题目严格保留匿名题号，未还原题面。"
    ],
    footer: `原表公开入口：<a href="https://metr.org/time-horizons/" target="_blank" rel="noopener">METR Time Horizons</a> 与 <a href="https://metr.org/assets/task_results_1_1.yaml" target="_blank" rel="noopener">task_results_1_1.yaml</a>（本包仅使用所附公开计数摘录 <code>agents.csv</code>、<code>results.csv</code>、<code>people.csv</code>、<code>sources.csv</code>）。独立离线报告。`
  }
};

let state = {
  lang: (location.hash === "#zh") ? "zh" : "en",
  kMode: "1",
  subset: "all",
  wt: "item",
  thresh: "strict",
  dropSys: "0",
  dropFam: "0"
};

const $ = (id) => document.getElementById(id);

function populateStaticControls() {
  const t = I18N[state.lang];
  for (const [val, txt] of Object.entries(t.kOpts)) {
    const opt = document.querySelector(`#sel-k option[value="${val}"]`);
    if (opt) opt.textContent = txt;
  }
  for (const [val, txt] of Object.entries(t.subOpts)) {
    const opt = document.querySelector(`#sel-subset option[value="${val}"]`);
    if (opt) opt.textContent = txt;
  }
  for (const [val, txt] of Object.entries(t.wtOpts)) {
    const opt = document.querySelector(`#sel-wt option[value="${val}"]`);
    if (opt) opt.textContent = txt;
  }
  for (const [val, txt] of Object.entries(t.thOpts)) {
    const opt = document.querySelector(`#sel-thresh option[value="${val}"]`);
    if (opt) opt.textContent = txt;
  }

  let sHtml = `<option value="0">${t.keepAllSys}</option>`;
  for (const a of PAYLOAD.agents) {
    const cohortTag = a.m <= 9 ? "≤2024" : (a.m <= 18 ? "2025" : "2026");
    sHtml += `<option value="${a.m}">M${String(a.m).padStart(2,"0")} [${cohortTag}] ${a.n} (${a.d})</option>`;
  }
  $("sel-drop-sys").innerHTML = sHtml;
  $("sel-drop-sys").value = state.dropSys;

  let fHtml = `<option value="0">${t.keepAllFam}</option>`;
  for (const f of FAMILIES) {
    const cnt = PAYLOAD.items.filter(x => x.f === f).length;
    fHtml += `<option value="${f}">Family ${f} (${cnt} ${state.lang === "zh" ? "题" : (cnt === 1 ? "task" : "tasks")})</option>`;
  }
  $("sel-drop-fam").innerHTML = fHtml;
  $("sel-drop-fam").value = state.dropFam;
}

function computeActive() {
  const dropM = Number(state.dropSys);
  const dropF = Number(state.dropFam);
  const k = state.kMode === "1" ? 1 : (state.kMode === "2" ? 2 : 4);

  let preM = [1,2,3,4,5,6,7,8,9].filter(m => m !== dropM);
  let m25 = [10,11,12,13,14,15,16,17,18];
  let m26 = [19,20,21,22,23];
  if (state.kMode === "4b") {
    m25 = [12,14,15,16,17,18];
  }
  m25 = m25.filter(m => m !== dropM);
  m26 = m26.filter(m => m !== dropM);

  let items = PAYLOAD.items.filter(it => {
    if (dropF > 0 && it.f === dropF) return false;
    if (state.subset === "human_solved" && !(it.hp > 0)) return false;
    if (state.subset === "baseline" && it.t !== "baseline") return false;
    if (state.subset === "estimate" && it.t !== "estimate") return false;
    if (state.subset === "human_zero" && !(it.ht > 0 && it.hp === 0)) return false;
    if (state.subset === "human_untested" && !(it.ht === 0)) return false;
    // Budget eligibility across all active post-2024 systems
    for (const m of m25.concat(m26)) {
      if (CELL_MAP[it.i][m][1] < k) return false;
    }
    return true;
  });

  let grpOrder = [];
  if (state.thresh === "insample25") {
    grpOrder = ["zero_25", "occ_le_half_25", "maj_gt_half_25"];
  } else if (state.thresh === "weak") {
    grpOrder = ["zero_pass", "occ_lt_half", "maj_ge_half", "hist_partial"];
  } else if (state.thresh === "pooled") {
    grpOrder = ["zero_pass", "occ_le_half", "maj_gt_half"];
  } else {
    grpOrder = ["zero_pass", "occ_le_half", "maj_gt_half", "hist_partial"];
  }

  const N = items.length;
  const famMap = {};
  for (const it of items) {
    if (!famMap[it.f]) famMap[it.f] = [];
    famMap[it.f].push(it.i);
  }
  const nFams = Object.keys(famMap).length;
  const wItem = {};
  for (const it of items) {
    wItem[it.i] = (state.wt === "family") ? (1.0 / (nFams * famMap[it.f].length)) : (1.0 / Math.max(1, N));
  }

  const gStats = {};
  for (const g of grpOrder) {
    gStats[g] = { g, n: 0, wt: 0, w25: 0, w26: 0, pos: 0, flat: 0, neg: 0, negDrag: 0, first26: 0, active25: 0 };
  }

  let tot25 = 0, tot26 = 0;
  for (const it of items) {
    const cm = CELL_MAP[it.i];
    let g = "";
    if (state.thresh === "insample25") {
      let mr = 0;
      for (const m of m25) mr = Math.max(mr, cm[m][0] / cm[m][1]);
      g = mr === 0 ? "zero_25" : (mr <= 0.5 + 1e-12 ? "occ_le_half_25" : "maj_gt_half_25");
    } else {
      const obs = preM.filter(m => cm[m] !== undefined).map(m => cm[m]);
      const hasMiss = obs.length < preM.length;
      let mr = 0;
      for (const [w, n] of obs) mr = Math.max(mr, w / n);
      if (hasMiss && state.thresh !== "pooled") {
        g = "hist_partial";
      } else if (mr === 0) {
        g = "zero_pass";
      } else if (state.thresh === "weak") {
        g = (mr < 0.5 - 1e-12) ? "occ_lt_half" : "maj_ge_half";
      } else {
        g = (mr <= 0.5 + 1e-12) ? "occ_le_half" : "maj_gt_half";
      }
    }

    let p25 = 0, p26 = 0;
    for (const m of m25) p25 += passAtK(cm[m][0], cm[m][1], k);
    p25 /= m25.length;
    for (const m of m26) p26 += passAtK(cm[m][0], cm[m][1], k);
    p26 /= m26.length;

    const wi = wItem[it.i];
    const d = (p26 - p25) * wi;
    tot25 += p25 * wi;
    tot26 += p26 * wi;

    const st = gStats[g];
    st.n += 1;
    st.wt += wi;
    st.w25 += p25 * wi;
    st.w26 += p26 * wi;
    if (p26 > p25 + 1e-12) st.pos += 1;
    else if (p26 < p25 - 1e-12) { st.neg += 1; st.negDrag += d; }
    else st.flat += 1;

    if (p25 === 0) st.first26 += d;
    else st.active25 += d;
  }

  return { N, nFams, n25: m25.length, n26: m26.length, tot25, tot26, net: tot26 - tot25, grpOrder, gStats };
}

function renderBarsChart(res, t) {
  const svg = $("svg-bars");
  const W = 480, H = 260, ml = 155, mr = 54, mt = 16, mb = 28;
  const pw = W - ml - mr, ph = H - mt - mb;
  const rows = res.grpOrder.map(g => res.gStats[g]);

  let minV = -0.5, maxV = 1.0;
  for (const r of rows) {
    const tot = 100 * (r.w26 - r.w25);
    const pos = 100 * (r.first26 + r.active25 - r.negDrag);
    maxV = Math.max(maxV, tot, pos, 100 * (r.first26 + Math.max(0, r.active25)));
    minV = Math.min(minV, 100 * r.negDrag, tot);
  }
  minV = Math.min(minV * 1.2, -0.4);
  maxV = maxV * 1.18;
  const xOf = (v) => ml + ((v - minV) / (maxV - minV)) * pw;
  const x0 = xOf(0);

  let out = `<line x1="${x0.toFixed(1)}" y1="${mt}" x2="${x0.toFixed(1)}" y2="${H-mb}" stroke="#172026" stroke-width="1.2"></line>`;
  for (let g = 0; g <= 4; g++) {
    const val = minV + (g / 4) * (maxV - minV);
    const xx = xOf(val);
    out += `<line x1="${xx.toFixed(1)}" y1="${mt}" x2="${xx.toFixed(1)}" y2="${H-mb}" stroke="#e6dfd3" stroke-dasharray="3,3"></line>`;
    out += `<text x="${xx.toFixed(1)}" y="${H-8}" text-anchor="middle" font-size="10" fill="#58636e">${val >= 0 ? "+" : ""}${val.toFixed(1)}</text>`;
  }

  const bandH = ph / Math.max(1, rows.length);
  rows.forEach((r, idx) => {
    const cy = mt + idx * bandH + bandH * 0.5;
    const bh = Math.min(26, bandH * 0.54);
    const lbl = t.grpNames[r.g].replace(/^\\[.*?\\]\\s*/, "").slice(0, 23);
    out += `<text x="${ml-8}" y="${(cy+4).toFixed(1)}" text-anchor="end" font-size="10.5" fill="#172026">${lbl}</text>`;

    const a25 = 100 * r.active25;
    const f26 = 100 * r.first26;
    const nd = 100 * r.negDrag;
    const netG = 100 * (r.w26 - r.w25);

    if (a25 > 0) {
      out += `<rect x="${x0.toFixed(1)}" y="${(cy-bh/2).toFixed(1)}" width="${Math.max(1, xOf(a25)-x0).toFixed(1)}" height="${bh.toFixed(1)}" fill="#1e3a8a" rx="2"></rect>`;
    }
    if (f26 > 0) {
      const startF = Math.max(0, a25);
      out += `<rect x="${xOf(startF).toFixed(1)}" y="${(cy-bh/2).toFixed(1)}" width="${Math.max(1, xOf(startF+f26)-xOf(startF)).toFixed(1)}" height="${bh.toFixed(1)}" fill="#0f766e" rx="2"></rect>`;
    }
    if (nd < -1e-4) {
      out += `<rect x="${xOf(nd).toFixed(1)}" y="${(cy-bh/2+4).toFixed(1)}" width="${Math.max(1.5, x0-xOf(nd)).toFixed(1)}" height="${(bh-8).toFixed(1)}" fill="#9f1239" opacity="0.85" rx="1"></rect>`;
    }
    const tx = netG >= 0 ? xOf(Math.max(netG, Math.max(0,a25)+Math.max(0,f26))) + 5 : xOf(netG) - 5;
    const anc = netG >= 0 ? "start" : "end";
    out += `<text x="${tx.toFixed(1)}" y="${(cy+3.5).toFixed(1)}" text-anchor="${anc}" font-size="10.5" font-weight="700" fill="#172026">${netG>=0?"+":""}${netG.toFixed(2)}</text>`;
  });
  svg.innerHTML = out;
  $("leg-bars").innerHTML =
    `<span class="leg"><span class="sw" style="background:#1e3a8a"></span>${t.legActive25}</span>` +
    `<span class="leg"><span class="sw" style="background:#0f766e"></span>${t.legFirst26}</span>` +
    `<span class="leg"><span class="sw" style="background:#9f1239"></span>${t.legNeg}</span>`;
}

function renderRatesChart(res, t) {
  const svg = $("svg-rates");
  const W = 480, H = 260, ml = 155, mr = 46, mt = 16, mb = 28;
  const pw = W - ml - mr, ph = H - mt - mb;
  const rows = res.grpOrder.map(g => res.gStats[g]);
  const xOf = (v) => ml + (v / 100.0) * pw;

  let out = "";
  for (const v of [0, 25, 50, 75, 100]) {
    const xx = xOf(v);
    out += `<line x1="${xx.toFixed(1)}" y1="${mt}" x2="${xx.toFixed(1)}" y2="${H-mb}" stroke="#e6dfd3"></line>`;
    out += `<text x="${xx.toFixed(1)}" y="${H-8}" text-anchor="middle" font-size="10" fill="#58636e">${v}%</text>`;
  }

  const bandH = ph / Math.max(1, rows.length);
  rows.forEach((r, idx) => {
    const cy = mt + idx * bandH + bandH * 0.5;
    const lbl = t.grpNames[r.g].replace(/^\\[.*?\\]\\s*/, "").slice(0, 23);
    out += `<text x="${ml-8}" y="${(cy+4).toFixed(1)}" text-anchor="end" font-size="10.5" fill="#172026">${lbl}</text>`;
    if (r.wt <= 0) return;
    const m25 = 100 * (r.w25 / r.wt);
    const m26 = 100 * (r.w26 / r.wt);
    out += `<rect x="${ml}" y="${(cy-10).toFixed(1)}" width="${Math.max(1, xOf(m25)-ml).toFixed(1)}" height="9" fill="#94a3b8" rx="2"></rect>`;
    out += `<rect x="${ml}" y="${(cy+1).toFixed(1)}" width="${Math.max(1, xOf(m26)-ml).toFixed(1)}" height="9" fill="#1e3a8a" rx="2"></rect>`;
    out += `<text x="${(xOf(Math.max(m25,m26))+5).toFixed(1)}" y="${(cy+4).toFixed(1)}" font-size="10" font-weight="600" fill="#172026">${m25.toFixed(1)}%→${m26.toFixed(1)}%</text>`;
  });
  svg.innerHTML = out;
  $("leg-rates").innerHTML =
    `<span class="leg"><span class="sw" style="background:#94a3b8"></span>${t.leg25}</span>` +
    `<span class="leg"><span class="sw" style="background:#1e3a8a"></span>${t.leg26}</span>`;
}

function renderZero2025Table(t) {
  $("tbl2-title").textContent = t.tbl2Title;
  $("tbl2-sub").textContent = t.tbl2Sub;
  $("tbl2-head").innerHTML = `<tr>${t.tbl2Cols.map(c => `<th>${c}</th>`).join("")}</tr>`;
  const rows = [];
  for (const it of PAYLOAD.items) {
    const cm = CELL_MAP[it.i];
    let obs18 = 0, r18 = 0, w18 = 0;
    for (let m = 1; m <= 18; m++) {
      if (cm[m]) { obs18++; w18 += cm[m][0]; r18 += cm[m][1]; }
    }
    if (w18 !== 0) continue;
    let w26 = 0, r26 = 0, p1 = 0;
    const winners = [];
    for (let m = 19; m <= 23; m++) {
      w26 += cm[m][0]; r26 += cm[m][1];
      p1 += cm[m][0] / cm[m][1];
      if (cm[m][0] > 0) winners.push(`M${m}`);
    }
    p1 = (100 * p1) / 5.0;
    const badge = w26 > 0
      ? `<span class="pill teal">${t.stNew}</span>`
      : `<span class="pill slate">${t.stZero}</span>`;
    rows.push([
      `Item ${it.i}`,
      `F${it.f}`,
      it.s,
      it.t,
      it.min.toFixed(1),
      `${it.hp} / ${it.ht}`,
      `${obs18}/18 (${r18})`,
      `${w26} / ${r26}`,
      winners.length ? winners.join(", ") : "—",
      `${p1.toFixed(1)}%`,
      badge
    ]);
  }
  $("tbl2-body").innerHTML = rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("");
}

function render() {
  const t = I18N[state.lang];
  document.documentElement.lang = state.lang;
  $("btn-lang").textContent = t.langBtn;
  $("btn-reset").textContent = t.resetBtn;
  $("t-kicker").textContent = t.kicker;
  $("t-title").textContent = t.title;
  $("t-deck").textContent = t.deck;
  $("t-caution").innerHTML = t.caution;

  $("lead-strip").innerHTML = t.lead.map(x =>
    `<div class="lm"><p class="lm-k">${x[0]}</p><p class="lm-v ${x[3]}">${x[1]}</p><p class="lm-s">${x[2]}</p></div>`
  ).join("");

  $("lbl-k").textContent = t.lblK;
  $("lbl-subset").textContent = t.lblSubset;
  $("lbl-wt").textContent = t.lblWt;
  $("lbl-thresh").textContent = t.lblThresh;
  $("lbl-drop-sys").textContent = t.lblDropSys;
  $("lbl-drop-fam").textContent = t.lblDropFam;

  const res = computeActive();
  $("c1-title").textContent = t.c1Title;
  $("c1-sub").textContent = t.c1Sub;
  $("c2-title").textContent = t.c2Title;
  $("c2-sub").textContent = t.c2Sub;
  renderBarsChart(res, t);
  renderRatesChart(res, t);

  const netPP = 100 * res.net;
  $("tbl1-title").textContent = t.tbl1Title;
  $("tbl1-sub").textContent = t.tbl1Sub(res.N, res.nFams, res.n25, res.n26, netPP);
  $("tbl1-head").innerHTML = `<tr>${t.tbl1Cols.map(c => `<th>${c}</th>`).join("")}</tr>`;

  let bodyHtml = "";
  let sumPos = 0, sumFlat = 0, sumNeg = 0, sumFirst = 0, sumAct = 0, sumNegDrag = 0;
  for (const g of res.grpOrder) {
    const r = res.gStats[g];
    const m25 = r.wt > 0 ? 100 * r.w25 / r.wt : 0;
    const m26 = r.wt > 0 ? 100 * r.w26 / r.wt : 0;
    const cPP = 100 * (r.w26 - r.w25);
    const sh = Math.abs(netPP) > 1e-9 ? (100 * cPP / netPP) : 0;
    const fPP = 100 * r.first26;
    const aPP = 100 * r.active25;
    const ndPP = 100 * r.negDrag;
    sumPos += r.pos; sumFlat += r.flat; sumNeg += r.neg;
    sumFirst += fPP; sumAct += aPP; sumNegDrag += ndPP;
    bodyHtml += `<tr>
      <td>${t.grpNames[g]}</td>
      <td>${r.n}</td>
      <td>${(100*r.wt).toFixed(1)}%</td>
      <td>${r.wt>0 ? m25.toFixed(2)+"%" : "—"}</td>
      <td>${r.wt>0 ? m26.toFixed(2)+"%" : "—"}</td>
      <td><strong>${cPP>=0?"+":""}${cPP.toFixed(2)} pp</strong></td>
      <td>${sh.toFixed(1)}%</td>
      <td>${fPP>=0?"+":""}${fPP.toFixed(2)} pp</td>
      <td>${aPP>=0?"+":""}${aPP.toFixed(2)} pp</td>
      <td>${r.pos} / ${r.flat} / ${r.neg}</td>
      <td>${ndPP.toFixed(2)} pp</td>
    </tr>`;
  }
  bodyHtml += `<tr class="total-row">
    <td>${t.totalLbl}</td>
    <td>${res.N}</td>
    <td>100.0%</td>
    <td>${(100*res.tot25).toFixed(2)}%</td>
    <td>${(100*res.tot26).toFixed(2)}%</td>
    <td>${netPP>=0?"+":""}${netPP.toFixed(2)} pp</td>
    <td>100.0%</td>
    <td>${sumFirst>=0?"+":""}${sumFirst.toFixed(2)} pp</td>
    <td>${sumAct>=0?"+":""}${sumAct.toFixed(2)} pp</td>
    <td>${sumPos} / ${sumFlat} / ${sumNeg}</td>
    <td>${sumNegDrag.toFixed(2)} pp</td>
  </tr>`;
  $("tbl1-body").innerHTML = bodyHtml;

  renderZero2025Table(t);

  $("tbl3-title").textContent = t.tbl3Title;
  $("tbl3-sub").textContent = t.tbl3Sub;
  $("tbl3-head").innerHTML = `<tr>${t.tbl3Cols.map(c => `<th>${c}</th>`).join("")}</tr>`;
  $("tbl3-body").innerHTML = t.tbl3Rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("");

  $("notes-title").textContent = t.notesTitle;
  $("notes-list").innerHTML = t.notes.map(n => `<li>${n}</li>`).join("");
  $("t-footer").innerHTML = t.footer;
}

$("btn-lang").addEventListener("click", () => {
  state.lang = state.lang === "en" ? "zh" : "en";
  history.replaceState(null, "", state.lang === "zh" ? "#zh" : "#en");
  populateStaticControls();
  render();
});
$("btn-reset").addEventListener("click", () => {
  state.kMode = "1"; state.subset = "all"; state.wt = "item"; state.thresh = "strict"; state.dropSys = "0"; state.dropFam = "0";
  $("sel-k").value = "1"; $("sel-subset").value = "all"; $("sel-wt").value = "item"; $("sel-thresh").value = "strict";
  $("sel-drop-sys").value = "0"; $("sel-drop-fam").value = "0";
  render();
});
$("sel-k").addEventListener("change", e => { state.kMode = e.target.value; render(); });
$("sel-subset").addEventListener("change", e => { state.subset = e.target.value; render(); });
$("sel-wt").addEventListener("change", e => { state.wt = e.target.value; render(); });
$("sel-thresh").addEventListener("change", e => { state.thresh = e.target.value; render(); });
$("sel-drop-sys").addEventListener("change", e => { state.dropSys = e.target.value; render(); });
$("sel-drop-fam").addEventListener("change", e => { state.dropFam = e.target.value; render(); });
window.addEventListener("hashchange", () => {
  state.lang = (location.hash === "#zh") ? "zh" : "en";
  populateStaticControls();
  render();
});

populateStaticControls();
render();
</script>
</body>
</html>
"""


def main():
    payload = build_payload()
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", json.dumps(payload, separators=(",", ":")))
    out_path = ROOT / "NewGround.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Wrote NewGround.html ({len(html.encode('utf-8')):,} bytes)")


if __name__ == "__main__":
    main()
