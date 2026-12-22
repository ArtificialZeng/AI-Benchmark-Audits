#!/usr/bin/env python3
"""Builds standalone offline bilingual report LongHoldout.html from generated CSVs.

Follows all editorial & scientific rules of the retrospective holdout revision:
- Framed strictly as a retrospective holdout study, with 4 hours as the primary comparison
  specified in the original local plan; post-hoc exploratory analyses clearly separated.
- Above-the-fold hero states ONE primary finding and ONE core limitation.
- Interactive explorer lets readers toggle between Original Moving Cutoffs (4h primary, 1h, 2h, 8h)
  and Post-Hoc Fixed Test-Set Controlled Comparisons (Fixed >=4h across <1h/<2h/<4h fits;
  Fixed >=8h across <1h/<2h/<4h/<8h fits).
- Zero external assets, zero CDN links, zero local machine paths, zero promotional buzzwords.
"""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_csv(name: str) -> list[dict]:
    with (ROOT / name).open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build_payload():
    systems = read_csv("longholdout_systems.csv")
    summary = read_csv("longholdout_summary.csv")
    fixed_systems = read_csv("longholdout_fixed_test_systems.csv")
    fixed_summary = read_csv("longholdout_fixed_test_summary.csv")
    decomp = read_csv("longholdout_decomp_2to4h.csv")
    lo24fo = read_csv("longholdout_lo24fo.csv")
    pocket24 = read_csv("longholdout_2to4h_items.csv")
    lotfo = read_csv("longholdout_lotfo_4h.csv")
    overlap = read_csv("longholdout_overlap_timing.csv")
    missing = read_csv("longholdout_missing_scope.csv")
    items4h = read_csv("longholdout_item_predictions_4h.csv")
    sources = read_csv("sources.csv")

    oct_edges = [
        ("<1m", 0.0, 1.0),
        ("1-4m", 1.0, 4.0),
        ("4-15m", 4.0, 15.0),
        ("15-60m", 15.0, 60.0),
        ("1-2h", 60.0, 120.0),
        ("2-4h", 120.0, 240.0),
        ("4-8h", 240.0, 480.0),
        ("8-16h", 480.0, 960.0),
        (">=16h", 960.0, 5000.0),
    ]
    by_mod_items = defaultdict(list)
    for r in items4h:
        by_mod_items[int(r["model"])].append(r)

    curve_bins = {}
    for mid, arr in sorted(by_mod_items.items()):
        mbins = []
        for lbl, lo, hi in oct_edges:
            sub = [x for x in arr if lo <= float(x["minutes"]) < hi]
            if not sub:
                continue
            wsum = sum(float(x["weight"]) for x in sub)
            mean_l2 = sum(float(x["weight"]) * math.log2(float(x["minutes"])) for x in sub) / wsum
            act = sum(float(x["weight"]) * float(x["actual_pct"]) for x in sub) / wsum
            mbins.append({
                "lbl": lbl,
                "n": len(sub),
                "l2": round(mean_l2, 3),
                "act": round(act, 2),
                "zone": 2 if lo >= 240.0 else (1 if lo >= 120.0 else 0),
            })
        curve_bins[str(mid)] = mbins

    return {
        "systems": systems,
        "summary": summary,
        "fixed_systems": fixed_systems,
        "fixed_summary": fixed_summary,
        "decomp": decomp,
        "lo24fo": lo24fo,
        "pocket24": pocket24,
        "lotfo": lotfo,
        "overlap": overlap,
        "missing": missing,
        "curve_bins": curve_bins,
        "sources": sources,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Short-Task Curves vs. Long-Task AI Pass Rates — Retrospective Holdout Study (METR 1.1)</title>
<style>
:root {
  --bg: #f8fafc;
  --card: #ffffff;
  --ink: #0f172a;
  --muted: #475569;
  --line: #cbd5e1;
  --line-soft: #e2e8f0;
  --accent: #1d4ed8;
  --accent-soft: #eff6ff;
  --over: #b45309;
  --over-bg: #fef3c7;
  --under: #0369a1;
  --under-bg: #e0f2fe;
  --ok: #15803d;
  --ok-bg: #dcfce7;
  --warn: #b91c1c;
  --warn-bg: #fee2e2;
  --exp: #6d28d9;
  --exp-bg: #f5f3ff;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.55;
  font-size: 14.5px;
}
.wrap {
  max-width: 1240px;
  margin: 0 auto;
  padding: 20px 18px 56px;
}
header.hero {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 20px 22px;
  margin-bottom: 16px;
}
.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}
.eyebrow {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--accent);
  background: var(--accent-soft);
  padding: 4px 10px;
  border-radius: 999px;
}
.lang-switch {
  display: inline-flex;
  border: 1px solid var(--line);
  border-radius: 8px;
  overflow: hidden;
  background: var(--bg);
}
.lang-switch button {
  border: 0;
  background: transparent;
  padding: 6px 13px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  color: var(--muted);
}
.lang-switch button.active {
  background: var(--accent);
  color: #fff;
}
h1 {
  font-size: 22.5px;
  line-height: 1.28;
  margin: 4px 0 8px;
}
.lead {
  color: var(--muted);
  margin: 0 0 14px;
  max-width: 1040px;
  font-size: 14px;
}
.hero-two {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 12px;
}
.hero-card {
  border-radius: 8px;
  padding: 13px 15px;
  font-size: 13.5px;
}
.hero-finding {
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-left: 4px solid var(--accent);
}
.hero-limit {
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-left: 4px solid #d97706;
}
.hero-card .hc-tag {
  font-size: 11.5px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: 4px;
}
.hero-finding .hc-tag { color: var(--accent); }
.hero-limit .hc-tag { color: #b45309; }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(215px, 1fr));
  gap: 11px;
  margin-bottom: 16px;
}
.kpi {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 13px 15px;
}
.kpi .lbl {
  font-size: 11.5px;
  color: var(--muted);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}
.kpi .val {
  font-size: 21px;
  font-weight: 800;
  margin: 3px 0 2px;
  font-variant-numeric: tabular-nums;
}
.kpi .sub {
  font-size: 12px;
  color: var(--muted);
}
section.panel {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 18px 20px;
  margin-bottom: 16px;
}
.sec-head {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}
section.panel h2 {
  font-size: 17.5px;
  margin: 0;
}
.stage-pill {
  font-size: 11px;
  font-weight: 700;
  padding: 2px 9px;
  border-radius: 999px;
}
.sp-orig { background: var(--accent-soft); color: var(--accent); }
.sp-exp { background: var(--exp-bg); color: var(--exp); }
section.panel p.desc {
  color: var(--muted);
  font-size: 13.5px;
  margin: 0 0 12px;
}
.mode-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}
.mode-tabs button {
  border: 1px solid var(--line);
  background: var(--bg);
  color: var(--ink);
  padding: 7px 13px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
}
.mode-tabs button.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}
.controls {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(205px, 1fr));
  gap: 11px;
  background: var(--bg);
  border: 1px solid var(--line-soft);
  border-radius: 10px;
  padding: 11px 13px;
  margin-bottom: 13px;
}
.ctrl label {
  display: block;
  font-size: 11.5px;
  font-weight: 700;
  color: var(--muted);
  margin-bottom: 4px;
}
.ctrl select {
  width: 100%;
  padding: 6px 9px;
  border-radius: 6px;
  border: 1px solid var(--line);
  background: #fff;
  font-size: 13px;
  color: var(--ink);
}
.scope-banner {
  background: #f8fafc;
  border: 1px dashed var(--line);
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 12.5px;
  color: var(--muted);
  margin-bottom: 12px;
}
.live-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
  gap: 9px;
  margin-bottom: 13px;
}
.mini-stat {
  background: #f8fafc;
  border: 1px solid var(--line-soft);
  border-radius: 8px;
  padding: 8px 11px;
}
.mini-stat .k { font-size: 11px; color: var(--muted); }
.mini-stat .v { font-size: 15.5px; font-weight: 700; font-variant-numeric: tabular-nums; margin-top: 2px; }
.mini-stat .s { font-size: 11px; color: var(--muted); margin-top: 1px; }
.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--line-soft);
  border-radius: 8px;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
  font-variant-numeric: tabular-nums;
}
th, td {
  padding: 7px 9px;
  border-bottom: 1px solid var(--line-soft);
  text-align: left;
  white-space: nowrap;
}
th {
  background: #f1f5f9;
  font-weight: 700;
  color: #1e293b;
  position: sticky;
  top: 0;
}
td.num, th.num { text-align: right; }
td.wrap-cell { white-space: normal; min-width: 230px; }
tr:hover td { background: #f8fafc; }
tr.highlight-row td { background: #eff6ff; font-weight: 600; }
.badge {
  display: inline-block;
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 700;
}
.b-over { background: var(--over-bg); color: var(--over); }
.b-under { background: var(--under-bg); color: var(--under); }
.b-tie { background: #e2e8f0; color: #334155; }
.b-ok { background: var(--ok-bg); color: var(--ok); }
.b-warn { background: var(--warn-bg); color: var(--warn); }
.b-prev { background: #ede9fe; color: #6d28d9; }
.svg-box {
  width: 100%;
  overflow-x: auto;
  border: 1px solid var(--line-soft);
  border-radius: 8px;
  background: #fff;
  padding: 10px;
  margin-bottom: 13px;
}
.two-col {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 15px;
}
.callout {
  border: 1px solid var(--line-soft);
  border-radius: 8px;
  padding: 12px 14px;
  background: #f8fafc;
  font-size: 13px;
}
.callout h3 {
  margin: 0 0 6px;
  font-size: 14px;
}
.callout ul {
  margin: 6px 0 0;
  padding-left: 18px;
}
.callout li { margin-bottom: 5px; }
code {
  background: #f1f5f9;
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 12px;
}
footer {
  font-size: 12px;
  color: var(--muted);
  text-align: center;
  margin-top: 22px;
}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="topbar">
      <span class="eyebrow" data-i18n="eyebrow">Retrospective Holdout Study · 4 Hours as Original Plan Primary Comparison · METR 1.1</span>
      <div class="lang-switch" role="group" aria-label="Language switch">
        <button id="btn-en" class="active" type="button" onclick="setLang('en')">English</button>
        <button id="btn-zh" type="button" onclick="setLang('zh')">简体中文</button>
      </div>
    </div>
    <h1 data-i18n="title">Short-Task Duration Curves Do Not Reliably Forecast Long-Task AI Pass Rates, and 7 Mid-Range Tasks Drive the 2h-to-4h Cutoff Flip</h1>
    <p class="lead" data-i18n="lead">
      Retrospective holdout study on public anonymous summary tables from METR Time Horizons 1.1 (23 AI systems, 228 tasks), with 4 hours (&lt; 240 min training &rarr; &ge; 240 min testing) as the primary comparison specified in the original local analysis plan, followed by clearly labeled post-hoc exploratory fixed-test decompositions of why forecast direction changes across cutoffs.
    </p>
    <div class="hero-two">
      <div class="hero-card hero-finding">
        <div class="hc-tag" data-i18n="hf_tag">One Primary Empirical Finding</div>
        <div id="hf-body"></div>
      </div>
      <div class="hero-card hero-limit">
        <div class="hc-tag" data-i18n="hl_tag">One Core Methodological Limitation</div>
        <div id="hl-body"></div>
      </div>
    </div>
  </header>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="lbl" data-i18n="kpi1_lbl">Original Primary (&lt;4h &rarr; &ge;4h)</div>
      <div class="val">-3.00 pp</div>
      <div class="sub" data-i18n="kpi1_sub">15+ / 8&minus; / 0= · MAE 10.80 pp (median |err| 7.79 pp; 10/23 &gt; 10 pp)</div>
    </div>
    <div class="kpi">
      <div class="lbl" data-i18n="kpi2_lbl">Strict Family-Disjoint (&lt;4h &rarr; &ge;4h)</div>
      <div class="val">+0.28 pp</div>
      <div class="sub" data-i18n="kpi2_sub">15+ / 8&minus; / 0= · MAE 11.14 pp (11/23 &gt; 10 pp; closest M06 +0.67 pp)</div>
    </div>
    <div class="kpi">
      <div class="lbl" data-i18n="kpi3_lbl">Post-Hoc Fixed &ge;4h: &lt;2h vs &lt;4h Fit</div>
      <div class="val">+18.60 &rarr; -3.00 pp</div>
      <div class="sub" data-i18n="kpi3_sub">Same &ge;4h test set: &Delta;train = -21.59 pp (90.7% of total -23.81 pp 2h&rarr;4h shift)</div>
    </div>
    <div class="kpi">
      <div class="lbl" data-i18n="kpi4_lbl">Sharpest Counterexamples</div>
      <div class="val">+0.04 / +0.10 pp</div>
      <div class="sub" data-i18n="kpi4_sub">M13 Claude 4.1 Opus &amp; M12 Claude 4 Opus at 4h; M16 (-5.06 pp) under &lt;2h&rarr;&ge;4h</div>
    </div>
  </div>

  <section class="panel">
    <div class="sec-head">
      <h2 data-i18n="sec1_title">1. Interactive Holdout Explorer: Fixed Test-Set Controls vs. Original Moving Cutoffs</h2>
    </div>
    <p class="desc" data-i18n="sec1_desc">
      Forecast error is always <code>Predicted (%) - Actual (%)</code> in percentage points (<code>pp</code>): positive (<code>+</code>, amber) = overprediction, negative (<code>&minus;</code>, blue) = underprediction, zero (<code>=</code>) = tie. Switch between the post-hoc fixed test-set comparisons (which hold the test tasks strictly constant while varying training cutoffs) and the original moving-cutoff splits.
    </p>
    <div class="mode-tabs" role="tablist">
      <button id="tab-fixed4" class="active" type="button" onclick="setExplorerMode('fixed4')" data-i18n="tab_fixed4">Post-Hoc Fixed &ge;4h Test Set (&lt;1h / &lt;2h / &lt;4h Fits)</button>
      <button id="tab-fixed8" type="button" onclick="setExplorerMode('fixed8')" data-i18n="tab_fixed8">Post-Hoc Fixed &ge;8h Control (&lt;1h / &lt;2h / &lt;4h / &lt;8h Fits)</button>
      <button id="tab-moving" type="button" onclick="setExplorerMode('moving')" data-i18n="tab_moving">Original Moving-Cutoff Splits (4h Primary, 1h, 2h, 8h)</button>
    </div>

    <div class="controls">
      <div class="ctrl">
        <label for="sel-split" id="lbl-split">Training Cutoff on Fixed &ge;4h Test Set</label>
        <select id="sel-split" onchange="renderExplorer()"></select>
      </div>
      <div class="ctrl">
        <label for="sel-regime" data-i18n="lbl_regime">Model / Baseline Regime</label>
        <select id="sel-regime" onchange="renderExplorer()"></select>
      </div>
      <div class="ctrl">
        <label for="sel-group" data-i18n="lbl_group">Test Subgroup / Weighting</label>
        <select id="sel-group" onchange="renderExplorer()">
          <option value="all" data-i18n="opt_grp_all">All Evaluated Test Tasks (Official Weight)</option>
          <option value="baseline" data-i18n="opt_grp_base">Measured Human Timing Subgroup (timing = baseline)</option>
          <option value="estimate" data-i18n="opt_grp_est">Estimated Human Timing Subgroup (timing = estimate)</option>
          <option value="fameq" data-i18n="opt_grp_fameq">All Test Tasks (Equal Weight per Task Family)</option>
        </select>
      </div>
      <div class="ctrl">
        <label for="sel-cohort" data-i18n="lbl_cohort">System Scope</label>
        <select id="sel-cohort" onchange="renderExplorer()">
          <option value="all23" data-i18n="opt_coh_all">All 23 Systems (Equal System Weight)</option>
          <option value="noprev" data-i18n="opt_coh_noprev">Exclude Previews (21 Non-Preview Systems)</option>
          <option value="okonly" data-i18n="opt_coh_ok">No High-SE / Sparse-Tail Warning Only (Status = OK)</option>
        </select>
      </div>
    </div>

    <div class="scope-banner" id="scope-banner"></div>
    <div class="live-strip" id="live-strip"></div>
    <div class="svg-box" id="dumbbell-box"></div>
    <div class="table-wrap">
      <table id="sys-table">
        <thead id="sys-thead"></thead>
        <tbody id="sys-tbody"></tbody>
      </table>
    </div>
  </section>

  <section class="panel">
    <div class="sec-head">
      <h2 data-i18n="sec2_title">2. Original Plan Analysis: 4-Hour Primary Comparison, Moving Cutoffs &amp; Baselines</h2>
      <span class="stage-pill sp-orig" data-i18n="pill_orig">Original Plan Primary &amp; Sensitivity Sequence</span>
    </div>
    <p class="desc" data-i18n="sec2_desc">
      Preserves the exact primary comparison (&lt;4h train &rarr; &ge;4h test) and sensitivity sequence from the original local analysis plan. Note that <code>MAE</code> is the 23-system mean of <code>|Pred - Act|</code>, not a floor exceeded by every system: in the 4h primary specification (<code>MAE = 10.80 pp</code>), 10 of 23 systems have <code>|error| &gt; 10 pp</code> while 13 of 23 lie below <code>10 pp</code>.
    </p>
    <div class="table-wrap">
      <table id="orig-summary-table">
        <thead id="orig-sum-thead"></thead>
        <tbody id="orig-sum-tbody"></tbody>
      </table>
    </div>
  </section>

  <section class="panel">
    <div class="sec-head">
      <h2 data-i18n="sec3_title">3. Post-Hoc Exploratory Decomposition: Why Did 2h (+20.81 pp, 23/23+) Flip at 4h (-3.00 pp, 15+/8&minus;)?</h2>
      <span class="stage-pill sp-exp" data-i18n="pill_exp">Post-Hoc Exploratory Analysis (Added After Observing Original Results)</span>
    </div>
    <p class="desc" data-i18n="sec3_desc">
      In the original moving-cutoff check, shifting from 2h to 4h changed both the fitted curve (&lt;2h vs &lt;4h) and the test tasks (&ge;2h vs &ge;4h). Below we hold the test set strictly fixed (&ge;4h, plus &ge;8h as a control), decompose the exact -23.81 pp shift along the unique leakage-free sequential path, and audit the 7 tasks in [120, 240) min (2–4h) one family at a time.
    </p>

    <h3 style="font-size:15px; margin:8px 0 6px;" data-i18n="sec3a_sub">3A. Controlled Fixed-Test-Set Matrix (Fixed &ge;4h Test Set &amp; Fixed &ge;8h Control Test Set)</h3>
    <div class="table-wrap" style="margin-bottom:16px;">
      <table id="fixed-summary-table">
        <thead id="fixed-sum-thead"></thead>
        <tbody id="fixed-sum-tbody"></tbody>
      </table>
    </div>

    <h3 style="font-size:15px; margin:8px 0 6px;" data-i18n="sec3b_sub">3B. Exact Leakage-Free Two-Step Decomposition of the 2h &rarr; 4h Shift (Order-Dependence Note)</h3>
    <div class="callout" id="decomp-note" style="margin-bottom:10px;"></div>
    <div class="table-wrap" style="max-height:360px; overflow-y:auto; margin-bottom:16px;">
      <table id="decomp-table">
        <thead id="decomp-thead"></thead>
        <tbody id="decomp-tbody"></tbody>
      </table>
    </div>

    <div class="two-col">
      <div>
        <h3 style="font-size:15px; margin:4px 0 6px;" data-i18n="sec3c_sub">3C. The 7 Tasks in [120, 240) min (2–4h Local Pass-Rate Trough)</h3>
        <p class="desc" style="margin-bottom:8px;" data-i18n="sec3c_desc">
          All 23 systems evaluated all 7 tasks in 2–4h. Their 23-system official-weighted pass rate is <strong>11.67%</strong>—far below 1–2h (<strong>52.83%</strong>, 11 tasks), 4–8h (<strong>32.41%</strong>, 21–24 tasks), and &ge;8h (<strong>17.94%</strong>, 25–31 tasks). Five of these 7 tasks belong to families absent from &ge;4h, so they remain in Strict Family-Disjoint &lt;4h training.
        </p>
        <div class="table-wrap">
          <table id="pocket-table">
            <thead id="pocket-thead"></thead>
            <tbody id="pocket-tbody"></tbody>
          </table>
        </div>
      </div>
      <div>
        <h3 style="font-size:15px; margin:4px 0 6px;" data-i18n="sec3d_sub">3D. Leave-One-2–4h-Training-Family-Out (LO24FO on Fixed &ge;4h Test)</h3>
        <p class="desc" style="margin-bottom:8px;" data-i18n="sec3d_desc">
          Removing single-item Family F15 (<code>item 44</code>, 120 min, weight 1.0, 0/23 pass) flips the 23-system mean sign from <code>-3.00 pp</code> to <code>+1.41 pp</code> (16+/7&minus;/0=). However, no single family removal restores the &lt;2h regime (<code>+18.60 pp</code>, 22+/1&minus;/0=): all 6 single-family drops keep 7–8 negative systems and MAE 9.93–11.23 pp.
        </p>
        <div class="table-wrap" style="max-height:300px; overflow-y:auto;">
          <table id="lo24-table">
            <thead id="lo24-thead"></thead>
            <tbody id="lo24-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <section class="panel">
    <div class="sec-head">
      <h2 data-i18n="sec4_title">4. Per-System Multi-Cutoff Curve Inspector (&lt;1h, &lt;2h, &lt;4h Main &amp; Strict vs. Fixed &ge;4h Holdout)</h2>
    </div>
    <p class="desc" data-i18n="sec4_desc">
      Compare how fitting on &lt;1h (amber), &lt;2h (green), &lt;4h Main (blue), and &lt;4h Strict Family-Disjoint (purple dashed) bends the extrapolated curve across the fixed &ge;4h holdout zone for any system M01–M23. Notice the sharp 2–4h bin dip between 2h and 4h.
    </p>
    <div class="controls" style="grid-template-columns: minmax(260px, 420px) 1fr;">
      <div class="ctrl">
        <label for="sel-model" data-i18n="lbl_model">Select System (M01–M23)</label>
        <select id="sel-model" onchange="renderCurveInspector()"></select>
      </div>
      <div id="model-detail-note" style="font-size:13px; color:var(--muted); align-self:center;"></div>
    </div>
    <div class="svg-box" id="curve-box"></div>
  </section>

  <section class="panel">
    <div class="sec-head">
      <h2 data-i18n="sec5_title">5. Timing Subgroup Overlap Check, Leave-One-Test-Family-Out &amp; Missingness Scope</h2>
      <span class="stage-pill sp-orig" data-i18n="pill_orig2">Original Plan Diagnostics (With Revised Non-Causal Wording)</span>
    </div>
    <p class="desc" data-i18n="sec5_desc">
      In overlapping reference-duration brackets ([60, 240) min and [240, 1112] min), <code>timing=baseline</code> and <code>timing=estimate</code> tasks exhibit different empirical AI pass rates (30.59% vs 22.34% in 4–18.53h at weighted mean durations 481.3 vs 492.2 min). Because summary counts confound task/source selection with human duration-estimation error, this gap must <strong>not</strong> be attributed causally to either inherent task difficulty or human timing error alone.
    </p>
    <div class="table-wrap" style="margin-bottom:15px;">
      <table id="overlap-table">
        <thead id="ov-thead"></thead>
        <tbody id="ov-tbody"></tbody>
      </table>
    </div>
    <div class="two-col">
      <div>
        <h3 style="font-size:14.5px; margin:0 0 6px;" data-i18n="sec5a_title">5A. Leave-One-Test-Family-Out (37 Families &ge;4h)</h3>
        <div class="table-wrap" style="max-height:270px; overflow-y:auto;">
          <table id="lotfo-table">
            <thead id="lotfo-thead"></thead>
            <tbody id="lotfo-tbody"></tbody>
          </table>
        </div>
      </div>
      <div>
        <h3 style="font-size:14.5px; margin:0 0 6px;" data-i18n="sec5b_title">5B. Missing Evaluations &amp; Common 210-Task Scope</h3>
        <div class="table-wrap" style="max-height:270px; overflow-y:auto;">
          <table id="miss-table">
            <thead id="miss-thead"></thead>
            <tbody id="miss-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <section class="panel">
    <h2 data-i18n="sec6_title">6. Units, Rounding, Scope Boundaries &amp; Public Data Provenance</h2>
    <div class="two-col" style="margin-bottom:14px;">
      <div class="callout" id="bound-left"></div>
      <div class="callout" id="bound-right"></div>
    </div>
    <div class="table-wrap">
      <table id="src-table">
        <thead>
          <tr>
            <th>Upstream File</th>
            <th class="num">Bytes</th>
            <th>SHA-256 Digest</th>
            <th>Public URL</th>
          </tr>
        </thead>
        <tbody id="src-tbody"></tbody>
      </table>
    </div>
  </section>

  <footer data-i18n="footer">
    Offline Reproducible Research Package · Retrospective Holdout Study on METR Time Horizons 1.1 Summary Extracts · Python 3 Stdlib Only
  </footer>
</div>

<script>
const DATA = __PAYLOAD_JSON__;

const I18N = {
  en: {
    eyebrow: "Retrospective Holdout Study · 4 Hours as Original Plan Primary Comparison · METR 1.1",
    title: "Short-Task Duration Curves Do Not Reliably Forecast Long-Task AI Pass Rates, and 7 Mid-Range Tasks Drive the 2h-to-4h Cutoff Flip",
    lead: "Retrospective holdout study on public anonymous summary tables from METR Time Horizons 1.1 (23 AI systems, 228 tasks), with 4 hours (< 240 min training → >= 240 min testing) as the primary comparison specified in the original local analysis plan, followed by clearly labeled post-hoc exploratory fixed-test decompositions of why forecast direction changes across cutoffs.",
    hf_tag: "One Primary Empirical Finding",
    hf_html: "In the original <strong>4-hour primary comparison</strong> (&lt;4h train &rarr; &ge;4h test), 23-system mean error (<code>Pred - Act = -3.00 pp</code>; strict family-disjoint <code>+0.28 pp</code>) looks small only because 15 overpredictions (up to <code>+22.31 pp</code>) cancel against 8 underpredictions (down to <code>-32.24 pp</code>), leaving <strong>MAE = 10.80 pp</strong> (median <code>|error| = 7.79 pp</code>; 10/23 systems exceed 10 pp while 13/23 are within 10 pp, including near-exact counterexamples at <code>+0.04 pp</code> and <code>+0.10 pp</code>). Post-hoc fixed-test decomposition shows that <strong>90.7% (<code>-21.59 pp</code> of <code>-23.81 pp</code>)</strong> of the swing from the 2h split (<code>+20.81 pp</code>, 23+/0&minus;/0=) to the 4h split comes from adding just <strong>7 HCAST training tasks in 2–4h</strong> (<code>11.67%</code> mean pass rate, a local dip below 1–2h <code>52.83%</code> and 4–8h <code>32.41%</code>), while shrinking the test set from &ge;2h to &ge;4h contributes only <strong><code>-2.22 pp</code> (9.3%)</strong>.",
    hl_tag: "One Core Methodological Limitation",
    hl_html: "This is a <strong>retrospective holdout study</strong> based on a local analysis plan (without an external timestamped public registry) applied to already-published METR 1.1 summary counts across 23 systems sharing one 228-task pool—not an unseen test set, not 23 independent experiments, and not generalizable to the broader AI industry. Task <code>minutes</code> measure <strong>human reference completion duration</strong> (not autonomous AI runtime); <code>timing=baseline</code> vs. <code>estimate</code> pass-rate differences confound task/source selection with human duration-estimation error; and out-of-range extrapolation does <strong>not</strong> test whether METR's official full-sample model or <code>p50</code> horizon is right or wrong.",
    kpi1_lbl: "Original Primary (<4h → >=4h)",
    kpi1_sub: "15+ / 8− / 0= · MAE 10.80 pp (median |err| 7.79 pp; 10/23 > 10 pp)",
    kpi2_lbl: "Strict Family-Disjoint (<4h → >=4h)",
    kpi2_sub: "15+ / 8− / 0= · MAE 11.14 pp (11/23 > 10 pp; closest M06 +0.67 pp)",
    kpi3_lbl: "Post-Hoc Fixed >=4h: <2h vs <4h Fit",
    kpi3_sub: "Same >=4h test set: Δtrain = -21.59 pp (90.7% of total -23.81 pp 2h→4h shift)",
    kpi4_lbl: "Sharpest Counterexamples",
    kpi4_sub: "M13 Claude 4.1 Opus & M12 Claude 4 Opus at 4h; M16 (-5.06 pp) under <2h→>=4h",
    sec1_title: "1. Interactive Holdout Explorer: Fixed Test-Set Controls vs. Original Moving Cutoffs",
    sec1_desc: "Forecast error is always Predicted (%) - Actual (%) in percentage points (pp): positive (+, amber) = overprediction, negative (−, blue) = underprediction, zero (=) = tie. Switch between the post-hoc fixed test-set comparisons (holding test tasks strictly constant across training cutoffs) and the original moving-cutoff splits.",
    tab_fixed4: "Post-Hoc Fixed >=4h Test Set (<1h / <2h / <4h Fits)",
    tab_fixed8: "Post-Hoc Fixed >=8h Control (<1h / <2h / <4h / <8h Fits)",
    tab_moving: "Original Moving-Cutoff Splits (4h Primary, 1h, 2h, 8h)",
    lbl_regime: "Model / Baseline Regime",
    lbl_group: "Test Subgroup / Weighting",
    opt_grp_all: "All Evaluated Test Tasks (Official Weight)",
    opt_grp_base: "Measured Human Timing Subgroup (timing = baseline)",
    opt_grp_est: "Estimated Human Timing Subgroup (timing = estimate)",
    opt_grp_fameq: "All Test Tasks (Equal Weight per Task Family)",
    lbl_cohort: "System Scope",
    opt_coh_all: "All 23 Systems (Equal System Weight)",
    opt_coh_noprev: "Exclude Previews (21 Non-Preview Systems)",
    opt_coh_ok: "No High-SE / Sparse-Tail Warning Only (Status = OK)",
    sec2_title: "2. Original Plan Analysis: 4-Hour Primary Comparison, Moving Cutoffs & Baselines",
    pill_orig: "Original Plan Primary & Sensitivity Sequence",
    sec2_desc: "Preserves the exact primary comparison (<4h train → >=4h test) and sensitivity sequence from the original local analysis plan. Note that MAE is the 23-system mean of |Pred - Act|, not a floor exceeded by every system: in the 4h primary specification (MAE = 10.80 pp), 10 of 23 systems have |error| > 10 pp while 13 of 23 lie below 10 pp.",
    sec3_title: "3. Post-Hoc Exploratory Decomposition: Why Did 2h (+20.81 pp, 23/23+) Flip at 4h (-3.00 pp, 15+/8−)?",
    pill_exp: "Post-Hoc Exploratory Analysis (Added After Observing Original Results)",
    sec3_desc: "In the original moving-cutoff check, shifting from 2h to 4h changed both the fitted curve (<2h vs <4h) and the test tasks (>=2h vs >=4h). Below we hold the test set strictly fixed (>=4h, plus >=8h as a control), decompose the exact -23.81 pp shift along the unique leakage-free sequential path, and audit the 7 tasks in [120, 240) min (2–4h) one family at a time.",
    sec3a_sub: "3A. Controlled Fixed-Test-Set Matrix (Fixed >=4h Test Set & Fixed >=8h Control Test Set)",
    sec3b_sub: "3B. Exact Leakage-Free Two-Step Decomposition of the 2h → 4h Shift (Order-Dependence Note)",
    decomp_note_html: "<strong>Exact Decomposition &amp; Order Dependence:</strong> Let <code>E(fit, test)</code> denote <code>Pred - Act</code> (in <code>pp</code>). Moving from 2h to 4h equals <code>E(&lt;4h, &ge;4h) - E(&lt;2h, &ge;2h) = -23.8095 pp</code> (<code>-23.81 pp</code> rounded). Along the <strong>unique leakage-free sequential path</strong> via intermediate holdout state <code>E(&lt;2h, &ge;4h) = +18.5952 pp</code>:<br>• <strong>Test-set change only (<code>&Delta;test = E(&lt;2h, &ge;4h) - E(&lt;2h, &ge;2h)</code>):</strong> <code>-2.2155 pp</code> (<code>-2.22 pp</code>; <strong>9.3%</strong> relative share of the total shift; direction barely moves from 23+/0&minus;/0= to 22+/1&minus;/0=).<br>• <strong>Training-sample change only (<code>&Delta;train = E(&lt;4h, &ge;4h) - E(&lt;2h, &ge;4h)</code>):</strong> <code>-21.5940 pp</code> (<code>-21.59 pp</code>; <strong>90.7%</strong> relative share of the total shift; negative on all 23/23 systems, flipping 7 systems from positive to negative).<br>• <em>Why order matters:</em> A two-factor sequential decomposition is algebraically path-dependent, and the reverse path via <code>(&lt;4h, &ge;2h)</code> is <strong>inadmissible</strong> because scoring a <code>&lt;4h</code> model on <code>&ge;2h</code> leaks its own <code>[120, 240)</code> min training tasks into the holdout evaluation.",
    sec3c_sub: "3C. The 7 Tasks in [120, 240) min (2–4h Local Pass-Rate Trough)",
    sec3c_desc: "All 23 systems evaluated all 7 tasks in 2–4h. Their 23-system official-weighted pass rate is 11.67%—far below 1–2h (52.83%, 11 tasks), 4–8h (32.41%, 21–24 tasks), and >=8h (17.94%, 25–31 tasks). Five of these 7 tasks belong to families absent from >=4h, so they remain in Strict Family-Disjoint <4h training.",
    sec3d_sub: "3D. Leave-One-2–4h-Training-Family-Out (LO24FO on Fixed >=4h Test)",
    sec3d_desc: "Removing single-item Family F15 (item 44, 120 min, weight 1.0, 0/23 pass) flips the 23-system mean sign from -3.00 pp to +1.41 pp (16+/7−/0=). However, no single family removal restores the <2h regime (+18.60 pp, 22+/1−/0=): all 6 single-family drops keep 7–8 negative systems and MAE 9.93–11.23 pp.",
    sec4_title: "4. Per-System Multi-Cutoff Curve Inspector (<1h, <2h, <4h Main & Strict vs. Fixed >=4h Holdout)",
    sec4_desc: "Compare how fitting on <1h (amber), <2h (green), <4h Main (blue), and <4h Strict Family-Disjoint (purple dashed) bends the extrapolated curve across the fixed >=4h holdout zone for any system M01–M23. Notice the sharp 2–4h bin dip between 2h and 4h.",
    lbl_model: "Select System (M01–M23)",
    sec5_title: "5. Timing Subgroup Overlap Check, Leave-One-Test-Family-Out & Missingness Scope",
    pill_orig2: "Original Plan Diagnostics (With Revised Non-Causal Wording)",
    sec5_desc: "In overlapping reference-duration brackets ([60, 240) min and [240, 1112] min), timing=baseline and timing=estimate tasks show different empirical AI pass rates (30.59% vs 22.34% in 4–18.53h at weighted mean durations 481.3 vs 492.2 min). Because summary counts confound unobserved task/source characteristics with human duration-estimation noise, this gap cannot be attributed causally to either inherent task difficulty or human timing error alone.",
    sec5a_title: "5A. Leave-One-Test-Family-Out (37 Families >=4h)",
    sec5b_title: "5B. Missing Evaluations & Common 210-Task Scope",
    sec6_title: "6. Units, Rounding, Scope Boundaries & Public Data Provenance",
    bound_left_html: "<h3>Units, Rounding &amp; Distributional Precision</h3><ul><li><strong>Percentage points (<code>pp</code>) vs. percentages (<code>%</code>):</strong> Pass rates are expressed in <code>%</code>; forecast errors (<code>Pred - Act</code>) and <code>MAE</code> are differences between percentages expressed in <code>pp</code>; relative shares (such as <code>90.7%</code> = <code>-21.5940 / -23.8095</code>) are explicitly labeled as relative shares.</li><li><strong>Exact vs. rounded sums:</strong> All decompositions are computed in unrounded IEEE-754 double precision (exact identity <code>-2.2155 + (-21.5940) = -23.8095 pp</code>, and <code>-2.22 + (-21.59) = -23.81 pp</code> at 2 decimals).</li><li><strong>MAE is an average, not a universal lower bound:</strong> At 4h primary, <code>MAE = 10.80 pp</code> and median <code>|error| = 7.79 pp</code>; 13 of 23 systems have <code>|error| &lt; 10 pp</code> (down to <code>0.04 pp</code>), while 10 exceed <code>10 pp</code>.</li></ul>",
    bound_right_html: "<h3>Strict Scope &amp; Non-Claim Boundaries</h3><ul><li><strong>Retrospective local plan:</strong> This study had a local analysis plan (4h primary) without an external public registry; Fixed &ge;4h / &ge;8h and LO24FO checks are post-hoc exploratory follow-ups after viewing initial results.</li><li><strong>Human reference duration &amp; summary counts:</strong> <code>minutes</code> is human reference completion time, not autonomous AI runtime; AI pass rates come from aggregated <code>wins / runs</code> counts.</li><li><strong>Observational confounding of timing labels:</strong> Differences between <code>baseline</code> and <code>estimate</code> tasks cannot be assigned solely to inherent task difficulty or solely to duration estimation error.</li><li><strong>No industry-wide or official-metric claims:</strong> Results apply only to these 23 systems on the shared 228-task METR 1.1 pool (not independent experiments, not the whole AI industry) and do <strong>not</strong> imply METR's official full-sample curve or <code>p50</code> metric is miscalculated.</li></ul>",
    footer: "Offline Reproducible Research Package · Retrospective Holdout Study on METR Time Horizons 1.1 Summary Extracts · Python 3 Stdlib Only"
  },
  zh: {
    eyebrow: "回顾性留出研究 · 4 小时为原方案指定主比较 · METR 1.1 公开汇总",
    title: "短任务耗时曲线难以稳健预报长任务通过率，且 2–4 小时区间的 7 道训练题主导了 2h→4h 切点方向翻转",
    lead: "基于 METR Time Horizons 1.1 公开匿名汇总计数（23 个 AI 系统、228 道任务）的回顾性留出研究：以 4 小时（< 240 分钟训练 → >= 240 分钟测试）作为原本地分析方案指定的主比较，并在看到原切点结果后增补明确标注的事后探索性固定测试集对照分解，定位切点移动时偏差方向翻转的来源。",
    hf_tag: "一条主要实证发现",
    hf_html: "在原方案指定的 <strong>4 小时主比较</strong>（&lt;4h 训练 &rarr; &ge;4h 测试）下，23 系统等权平均偏差（<code>预测 - 实际 = -3.00 个百分点 [pp]</code>；严格留族版 <code>+0.28 pp</code>）看似接近零，实因 15 个高估系统（最高 <code>+22.31 pp</code>）与 8 个低估系统（最低 <code>-32.24 pp</code>）正负相消；平均绝对误差 <strong>MAE = 10.80 pp</strong>（绝对误差中位数 <code>7.79 pp</code>；23 个系统中 10 个超过 10 pp、13 个低于 10 pp，含 <code>+0.04 pp</code> 与 <code>+0.10 pp</code> 的近零误差反例）。事后探索性固定测试集分解进一步揭示：从 2h 切点（<code>+20.81 pp</code>，23 正 / 0 负 / 0 平）到 4h 切点总计 <code>-23.81 pp</code> 的变化中，<strong>相对占比 90.7%（<code>-21.59 pp</code>）</strong>源于向训练集新纳入 <strong>2–4 小时区间的 7 道 HCAST 题</strong>（23 系统加权通过率仅 <code>11.67%</code>，显著低于 1–2h 的 <code>52.83%</code> 与 4–8h 的 <code>32.41%</code>），而测试集从 &ge;2h 收缩至 &ge;4h 仅贡献 <strong><code>-2.22 pp</code>（相对占比 9.3%）</strong>。",
    hl_tag: "一条核心方法学限制",
    hl_html: "本研究属于<strong>回顾性留出研究</strong>（仅有本地分析计划、无可核实的事前公开登记），在已公开的 METR 1.1 汇总计数上做事后切分，23 个系统共享同一套 228 题池——既非未见新题测试或 23 次独立实验，也<strong>不得外推至全行业</strong>。任务时长为<strong>人类参考耗时</strong>而非机器自主连续运行时长；<code>timing=baseline</code>（实际计时）与 <code>estimate</code>（估计时长）两组的成绩差异同时混杂任务来源特征与人类估时误差，<strong>不能归因为任务固有难度或单一估时误差</strong>；检验区间外截断外推亦<strong>不能证明 METR 官方全样本模型或 <code>p50</code> 指标算错</strong>。",
    kpi1_lbl: "原方案主比较 (<4h → >=4h)",
    kpi1_sub: "15 正 / 8 负 / 0 平 · MAE 10.80 pp（中位绝对误差 7.79 pp；10/23 超 10 pp）",
    kpi2_lbl: "严格留族版 (<4h → >=4h)",
    kpi2_sub: "15 正 / 8 负 / 0 平 · MAE 11.14 pp（11/23 超 10 pp；最准 M06 +0.67 pp）",
    kpi3_lbl: "事后固定 >=4h 测试集：<2h 对比 <4h 拟合",
    kpi3_sub: "同一 >=4h 测试集：仅加 7 道训练题使均值下移 -21.59 pp（占总变化 90.7%）",
    kpi4_lbl: "关键反例系统",
    kpi4_sub: "4h 主口径 M13 (+0.04 pp)、M12 (+0.10 pp)；<2h→>=4h 唯一负值 M16 (-5.06 pp)",
    sec1_title: "1. 交互式留出对照面板：事后固定测试集对照 vs. 原方案移动切点",
    sec1_desc: "全页误差统一定义为「预测通过率 (%) - 实录通过率 (%)」，单位为百分点（pp）：正值（+，琥珀色）代表高估，负值（−，蓝色）代表低估，零（=）代表平局。可在下方自由切换“事后固定 >=4h 测试集”、“事后固定 >=8h 对照测试集”与“原方案移动切点（4h 主比较及 1h/2h/8h）”。",
    tab_fixed4: "事后探索：固定 >=4h 测试集 (<1h / <2h / <4h 拟合对照)",
    tab_fixed8: "事后探索：固定 >=8h 对照集 (<1h / <2h / <4h / <8h 拟合对照)",
    tab_moving: "原方案口径：移动切点 (4h 主比较, 1h, 2h, 8h)",
    lbl_regime: "拟合模型 / 基线口径",
    lbl_group: "测试子组 / 任务加权方式",
    opt_grp_all: "全部已测测试题（官方任务权重）",
    opt_grp_base: "人类实际计时测试组（timing = baseline）",
    opt_grp_est: "人类估计时长测试组（timing = estimate）",
    opt_grp_fameq: "全部测试题（按测试任务族等权 1/F）",
    lbl_cohort: "系统范围筛选",
    opt_coh_all: "全部 23 个系统（按系统等权）",
    opt_coh_noprev: "排除预览版（21 个非预览系统）",
    opt_coh_ok: "仅无高标准误/稀疏尾部预警系统（状态 OK）",
    sec2_title: "2. 原方案分析结果：4 小时主比较、移动切点与简单基线（保留原顺序）",
    pill_orig: "原方案指定主比较与原定敏感性序列",
    sec2_desc: "完整保留原本地分析方案的 4 小时主比较（<4h 训练 → >=4h 测试）及原定敏感性检验顺序。注意 MAE（10.80 pp）是 23 个系统绝对误差的算术平均值，并非所有系统都超过该值：在 4h 主口径下，10 个系统绝对误差 > 10 pp，其余 13 个系统均 < 10 pp（最低仅 0.04 pp）。",
    sec3_title: "3. 事后探索性分解：为何原 2h 切点（+20.81 pp, 23/23 高估）到 4h（-3.00 pp, 15 正/8 负）方向改变？",
    pill_exp: "看到原结果后提出的探索性分析（不替代 4 小时主口径）",
    sec3_desc: "原移动切点从 2h 变为 4h 时，同时改变了拟合样本（<2h → <4h）和测试任务（>=2h → >=4h）。本节固定相同的 >=4h 实录测试集（并以固定 >=8h 测试集作对照），沿唯一不泄漏训练题的顺序路径精确拆分两项差值，并逐一检验去掉单个 2–4 小时训练任务族的影响。",
    sec3a_sub: "3A. 固定测试集受控对照表（固定 >=4h 测试集 与 固定 >=8h 对照测试集）",
    sec3b_sub: "3B. 原 2h → 4h 切点变化的零泄漏两步精确分解（含顺序依赖说明）",
    decomp_note_html: "<strong>两步分解恒等式与顺序依赖说明：</strong>记 <code>E(拟合集, 测试集)</code> 为预测减实际差值（单位：百分点 <code>pp</code>）。原 2h→4h 移动切点总变化为 <code>E(&lt;4h, &ge;4h) - E(&lt;2h, &ge;2h) = -23.8095 pp</code>（保留两位小数为 <code>-23.81 pp</code>）。通过合法留出中间态 <code>E(&lt;2h, &ge;4h) = +18.5952 pp</code> 拆分：<br>• <strong>仅改变测试集（<code>&Delta;test = E(&lt;2h, &ge;4h) - E(&lt;2h, &ge;2h)</code>，固定 &lt;2h 模型）：</strong><code>-2.2155 pp</code>（<code>-2.22 pp</code>，占总变化相对比例 <strong>9.3%</strong>；系统正/负/平局从 23/0/0 微调为 22/1/0）。<br>• <strong>仅改变拟合样本（<code>&Delta;train = E(&lt;4h, &ge;4h) - E(&lt;2h, &ge;4h)</code>，固定 &ge;4h 测试集）：</strong><code>-21.5940 pp</code>（<code>-21.59 pp</code>，占总变化相对比例 <strong>90.7%</strong>；23/23 个系统全数下移，其中 7 个系统由正翻负）。<br>• <em>顺序依赖与防泄漏约束：</em>双因素顺序分解在代数上具有路径依赖性；但另一条先改模型再改测试集的路径需经过中间态 <code>(&lt;4h, &ge;2h)</code>，这会把 <code>[120, 240)</code> 分钟的训练题放进 <code>&ge;2h</code> 留出评分导致训练集泄漏，因此在严格留出规则下不可采纳。",
    sec3c_sub: "3C. [120, 240) 分钟（2–4 小时）区间的 7 道训练题局部低谷",
    sec3c_desc: "全部 23 个系统均完整评测了 2–4h 区间的全部 7 道 HCAST 题（无缺测）。这 7 道题的 23 系统加权实录通过率仅为 11.67%——显著低于相邻的 1–2h（52.83%，11 题）、4–8h（32.41%，21–24 题）以及 >=8h（17.94%，25–31 题）。且其中 5 道题所属任务族未出现在 >=4h 测试集中，故在严格留族版 <4h 训练中依然保留。",
    sec3d_sub: "3D. 每次只去掉一个 2–4 小时训练任务族（LO24FO，固定 >=4h 测试集）",
    sec3d_desc: "仅去掉单题族 F15（item 44，120 分钟，权重 1.0，23 系统通过率 0%）即可使 23 系统均值符号由 -3.00 pp 翻转为 +1.41 pp（16 正 / 7 负 / 0 平）；但每次只去掉任何一个 2–4h 任务族都不会回到 <2h 模型的普遍高估状态（+18.60 pp，22 正 / 1 负），6 次单族剔除均保留 7–8 个低估系统且 MAE 维持在 9.93–11.23 pp。",
    sec4_title: "4. 单系统多切点拟合曲线检视器（同一系统 <1h、<2h、<4h 主口径与严格留族版对比）",
    sec4_desc: "选择任意系统（M01–M23），在同一张图上观察 <1h（琥珀色）、<2h（绿色）、<4h 主口径（蓝色）与 <4h 严格留族版（紫色虚线）四条拟合曲线如何穿越固定 >=4h 留出测试区，以及 2–4h 实录分档的明显下凹。",
    lbl_model: "选择系统（M01–M23）",
    sec5_title: "5. 参考耗时重叠段分组核查、逐一剔除测试任务族与缺测计分范围",
    pill_orig2: "原方案诊断分析（已修正因果归因措辞）",
    sec5_desc: "在参考耗时重叠区间（[60, 240) 分钟与 [240, 1112] 分钟）内，timing=baseline（实际计时）与 timing=estimate（估计时长）两组的实录 AI 通过率存在差异（如 4–18.53h 段在加权平均耗时 481.3 与 492.2 分钟几乎一致时分别为 30.59% 与 22.34%）。由于汇总计数无法分离未观测任务/来源特征与人类估时误差，该差异不能归因为任务固有难度，也不能单独归因为估时偏差。",
    sec5a_title: "5A. 逐一剔除 >=4h 测试任务族（37 个测试族）",
    sec5b_title: "5B. 缺测记录与 23 系统共同 210 题统一计分范围",
    sec6_title: "6. 数值舍入、单位区分、方法学边界与公开数据溯源",
    bound_left_html: "<h3>数字舍入、百分点与均值分布说明</h3><ul><li><strong>严格区分百分点（<code>pp</code>）、百分比（<code>%</code>）与相对占比：</strong>通过率水平以百分比（<code>%</code>）表示；预测减实际差值与 <code>MAE</code> 为两个百分比之差，统一以<strong>百分点（<code>pp</code>）</strong>表示；分解贡献占比（如 <code>-21.5940 / -23.8095 = 90.7%</code>）明确标为相对占比。</li><li><strong>双精度计算与展示舍入：</strong>全部分解在未舍入双精度浮点下严格相加（<code>-2.2155 + (-21.5940) = -23.8095 pp</code>，保留两位小数亦严格满足 <code>-2.22 + (-21.59) = -23.81 pp</code>）。</li><li><strong>MAE 不代表所有系统均超此值：</strong>4h 主口径 <code>MAE = 10.80 pp</code> 为算术均值，中位绝对误差为 <code>7.79 pp</code>；23 个系统中有 13 个绝对误差低于 10 pp（最低 <code>0.04 pp</code>），10 个超过 10 pp。</li></ul>",
    bound_right_html: "<h3>严格的研究边界与非声称条款</h3><ul><li><strong>回顾性留出定位：</strong>本项目仅有本地分析计划（4 小时为原方案指定主比较），无可核实的事前公开登记；固定 &ge;4h/&ge;8h 测试集对照与 2–4h 逐族剔除均为看到原结果后提出的探索性分析。</li><li><strong>参考耗时与汇总计数：</strong><code>minutes</code> 为人类参考耗时而非机器连续自主运行时长；AI 成绩取自公开汇总计数 <code>wins / runs</code>。</li><li><strong>不作因果归因与全行业推断：</strong>不把 <code>baseline</code> 与 <code>estimate</code> 组间差异归因为任务固有难度；结论仅限 METR 1.1 这 23 个共享题库系统，不推断全行业，亦绝不声称 METR 官方全样本模型或 <code>p50</code> 算错。</li></ul>",
    footer: "独立离线可复现研究交付包 · 基于 METR Time Horizons 1.1 公开匿名汇总的回顾性留出研究 · 仅使用 Python 3 标准库"
  }
};

let CUR_LANG = (location.hash === "#zh") ? "zh" : "en";
let EXP_MODE = "fixed4"; // 'fixed4' | 'fixed8' | 'moving'

function t(enStr, zhStr) {
  return CUR_LANG === "zh" ? zhStr : enStr;
}

function fmtSigned(v) {
  return (v >= 0 ? "+" : "") + v.toFixed(2);
}

function populateModeDropdowns() {
  const selSplit = document.getElementById("sel-split");
  const selReg = document.getElementById("sel-regime");
  const lblSplit = document.getElementById("lbl-split");
  const prevSplit = selSplit.value;
  const prevReg = selReg.value;

  if (EXP_MODE === "fixed4") {
    lblSplit.textContent = t("Training Cutoff (Evaluated on Fixed >=4h Test Set)", "拟合训练上限（固定同一 >=4h 测试集评分）");
    selSplit.innerHTML = [
      ["fit_lt_1h", t("Fit < 1h (<60m) → Fixed Test >= 4h", "用 < 1 小时 (<60m) 拟合 → 固定 >= 4 小时测试")],
      ["fit_lt_2h", t("Fit < 2h (<120m) → Fixed Test >= 4h", "用 < 2 小时 (<120m) 拟合 → 固定 >= 4 小时测试")],
      ["fit_lt_4h", t("Fit < 4h (<240m) → Fixed Test >= 4h (Matches Primary)", "用 < 4 小时 (<240m) 拟合 → 固定 >= 4 小时测试（同原主比较）")]
    ].map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
    selSplit.value = ["fit_lt_1h", "fit_lt_2h", "fit_lt_4h"].includes(prevSplit) ? prevSplit : "fit_lt_2h";

    selReg.innerHTML = [
      ["main", t("Main Short-Task Logistic Fit", "主口径短题加权 Logistic 拟合")],
      ["strict", t("Strict Family-Disjoint (Drop Shared >=4h Test Families)", "严格留族拟合（删去与固定 >=4h 测试集同族的训练题）")]
    ].map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
    selReg.value = ["main", "strict"].includes(prevReg) ? prevReg : "main";
  } else if (EXP_MODE === "fixed8") {
    lblSplit.textContent = t("Training Cutoff (Evaluated on Fixed >=8h Control Set)", "拟合训练上限（固定同一 >=8h 对照集评分）");
    selSplit.innerHTML = [
      ["fit_lt_1h", t("Fit < 1h (<60m) → Fixed Test >= 8h", "用 < 1 小时 (<60m) 拟合 → 固定 >= 8 小时对照")],
      ["fit_lt_2h", t("Fit < 2h (<120m) → Fixed Test >= 8h", "用 < 2 小时 (<120m) 拟合 → 固定 >= 8 小时对照")],
      ["fit_lt_4h", t("Fit < 4h (<240m) → Fixed Test >= 8h", "用 < 4 小时 (<240m) 拟合 → 固定 >= 8 小时对照")],
      ["fit_lt_8h", t("Fit < 8h (<480m) → Fixed Test >= 8h", "用 < 8 小时 (<480m) 拟合 → 固定 >= 8 小时对照")]
    ].map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
    selSplit.value = ["fit_lt_1h", "fit_lt_2h", "fit_lt_4h", "fit_lt_8h"].includes(prevSplit) ? prevSplit : "fit_lt_4h";

    selReg.innerHTML = [
      ["main", t("Main Short-Task Logistic Fit", "主口径短题加权 Logistic 拟合")],
      ["strict", t("Strict Family-Disjoint (Drop Shared >=8h Test Families)", "严格留族拟合（删去与固定 >=8h 测试集同族的训练题）")]
    ].map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
    selReg.value = ["main", "strict"].includes(prevReg) ? prevReg : "main";
  } else {
    lblSplit.textContent = t("Original Moving Cutoff (Train < T → Test >= T)", "原方案移动切点（< T 训练 → >= T 测试）");
    selSplit.innerHTML = [
      ["4h_primary", t("4 Hours / 240 min (Original Plan Primary Comparison)", "4 小时 / 240 分钟（原方案指定主比较）")],
      ["1h_moving", t("1 Hour / 60 min (Original Moving Cutoff)", "1 小时 / 60 分钟（原移动切点）")],
      ["2h_moving", t("2 Hours / 120 min (Original Moving Cutoff)", "2 小时 / 120 分钟（原移动切点）")],
      ["8h_moving", t("8 Hours / 480 min (Original Moving Cutoff)", "8 小时 / 480 分钟（原移动切点）")]
    ].map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
    selSplit.value = ["4h_primary", "1h_moving", "2h_moving", "8h_moving"].includes(prevSplit) ? prevSplit : "4h_primary";

    selReg.innerHTML = [
      ["main", t("Main Short-Task Logistic Fit", "主口径短题加权 Logistic 拟合")],
      ["strict", t("Strict Family-Disjoint Logistic Fit", "严格留族短题 Logistic 拟合")],
      ["naive1", t("Simple Baseline 1: Top Training Octave [T/2, T)", "简单基线 1：训练集最长倍频程均值 [T/2, T)")],
      ["naive2", t("Simple Baseline 2: Top 2-Octave Tail [T/4, T)", "简单基线 2：训练集顶部两档均值 [T/4, T)")]
    ].map(([v, l]) => `<option value="${v}">${l}</option>`).join("");
    selReg.value = ["main", "strict", "naive1", "naive2"].includes(prevReg) ? prevReg : "main";
  }
}

function setExplorerMode(mode) {
  EXP_MODE = mode;
  document.getElementById("tab-fixed4").classList.toggle("active", mode === "fixed4");
  document.getElementById("tab-fixed8").classList.toggle("active", mode === "fixed8");
  document.getElementById("tab-moving").classList.toggle("active", mode === "moving");
  populateModeDropdowns();
  renderExplorer();
}

function extractMetrics(r, regime, group, isFixedMode) {
  let act = parseFloat(r.main_actual_pct);
  if (group === "baseline") act = parseFloat(r.baseline_actual_pct);
  else if (group === "estimate") act = parseFloat(r.estimate_actual_pct);
  else if (group === "fameq") act = parseFloat(r.fameq_actual_pct);

  let pred = parseFloat(r.main_pred_pct);
  if (regime === "main") {
    if (group === "baseline") pred = parseFloat(r.baseline_pred_pct);
    else if (group === "estimate") pred = parseFloat(r.estimate_pred_pct);
    else if (group === "fameq") pred = parseFloat(r.fameq_pred_pct);
    else pred = parseFloat(r.main_pred_pct);
  } else if (regime === "strict") {
    if (group === "baseline") pred = parseFloat(r.strict_baseline_pred_pct);
    else if (group === "estimate") pred = parseFloat(r.strict_estimate_pred_pct);
    else if (group === "fameq") pred = parseFloat(r.strict_fameq_pred_pct);
    else pred = parseFloat(r.strict_pred_pct);
  } else if (regime === "naive1") {
    pred = parseFloat(r.naive_top_octave_pred_pct);
  } else if (regime === "naive2") {
    pred = parseFloat(r.naive_top_2oct_pred_pct);
  }
  const err = pred - act;
  const absErr = Math.abs(err);
  const dir = err > 1e-6 ? "OVER" : (err < -1e-6 ? "UNDER" : "TIE");
  const testAllCol = isFixedMode ? r.fixed_test_items : r.test_all_items;
  const testFamCol = isFixedMode ? r.fixed_test_fams : r.test_all_fams;
  const testBaseCol = isFixedMode ? r.fixed_test_baseline_items : r.test_baseline_items;
  const testEstCol = isFixedMode ? r.fixed_test_estimate_items : r.test_estimate_items;
  const nTest = group === "baseline" ? parseInt(testBaseCol, 10)
              : (group === "estimate" ? parseInt(testEstCol, 10) : parseInt(testAllCol, 10));
  return { pred, act, err, absErr, dir, nTest, nTestFams: testFamCol };
}

function renderExplorer() {
  const splitVal = document.getElementById("sel-split").value;
  const regime = document.getElementById("sel-regime").value;
  const group = document.getElementById("sel-group").value;
  const cohort = document.getElementById("sel-cohort").value;
  const isFixed = (EXP_MODE === "fixed4" || EXP_MODE === "fixed8");

  let rows = [];
  if (EXP_MODE === "fixed4") {
    rows = DATA.fixed_systems.filter(r => r.fixed_test_id === "fixed_test_ge_4h" && r.fit_id === splitVal);
  } else if (EXP_MODE === "fixed8") {
    rows = DATA.fixed_systems.filter(r => r.fixed_test_id === "fixed_test_ge_8h" && r.fit_id === splitVal);
  } else {
    rows = DATA.systems.filter(r => r.cutoff_id === splitVal);
  }

  if (cohort === "noprev") {
    rows = rows.filter(r => r.is_preview === "NO");
  } else if (cohort === "okonly") {
    rows = rows.filter(r => (regime === "strict" ? r.fit_strict_status : r.fit_main_status) === "OK");
  }

  // Scope banner explaining common test item sets clearly
  const sb = document.getElementById("scope-banner");
  if (EXP_MODE === "fixed4") {
    sb.innerHTML = t(
      "<strong>Post-Hoc Exploratory Fixed &ge;4h Test Set Scope:</strong> Every system is scored on its <strong>exact same &ge;240 min test tasks</strong> across the &lt;1h, &lt;2h, and &lt;4h fits (19 full-scope systems: <strong>55 tasks / 37 families</strong> [15 baseline, 40 estimate]; M01: 47/33, M06: 50/34, M07: 46/32, M08: 54/37; <strong>1,242 system-task evaluations total</strong>; zero training items ever enter test scoring).",
      "<strong>事后探索性固定 &ge;4h 测试集共同题集说明：</strong>在 &lt;1h、&lt;2h、&lt;4h 三种拟合下，每个系统均在其<strong>完全相同的 &ge;240 分钟实录测试题集</strong>上评分（19 个全量系统均为 <strong>55 题 / 37 族</strong>［15 道 baseline、40 道 estimate］；缺测早期系统 M01 为 47 题/33 族、M06 为 50 题/34 族、M07 为 46 题/32 族、M08 为 54 题/37 族；合计 <strong>1,242 条系统-测试题评分</strong>，零训练题进入留出评分）。"
    );
  } else if (EXP_MODE === "fixed8") {
    sb.innerHTML = t(
      "<strong>Post-Hoc Exploratory Fixed &ge;8h Control Test Set Scope:</strong> Every system is scored on its <strong>exact same &ge;480 min test tasks</strong> across the &lt;1h, &lt;2h, &lt;4h, and &lt;8h fits (19 full-scope systems: <strong>31 tasks / 23 families</strong> [5 baseline, 26 estimate]; M01: 26/20, M06: 28/21, M07: 25/19, M08: 30/23; <strong>696 system-task evaluations total</strong>).",
      "<strong>事后探索性固定 &ge;8h 对照测试集共同题集说明：</strong>在 &lt;1h、&lt;2h、&lt;4h、&lt;8h 四种拟合下，每个系统均在其<strong>完全相同的 &ge;480 分钟实录测试题集</strong>上评分（19 个全量系统均为 <strong>31 题 / 23 族</strong>［5 道 baseline、26 道 estimate］；M01 为 26/20、M06 为 28/21、M07 为 25/19、M08 为 30/23；合计 <strong>696 条系统-测试题评分</strong>）。"
    );
  } else {
    sb.innerHTML = t(
      "<strong>Original Plan Moving-Cutoff Scope:</strong> Changing a moving cutoff <code>T</code> changes <strong>both</strong> the training sample (<code>&lt; T</code>) and the test tasks (<code>&ge; T</code>) simultaneously. Here <strong>4 Hours (240 min)</strong> is the primary comparison specified in the original local plan; 1h, 2h, and 8h are original moving-cutoff sensitivity checks.",
      "<strong>原方案移动切点题集说明：</strong>移动切点 <code>T</code> 会<strong>同时改变</strong>拟合训练样本（<code>&lt; T</code>）与测试题集（<code>&ge; T</code>）。其中 <strong>4 小时（240 分钟）</strong>为原方案指定主比较，1h、2h、8h 为原方案移动切点敏感性对照。"
    );
  }

  const enriched = rows.map(r => ({ r, m: extractMetrics(r, regime, group, isFixed) }));
  const n = enriched.length;
  const meanPred = enriched.reduce((s, x) => s + x.m.pred, 0) / n;
  const meanAct = enriched.reduce((s, x) => s + x.m.act, 0) / n;
  const meanErr = enriched.reduce((s, x) => s + x.m.err, 0) / n;
  const sortedErr = enriched.map(x => x.m.err).sort((a, b) => a - b);
  const sortedAbs = enriched.map(x => x.m.absErr).sort((a, b) => a - b);
  const medErr = (n % 2 === 1) ? sortedErr[(n - 1) / 2] : 0.5 * (sortedErr[n / 2 - 1] + sortedErr[n / 2]);
  const medAbs = (n % 2 === 1) ? sortedAbs[(n - 1) / 2] : 0.5 * (sortedAbs[n / 2 - 1] + sortedAbs[n / 2]);
  const mae = enriched.reduce((s, x) => s + x.m.absErr, 0) / n;
  const nPos = enriched.filter(x => x.m.err > 1e-6).length;
  const nNeg = enriched.filter(x => x.m.err < -1e-6).length;
  const nTie = n - nPos - nNeg;
  const nGtMae = enriched.filter(x => x.m.absErr > mae).length;
  const bestCal = enriched.slice().sort((a, b) => a.m.absErr - b.m.absErr)[0];

  const strip = document.getElementById("live-strip");
  const stats = [
    [t("Systems (Equal Weight)", "参评系统数（等权）"), `${n}`, t("Shared 228-task pool", "共享 228 题池")],
    [t("Mean Pred / Actual", "平均预测 / 实录"), `${meanPred.toFixed(2)}% / ${meanAct.toFixed(2)}%`, t("Pass rate (%)", "通过率 (%)")],
    [t("Mean (Pred - Act)", "平均偏差 (预测-实际)"), `${fmtSigned(meanErr)} pp`, t(`Median ${fmtSigned(medErr)} pp`, `中位数 ${fmtSigned(medErr)} pp`)],
    [t("Mean Abs Error (MAE)", "平均绝对误差 MAE"), `${mae.toFixed(2)} pp`, t(`${nGtMae}/${n} > MAE; med |err| ${medAbs.toFixed(2)} pp`, `${nGtMae}/${n} 个超均值；中位 ${medAbs.toFixed(2)} pp`)],
    [t("Pos / Neg / Tie (+/−/=)", "正 / 负 / 平局个数"), `${nPos} / ${nNeg} / ${nTie}`, t("Over / Under / Tie", "高估 / 低估 / 平局")],
    [t("Closest Counterexample", "最小偏差反例"), `M${String(bestCal.r.model).padStart(2,"0")} (${fmtSigned(bestCal.m.err)} pp)`, bestCal.r.name.replace(" (Inspect)", "")]
  ];
  strip.innerHTML = stats.map(([k, v, s]) => `<div class="mini-stat"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`).join("");

  // SVG Dumbbell plot
  const rowH = 23;
  const padT = 32, padB = 26, padL = 225, padR = 122;
  const plotW = 610;
  const svgW = padL + plotW + padR;
  const svgH = padT + n * rowH + padB;
  const xPos = pct => padL + (Math.max(0, Math.min(100, pct)) / 100) * plotW;

  let svg = `<svg viewBox="0 0 ${svgW} ${svgH}" width="100%" style="min-width:820px; display:block; font-family:inherit;">`;
  svg += `<circle cx="${padL}" cy="13" r="4.8" fill="#0f172a"/><text x="${padL+10}" y="17" font-size="11.5" fill="#334155">${t("Actual Pass Rate (%)", "测试题实录通过率 (%)")}</text>`;
  svg += `<circle cx="${padL+185}" cy="13" r="4.8" fill="#d97706"/><text x="${padL+195}" y="17" font-size="11.5" fill="#334155">${t("Forecast > Actual (+ pp)", "预测高估 (+ pp)")}</text>`;
  svg += `<circle cx="${padL+365}" cy="13" r="4.8" fill="#0284c7"/><text x="${padL+375}" y="17" font-size="11.5" fill="#334155">${t("Forecast < Actual (− pp)", "预测低估 (− pp)")}</text>`;

  for (let gx = 0; gx <= 100; gx += 20) {
    const xp = xPos(gx);
    svg += `<line x1="${xp}" y1="${padT - 6}" x2="${xp}" y2="${padT + n * rowH}" stroke="#e2e8f0" stroke-width="1"/>`;
    svg += `<text x="${xp}" y="${padT + n * rowH + 17}" font-size="11" fill="#64748b" text-anchor="middle">${gx}%</text>`;
  }

  enriched.forEach((item, idx) => {
    const y = padT + idx * rowH + 11;
    const r = item.r;
    const m = item.m;
    const xa = xPos(m.act);
    const xp = xPos(m.pred);
    const col = m.err > 1e-6 ? "#d97706" : (m.err < -1e-6 ? "#0284c7" : "#64748b");
    const label = `M${String(r.model).padStart(2,"0")} ${r.name.replace(" (Inspect)", "")}`;
    svg += `<line x1="${padL}" y1="${y}" x2="${padL + plotW}" y2="${y}" stroke="#f8fafc" stroke-width="${rowH - 2}"/>`;
    svg += `<text x="${padL - 10}" y="${y + 4}" font-size="11.5" fill="#0f172a" text-anchor="end">${label}</text>`;
    svg += `<line x1="${xa}" y1="${y}" x2="${xp}" y2="${y}" stroke="${col}" stroke-width="2.4"/>`;
    svg += `<circle cx="${xa}" cy="${y}" r="4.2" fill="#0f172a"/>`;
    svg += `<circle cx="${xp}" cy="${y}" r="4.4" fill="${col}"/>`;
    svg += `<text x="${padL + plotW + 10}" y="${y + 4}" font-size="11.5" font-weight="700" fill="${col}">${fmtSigned(m.err)} pp</text>`;
  });
  svg += `</svg>`;
  document.getElementById("dumbbell-box").innerHTML = svg;

  // Per-system table
  document.getElementById("sys-thead").innerHTML = `<tr>
    <th>ID</th>
    <th>${t("System", "系统名称")}</th>
    <th>${t("Date", "日期")}</th>
    <th class="num">${t("Train (Fams)", "训练题(族)")}</th>
    <th class="num">${t("Shared-Fam Dropped", "删同族短题")}</th>
    <th class="num">${t("Test (Fams)", "测试题(族)")}</th>
    <th class="num">${t("Test Miss", "测试缺测")}</th>
    <th>${t("Fit Status & Slope b1 (SE)", "拟合状态与斜率 b1 (标准误)")}</th>
    <th class="num">${t("Pred (%)", "预测 (%)")}</th>
    <th class="num">${t("Actual (%)", "实录 (%)")}</th>
    <th class="num">${t("Pred - Act (pp)", "预测-实际 (pp)")}</th>
    <th class="num">${t("|Error| (pp)", "绝对误差 (pp)")}</th>
    <th class="num">${t("Baseline Grp (pp)", "基准计时组 (pp)")}</th>
    <th class="num">${t("Estimate Grp (pp)", "估计时长组 (pp)")}</th>
    <th>${t("Sign", "方向")}</th>
  </tr>`;

  document.getElementById("sys-tbody").innerHTML = enriched.map(({ r, m }) => {
    const isStrict = (regime === "strict");
    const trItems = isStrict ? r.train_strict_items : r.train_main_items;
    const trFams = isStrict ? r.train_strict_fams : r.train_main_fams;
    const dropped = isFixed ? r.shared_short_dropped : r.shared_short_items_dropped;
    const missTest = isFixed ? r.missing_in_fixed_test : r.missing_in_test_range;
    const st = isStrict ? r.fit_strict_status : r.fit_main_status;
    const b1 = isStrict ? parseFloat(r.fit_strict_b1) : parseFloat(r.fit_main_b1);
    const seb1 = isStrict ? parseFloat(r.fit_strict_se_b1) : parseFloat(r.fit_main_se_b1);
    const baseErr = isStrict ? parseFloat(r.strict_baseline_error_pp) : parseFloat(r.baseline_error_pp);
    const estErr = isStrict ? parseFloat(r.strict_estimate_error_pp) : parseFloat(r.estimate_error_pp);
    const stBadge = st === "OK"
      ? `<span class="badge b-ok">OK</span>`
      : `<span class="badge b-warn" title="${st}">${st.replace("WARN_", "")}</span>`;
    const prevBadge = r.is_preview === "YES" ? ` <span class="badge b-prev">${t("Preview", "预览")}</span>` : "";
    const dirBadge = m.dir === "OVER"
      ? `<span class="badge b-over">+ OVER</span>`
      : (m.dir === "UNDER" ? `<span class="badge b-under">&minus; UNDER</span>` : `<span class="badge b-tie">= TIE</span>`);
    const tsFams = (group === "all" || group === "fameq") ? `${m.nTest} (${m.nTestFams})` : `${m.nTest}`;
    return `<tr>
      <td>M${String(r.model).padStart(2, "0")}</td>
      <td><strong>${r.name}</strong>${prevBadge}</td>
      <td>${r.date}</td>
      <td class="num">${trItems} (${trFams})</td>
      <td class="num">${dropped}</td>
      <td class="num">${tsFams}</td>
      <td class="num">${missTest}</td>
      <td>${stBadge} <code>${b1.toFixed(2)} (${seb1.toFixed(2)})</code></td>
      <td class="num">${m.pred.toFixed(2)}%</td>
      <td class="num">${m.act.toFixed(2)}%</td>
      <td class="num"><strong>${fmtSigned(m.err)}</strong></td>
      <td class="num">${m.absErr.toFixed(2)}</td>
      <td class="num">${fmtSigned(baseErr)}</td>
      <td class="num">${fmtSigned(estErr)}</td>
      <td>${dirBadge}</td>
    </tr>`;
  }).join("");
}

function sig(z) {
  if (z >= 35) return 1;
  if (z <= -35) return 0;
  return 1 / (1 + Math.exp(-z));
}

function renderCurveInspector() {
  const mid = document.getElementById("sel-model").value;
  const r4 = DATA.fixed_systems.find(x => x.fixed_test_id === "fixed_test_ge_4h" && x.fit_id === "fit_lt_4h" && String(x.model) === String(mid));
  const r2 = DATA.fixed_systems.find(x => x.fixed_test_id === "fixed_test_ge_4h" && x.fit_id === "fit_lt_2h" && String(x.model) === String(mid));
  const r1 = DATA.fixed_systems.find(x => x.fixed_test_id === "fixed_test_ge_4h" && x.fit_id === "fit_lt_1h" && String(x.model) === String(mid));
  const bins = DATA.curve_bins[String(mid)] || [];
  if (!r4 || !r2 || !r1) return;

  document.getElementById("model-detail-note").innerHTML = t(
    `<strong>${r4.name}</strong> (${r4.date}) on Fixed &ge;4h Test (Actual <strong>${parseFloat(r4.main_actual_pct).toFixed(2)}%</strong>): Fit &lt;1h = <strong>${fmtSigned(parseFloat(r1.main_error_pp))} pp</strong> | Fit &lt;2h = <strong>${fmtSigned(parseFloat(r2.main_error_pp))} pp</strong> | Fit &lt;4h (Primary) = <strong>${fmtSigned(parseFloat(r4.main_error_pp))} pp</strong> | Fit &lt;4h Strict = <strong>${fmtSigned(parseFloat(r4.strict_error_pp))} pp</strong>`,
    `<strong>${r4.name}</strong> (${r4.date}) 在固定 &ge;4h 测试集（实录 <strong>${parseFloat(r4.main_actual_pct).toFixed(2)}%</strong>）：&lt;1h 拟合 = <strong>${fmtSigned(parseFloat(r1.main_error_pp))} pp</strong> | &lt;2h 拟合 = <strong>${fmtSigned(parseFloat(r2.main_error_pp))} pp</strong> | &lt;4h 主比较 = <strong>${fmtSigned(parseFloat(r4.main_error_pp))} pp</strong> | &lt;4h 严格留族 = <strong>${fmtSigned(parseFloat(r4.strict_error_pp))} pp</strong>`
  );

  const W = 880, H = 310, padL = 54, padR = 26, padT = 30, padB = 42;
  const pw = W - padL - padR, ph = H - padT - padB;
  const minL2 = -4.5, maxL2 = 11.2;
  const xMap = l2 => padL + ((l2 - minL2) / (maxL2 - minL2)) * pw;
  const yMap = pct => padT + (1 - pct / 100) * ph;
  const cut2X = xMap(Math.log2(120.0));
  const cut4X = xMap(Math.log2(240.0));

  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="min-width:700px; display:block; font-family:inherit;">`;
  // Highlight 2-4h [120, 240)m trough band and >=4h fixed holdout band
  svg += `<rect x="${cut2X}" y="${padT}" width="${cut4X - cut2X}" height="${ph}" fill="#fef3c7" opacity="0.55"/>`;
  svg += `<rect x="${cut4X}" y="${padT}" width="${padL + pw - cut4X}" height="${ph}" fill="#f1f5f9"/>`;
  svg += `<line x1="${cut2X}" y1="${padT}" x2="${cut2X}" y2="${padT + ph}" stroke="#d97706" stroke-width="1.3" stroke-dasharray="4,3"/>`;
  svg += `<line x1="${cut4X}" y1="${padT}" x2="${cut4X}" y2="${padT + ph}" stroke="#dc2626" stroke-width="1.8" stroke-dasharray="5,4"/>`;
  svg += `<text x="${(cut2X + cut4X)/2}" y="${padT + 13}" font-size="10.5" font-weight="700" fill="#b45309" text-anchor="middle">2–4h (7)</text>`;
  svg += `<text x="${cut4X + 6}" y="${padT + 13}" font-size="11" font-weight="700" fill="#dc2626">${t("Fixed Holdout >= 4h", "固定留出测试区 >= 4h")}</text>`;

  for (let gy = 0; gy <= 100; gy += 25) {
    const yp = yMap(gy);
    svg += `<line x1="${padL}" y1="${yp}" x2="${padL + pw}" y2="${yp}" stroke="#e2e8f0" stroke-width="1"/>`;
    svg += `<text x="${padL - 8}" y="${yp + 4}" font-size="11" fill="#64748b" text-anchor="end">${gy}%</text>`;
  }

  const ticks = [
    [-3.32, "0.1m"], [0, "1m"], [2, "4m"], [3.91, "15m"],
    [5.91, "1h"], [6.91, "2h"], [7.91, "4h"], [8.91, "8h"], [9.91, "16h"]
  ];
  ticks.forEach(([l2, lbl]) => {
    const xp = xMap(l2);
    svg += `<line x1="${xp}" y1="${padT + ph}" x2="${xp}" y2="${padT + ph + 5}" stroke="#94a3b8"/>`;
    svg += `<text x="${xp}" y="${padT + ph + 18}" font-size="11" fill="#475569" text-anchor="middle">${lbl}</text>`;
  });
  svg += `<text x="${padL + pw / 2}" y="${H - 5}" font-size="11.5" fill="#475569" text-anchor="middle">${t("Human Reference Task Duration (log2 scale)", "人类参考耗时（对数刻度）")}</text>`;

  const curves = [
    [parseFloat(r1.fit_main_b0), parseFloat(r1.fit_main_b1), "#d97706", "2.0", "2,3"],
    [parseFloat(r2.fit_main_b0), parseFloat(r2.fit_main_b1), "#15803d", "2.2", ""],
    [parseFloat(r4.fit_main_b0), parseFloat(r4.fit_main_b1), "#1d4ed8", "2.6", ""],
    [parseFloat(r4.fit_strict_b0), parseFloat(r4.fit_strict_b1), "#7c3aed", "2.0", "6,3"]
  ];
  curves.forEach(([b0, b1, col, sw, dash]) => {
    let pts = [];
    for (let i = 0; i <= 120; i++) {
      const l2 = minL2 + (i / 120) * (maxL2 - minL2);
      pts.push(`${xMap(l2).toFixed(1)},${yMap(100 * sig(b0 + b1 * l2)).toFixed(1)}`);
    }
    svg += `<polyline fill="none" stroke="${col}" stroke-width="${sw}" ${dash ? `stroke-dasharray="${dash}"` : ""} points="${pts.join(" ")}"/>`;
  });

  bins.forEach(b => {
    const xp = xMap(b.l2), yp = yMap(b.act);
    const fill = b.zone === 2 ? "#dc2626" : (b.zone === 1 ? "#b45309" : "#0f172a");
    svg += `<circle cx="${xp}" cy="${yp}" r="4.8" fill="${fill}" stroke="#fff" stroke-width="1.3"/>`;
    svg += `<text x="${xp}" y="${yp - 7}" font-size="10" fill="${fill}" text-anchor="middle">${b.act.toFixed(0)}%</text>`;
  });

  // Legend
  svg += `<line x1="${padL+6}" y1="${padT+12}" x2="${padL+24}" y2="${padT+12}" stroke="#d97706" stroke-width="2" stroke-dasharray="2,3"/><text x="${padL+28}" y="${padT+16}" font-size="10.8" fill="#1e293b">${t("Fit <1h", "<1h 拟合")}</text>`;
  svg += `<line x1="${padL+82}" y1="${padT+12}" x2="${padL+100}" y2="${padT+12}" stroke="#15803d" stroke-width="2.2"/><text x="${padL+104}" y="${padT+16}" font-size="10.8" fill="#1e293b">${t("Fit <2h", "<2h 拟合")}</text>`;
  svg += `<line x1="${padL+162}" y1="${padT+12}" x2="${padL+180}" y2="${padT+12}" stroke="#1d4ed8" stroke-width="2.6"/><text x="${padL+184}" y="${padT+16}" font-size="10.8" fill="#1e293b">${t("Fit <4h (Primary)", "<4h 主比较")}</text>`;
  svg += `<line x1="${padL+295}" y1="${padT+12}" x2="${padL+313}" y2="${padT+12}" stroke="#7c3aed" stroke-width="2" stroke-dasharray="5,3"/><text x="${padL+317}" y="${padT+16}" font-size="10.8" fill="#1e293b">${t("Fit <4h Strict", "<4h 严格留族")}</text>`;

  svg += `</svg>`;
  document.getElementById("curve-box").innerHTML = svg;
}

function renderStaticTables() {
  // Section 2: Original Plan Summary Table
  const origSpecs = [
    ["4h_primary__main_all_test", "4h Primary Comparison — Main (<4h → >=4h, Official Weight)", "4h 原方案主比较 — 主口径 (<4h → >=4h)"],
    ["4h_primary__strict_family_holdout_all_test", "4h Primary — Strict Family-Disjoint (<4h no shared families)", "4h 主比较 — 严格留族版（删去同族短题重拟合）"],
    ["4h_primary__main_no_preview_21sys", "4h Primary — Exclude Previews (21 Systems)", "4h 主比较 — 排除预览版（21 个系统）"],
    ["4h_primary__main_family_equal_wt", "4h Primary — Equal Weight per Test Family (37 Families)", "4h 主比较 — 按测试任务族等权（37 族）"],
    ["4h_primary__main_common_210_scope", "4h Primary — Common 210-Task Intersection Across All 23 Systems", "4h 主比较 — 23 系统共同已测 210 题统一范围"],
    ["4h_primary__main_test_baseline_only", "4h Primary — Test Subgroup: timing = baseline (13–15 tasks)", "4h 主比较 — 测试实际计时组 timing = baseline"],
    ["4h_primary__main_test_estimate_only", "4h Primary — Test Subgroup: timing = estimate (33–40 tasks)", "4h 主比较 — 测试估计时长组 timing = estimate"],
    ["4h_primary__naive_train_top_octave", "4h Simple Baseline 1 — Top Training Octave Mean (2–4h, 7 tasks)", "4h 简单基线 1 — 训练集最长倍频程均值 (2–4h, 7 题)"],
    ["4h_primary__naive_train_top_2oct", "4h Simple Baseline 2 — Top 2-Octave Tail Mean (1–4h, 18 tasks)", "4h 简单基线 2 — 训练集顶部两档均值 (1–4h, 18 题)"],
    ["1h_moving__main_all_test", "1h Moving Cutoff — Main (<1h → >=1h)", "1h 原移动切点 — 主口径 (<1h → >=1h)"],
    ["2h_moving__main_all_test", "2h Moving Cutoff — Main (<2h → >=2h)", "2h 原移动切点 — 主口径 (<2h → >=2h)"],
    ["8h_moving__main_all_test", "8h Moving Cutoff — Main (<8h → >=8h)", "8h 原移动切点 — 主口径 (<8h → >=8h)"]
  ];
  const sumMap = Object.fromEntries(DATA.summary.map(x => [x.spec, x]));
  document.getElementById("orig-sum-thead").innerHTML = `<tr>
    <th>${t("Original Plan Specification", "原方案检验口径")}</th>
    <th class="num">${t("Sys", "系统")}</th>
    <th class="num">${t("Mean Pred", "平均预测")}</th>
    <th class="num">${t("Mean Actual", "平均实录")}</th>
    <th class="num">${t("Mean (Pred-Act)", "均值偏差 (pp)")}</th>
    <th class="num">${t("MAE (pp)", "MAE (pp)")}</th>
    <th class="num">${t("Sys > MAE", "超 MAE 个数")}</th>
    <th class="num">${t("+/−/=", "正/负/平")}</th>
    <th>${t("Closest Counterexample", "最小偏差反例")}</th>
  </tr>`;
  document.getElementById("orig-sum-tbody").innerHTML = origSpecs.map(([k, enL, zhL], idx) => {
    const s = sumMap[k];
    if (!s) return "";
    return `<tr class="${idx === 0 ? "highlight-row" : ""}">
      <td>${t(enL, zhL)}</td>
      <td class="num">${s.n_systems}</td>
      <td class="num">${parseFloat(s.mean_pred_pct).toFixed(2)}%</td>
      <td class="num">${parseFloat(s.mean_actual_pct).toFixed(2)}%</td>
      <td class="num"><strong>${fmtSigned(parseFloat(s.mean_error_pp))} pp</strong></td>
      <td class="num">${parseFloat(s.mae_pp).toFixed(2)} pp</td>
      <td class="num">${s.n_abs_gt_mae}/${s.n_systems}</td>
      <td class="num">${s.n_positive}/${s.n_negative}/${s.n_tie}</td>
      <td>${s.best_calibrated_system}</td>
    </tr>`;
  }).join("");

  // Section 3A: Fixed Test-Set Summary Matrix
  const fMap = Object.fromEntries(DATA.fixed_summary.map(x => [x.spec, x]));
  const fixedRowsList = [
    ["fixed_test_ge_4h__fit_lt_1h", "Fixed >=4h Test · Fit <1h (<60m)", "固定 >=4h 测试 · <1h (<60m) 拟合"],
    ["fixed_test_ge_4h__fit_lt_2h", "Fixed >=4h Test · Fit <2h (<120m)", "固定 >=4h 测试 · <2h (<120m) 拟合"],
    ["fixed_test_ge_4h__fit_lt_4h", "Fixed >=4h Test · Fit <4h (<240m, Primary)", "固定 >=4h 测试 · <4h (<240m, 同主比较)"],
    ["fixed_test_ge_8h__fit_lt_1h", "Fixed >=8h Control · Fit <1h (<60m)", "固定 >=8h 对照 · <1h (<60m) 拟合"],
    ["fixed_test_ge_8h__fit_lt_2h", "Fixed >=8h Control · Fit <2h (<120m)", "固定 >=8h 对照 · <2h (<120m) 拟合"],
    ["fixed_test_ge_8h__fit_lt_4h", "Fixed >=8h Control · Fit <4h (<240m)", "固定 >=8h 对照 · <4h (<240m) 拟合"],
    ["fixed_test_ge_8h__fit_lt_8h", "Fixed >=8h Control · Fit <8h (<480m)", "固定 >=8h 对照 · <8h (<480m) 拟合"]
  ];
  document.getElementById("fixed-sum-thead").innerHTML = `<tr>
    <th>${t("Controlled Comparison (Identical Test Tasks per System)", "受控固定测试集对照（每系统固定同一测试题集）")}</th>
    <th class="num">${t("Main (Pred-Act)", "主口径偏差")}</th>
    <th class="num">${t("Main MAE", "主口径 MAE")}</th>
    <th class="num">${t("Main +/−/=", "主口径 正/负/平")}</th>
    <th class="num">${t("Baseline Grp", "基准计时组")}</th>
    <th class="num">${t("Estimate Grp", "估计时长组")}</th>
    <th class="num">${t("Strict Fam-Disjoint", "严格留族偏差")}</th>
    <th class="num">${t("Strict +/−/=", "严格版 正/负/平")}</th>
    <th>${t("Closest Counterexample (Main)", "最小偏差反例")}</th>
  </tr>`;
  document.getElementById("fixed-sum-tbody").innerHTML = fixedRowsList.map(([prefix, enL, zhL]) => {
    const mAll = fMap[`${prefix}__main_all`];
    const mBase = fMap[`${prefix}__main_baseline_only`];
    const mEst = fMap[`${prefix}__main_estimate_only`];
    const sAll = fMap[`${prefix}__strict_family_disjoint`];
    return `<tr class="${prefix === "fixed_test_ge_4h__fit_lt_4h" ? "highlight-row" : ""}">
      <td><strong>${t(enL, zhL)}</strong></td>
      <td class="num"><strong>${fmtSigned(parseFloat(mAll.mean_error_pp))} pp</strong></td>
      <td class="num">${parseFloat(mAll.mae_pp).toFixed(2)} pp</td>
      <td class="num">${mAll.n_positive}/${mAll.n_negative}/${mAll.n_tie}</td>
      <td class="num">${fmtSigned(parseFloat(mBase.mean_error_pp))} pp</td>
      <td class="num">${fmtSigned(parseFloat(mEst.mean_error_pp))} pp</td>
      <td class="num">${fmtSigned(parseFloat(sAll.mean_error_pp))} pp</td>
      <td class="num">${sAll.n_positive}/${sAll.n_negative}/${sAll.n_tie}</td>
      <td>${mAll.best_calibrated_system}</td>
    </tr>`;
  }).join("");

  // Section 3B: Per-system 2h -> 4h Decomposition
  document.getElementById("decomp-thead").innerHTML = `<tr>
    <th>${t("System", "系统")}</th>
    <th class="num">${t("E(<2h, >=2h)", "原 2h 切点误差")}</th>
    <th class="num">${t("E(<2h, >=4h)", "中间态 (<2h, >=4h)")}</th>
    <th class="num">${t("E(<4h, >=4h)", "原 4h 主比较误差")}</th>
    <th class="num">${t("Δtest (Test Only)", "Δtest 仅改测试集")}</th>
    <th class="num">${t("Δtrain (Fit Only)", "Δtrain 仅改训练样本")}</th>
    <th class="num">${t("Total 2h→4h", "总变化 (Δtest+Δtrain)")}</th>
  </tr>`;
  document.getElementById("decomp-tbody").innerHTML = DATA.decomp.slice().reverse().map(r => {
    const isMean = parseInt(r.model, 10) === 0;
    const lbl = isMean ? t("23-System Equal-Weighted Mean", "23 系统等权算术均值") : `M${String(r.model).padStart(2,"0")} ${r.name}`;
    return `<tr class="${isMean ? "highlight-row" : ""}">
      <td><strong>${lbl}</strong></td>
      <td class="num">${fmtSigned(parseFloat(r.err_lt2_ge2_pp))} pp</td>
      <td class="num">${fmtSigned(parseFloat(r.err_lt2_ge4_pp))} pp</td>
      <td class="num">${fmtSigned(parseFloat(r.err_lt4_ge4_pp))} pp</td>
      <td class="num">${fmtSigned(parseFloat(r.delta_test_only_pp))} pp</td>
      <td class="num"><strong>${fmtSigned(parseFloat(r.delta_train_only_pp))} pp</strong></td>
      <td class="num"><strong>${fmtSigned(parseFloat(r.delta_total_2to4_pp))} pp</strong></td>
    </tr>`;
  }).join("");

  // Section 3C: 7 tasks in 2-4h
  document.getElementById("pocket-thead").innerHTML = `<tr>
    <th>Item</th>
    <th>${t("Family", "任务族")}</th>
    <th>Timing</th>
    <th class="num">Min</th>
    <th class="num">${t("Weight", "权重")}</th>
    <th class="num">${t("Sys > 0", "得分系统")}</th>
    <th class="num">${t("23-Sys Pass", "23系统均值")}</th>
    <th>${t("In >=4h Fam?", "与>=4h同族?")}</th>
  </tr>`;
  document.getElementById("pocket-tbody").innerHTML = DATA.pocket24.map(r => `<tr>
    <td><code>#${r.item}</code></td>
    <td>${r.family}</td>
    <td><code>${r.timing}</code></td>
    <td class="num">${r.minutes}</td>
    <td class="num">${r.weight}</td>
    <td class="num">${r.systems_with_nonzero_score}</td>
    <td class="num"><strong>${parseFloat(r.mean_pass_rate_23sys_pct).toFixed(2)}%</strong></td>
    <td>${r.shares_family_with_ge4h_test}</td>
  </tr>`).join("");

  // Section 3D: LO24FO
  document.getElementById("lo24-thead").innerHTML = `<tr>
    <th>${t("2–4h Removal Variant", "2–4h 训练剔除方式")}</th>
    <th>${t("Family", "任务族")}</th>
    <th class="num">${t("Dropped", "删题数")}</th>
    <th class="num">${t("Mean Err", "均值偏差")}</th>
    <th class="num">${t("MAE", "MAE")}</th>
    <th class="num">${t("+/−/=", "正/负/平")}</th>
  </tr>`;
  document.getElementById("lo24-tbody").innerHTML = DATA.lo24fo.map(r => {
    const modeLbl = r.mode === "reference" ? t("Reference", "基准参照")
                  : (r.mode === "drop_2to4h_items_of_family" ? t("Drop 2–4h item(s) only", "仅删该族 2–4h 题") : t("Drop entire family <4h", "删该族全部 <4h 题"));
    return `<tr class="${r.dropped_family === "F15" || r.mode === "reference" ? "highlight-row" : ""}">
      <td>${modeLbl}</td>
      <td><strong>${r.dropped_family}</strong></td>
      <td class="num">${r.items_dropped_per_system}</td>
      <td class="num"><strong>${fmtSigned(parseFloat(r.mean_error_pp))} pp</strong></td>
      <td class="num">${parseFloat(r.mae_pp).toFixed(2)} pp</td>
      <td class="num">${r.n_positive}/${r.n_negative}/${r.n_tie}</td>
    </tr>`;
  }).join("");

  // Section 5: Overlap timing brackets
  const brLabels = {
    "train_overlap_1_to_4h": ["Train Overlap: 1–4h [60, 240) min", "训练重叠段：1–4 小时 [60, 240) 分钟"],
    "test_exact_overlap_4h_to_maxbase": ["Test Exact Overlap: 4–18.53h [240, 1112] min", "测试完全重叠段：4–18.53 小时 [240, 1112] 分钟"],
    "test_overlap_4_to_8h": ["Test Sub-Bracket: 4–8h [240, 480) min", "测试重叠子段：4–8 小时 [240, 480) 分钟"],
    "test_overlap_8h_to_maxbase": ["Test Sub-Bracket: 8–18.53h [480, 1112] min", "测试重叠子段：8–18.53 小时 [480, 1112] 分钟"],
    "test_nonoverlap_gt_maxbase": ["Test Non-Overlap Tail: >18.53h (>1112 min)", "测试非重叠长尾：>18.53 小时 (>1112 分钟)"]
  };
  document.getElementById("ov-thead").innerHTML = `<tr>
    <th>${t("Reference Duration Bracket", "人类参考时长区间")}</th>
    <th>${t("Timing Label", "计时来源")}</th>
    <th class="num">${t("Max Tasks", "题数上限")}</th>
    <th class="num">${t("Weighted Mean Min", "加权平均分钟")}</th>
    <th class="num">${t("4h Main Pred", "4h 主曲线预测")}</th>
    <th class="num">${t("AI Summary Actual", "AI 汇总通过率")}</th>
    <th class="num">${t("Main (Pred - Act)", "主口径偏差 (pp)")}</th>
    <th class="num">${t("Strict (Pred - Act)", "严格版偏差 (pp)")}</th>
    <th class="num">${t("Positive Sys", "正偏差系统比")}</th>
  </tr>`;
  document.getElementById("ov-tbody").innerHTML = DATA.overlap
    .filter(r => brLabels[r.bracket])
    .map(r => {
      const [enB, zhB] = brLabels[r.bracket];
      const na = r.mean_actual_pct === "NA";
      return `<tr>
        <td>${t(enB, zhB)}</td>
        <td><code>${r.timing}</code></td>
        <td class="num">${r.max_items_per_system}</td>
        <td class="num">${r.weighted_mean_minutes}</td>
        <td class="num">${na ? "—" : parseFloat(r.mean_pred_main_pct).toFixed(2) + "%"}</td>
        <td class="num"><strong>${na ? "—" : parseFloat(r.mean_actual_pct).toFixed(2) + "%"}</strong></td>
        <td class="num">${na ? "—" : fmtSigned(parseFloat(r.mean_err_main_pp)) + " pp"}</td>
        <td class="num">${na ? "—" : fmtSigned(parseFloat(r.mean_err_strict_pp)) + " pp"}</td>
        <td class="num">${na ? "—" : r.n_systems_positive_main}</td>
      </tr>`;
    }).join("");

  // Section 5A: LOTFO
  document.getElementById("lotfo-thead").innerHTML = `<tr>
    <th>${t("Dropped Test Family", "剔除测试族")}</th>
    <th class="num">${t("Items", "题数")}</th>
    <th class="num">${t("Main Mean Err", "主口径均值")}</th>
    <th class="num">${t("Main MAE", "主口径 MAE")}</th>
    <th class="num">${t("+/−/=", "正/负/平")}</th>
  </tr>`;
  document.getElementById("lotfo-tbody").innerHTML = DATA.lotfo.map(r => `<tr>
    <td>Family F${String(r.dropped_test_family).padStart(2, "0")}</td>
    <td class="num">${r.max_test_items_in_family}</td>
    <td class="num">${fmtSigned(parseFloat(r.mean_main_error_pp))} pp</td>
    <td class="num">${parseFloat(r.main_mae_pp).toFixed(2)} pp</td>
    <td class="num">${r.main_n_positive}/${r.main_n_negative}/${r.main_n_tie}</td>
  </tr>`).join("");

  // Section 5B: Missingness
  document.getElementById("miss-thead").innerHTML = `<tr>
    <th>${t("System", "系统")}</th>
    <th class="num">${t("Eval / 228", "已测 / 228")}</th>
    <th class="num">${t("Miss (<4h / >=4h / >=8h)", "缺测 (<4h / >=4h / >=8h)")}</th>
    <th>${t("Missing Anonymized Items", "缺测匿名题明细")}</th>
  </tr>`;
  const inc = DATA.missing.filter(r => parseInt(r.missing_total, 10) > 0);
  const fullCnt = DATA.missing.length - inc.length;
  document.getElementById("miss-tbody").innerHTML =
    inc.map(r => `<tr>
      <td><strong>M${String(r.model).padStart(2,"0")} ${r.name}</strong></td>
      <td class="num">${r.evaluated_total}/228</td>
      <td class="num">${r.missing_total} (${r.missing_lt_4h}/${r.missing_ge_4h}/${r.missing_ge_8h})</td>
      <td class="wrap-cell" style="font-size:11.5px; color:var(--muted);">${r.missing_items_detail}</td>
    </tr>`).join("") +
    `<tr>
      <td><strong>${t(`Remaining ${fullCnt} Systems`, `其余 ${fullCnt} 个系统`)}</strong></td>
      <td class="num">228/228</td>
      <td class="num">0 (0/0/0)</td>
      <td class="wrap-cell" style="font-size:12px; color:var(--ok);">${t("Complete 228-task scope (173 <4h, 55 >=4h, 31 >=8h)", "完整覆盖全部 228 题（<4h 173 题，>=4h 55 题，>=8h 31 题）")}</td>
    </tr>`;

  // Section 6: Sources
  document.getElementById("src-tbody").innerHTML = DATA.sources.map(s => `<tr>
    <td><code>${s.file}</code></td>
    <td class="num">${Number(s.bytes).toLocaleString()}</td>
    <td><code style="font-size:11px;">${s.sha256}</code></td>
    <td class="wrap-cell" style="font-size:11.5px; word-break:break-all;">${s.url}</td>
  </tr>`).join("");
}

function setLang(lang) {
  CUR_LANG = (lang === "zh") ? "zh" : "en";
  document.documentElement.lang = (CUR_LANG === "zh") ? "zh-CN" : "en";
  document.getElementById("btn-en").classList.toggle("active", CUR_LANG === "en");
  document.getElementById("btn-zh").classList.toggle("active", CUR_LANG === "zh");
  if (CUR_LANG === "zh") {
    if (location.hash !== "#zh") history.replaceState(null, "", "#zh");
  } else {
    if (location.hash === "#zh") history.replaceState(null, "", location.pathname + location.search);
  }
  const dict = I18N[CUR_LANG];
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const k = el.getAttribute("data-i18n");
    if (dict[k]) el.textContent = dict[k];
  });
  document.getElementById("hf-body").innerHTML = dict.hf_html;
  document.getElementById("hl-body").innerHTML = dict.hl_html;
  document.getElementById("decomp-note").innerHTML = dict.decomp_note_html;
  document.getElementById("bound-left").innerHTML = dict.bound_left_html;
  document.getElementById("bound-right").innerHTML = dict.bound_right_html;
  populateModeDropdowns();
  renderExplorer();
  renderCurveInspector();
  renderStaticTables();
}

function init() {
  const selM = document.getElementById("sel-model");
  const primarySys = DATA.systems.filter(x => x.cutoff_id === "4h_primary");
  selM.innerHTML = primarySys.map(r => {
    const tag = `M${String(r.model).padStart(2,"0")} ${r.name} (4h: ${r.main_error_pp.slice(0,6)} pp)`;
    return `<option value="${r.model}" ${parseInt(r.model,10) === 13 ? "selected" : ""}>${tag}</option>`;
  }).join("");
  setLang(CUR_LANG);
}

window.addEventListener("hashchange", () => {
  if (location.hash === "#zh" && CUR_LANG !== "zh") setLang("zh");
  if (location.hash !== "#zh" && CUR_LANG !== "en") setLang("en");
});

init();
</script>
</body>
</html>
"""


def main():
    payload = build_payload()
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    html_out = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", payload_json)
    out_path = ROOT / "LongHoldout.html"
    out_path.write_text(html_out, encoding="utf-8")
    print(f"Wrote LongHoldout.html ({out_path.stat().st_size:,d} bytes)")


if __name__ == "__main__":
    main()
