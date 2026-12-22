#!/usr/bin/env python3
"""Builds standalone offline bilingual report HorizonPace.html from generated CSVs.

English default (lang="en"), switchable to Simplified Chinese via button or #zh.
Zero external assets, zero CDN links, zero private paths, zero promotional claims.
"""
import csv
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIGIN_DATE = dt.date(2023, 3, 14)
KNOT_DATE = dt.date(2025, 1, 1)


def read_csv(name: str) -> list[dict]:
    with (ROOT / name).open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def parse_date(s: str) -> dt.date:
    y, m, d = (int(x) for x in s.split("-"))
    return dt.date(y, m, d)


def build_payload():
    agents_raw = read_csv("agents.csv")
    recon = {int(r["model"]): r for r in read_csv("horizonpace_system_reconciliation.csv")}
    boot_sys = {int(r["model"]): r for r in read_csv("horizonpace_sync_bootstrap_systems.csv")}

    systems = []
    for a in sorted(agents_raw, key=lambda x: (x["date"], int(x["model"]))):
        mid = int(a["model"])
        d_obj = parse_date(a["date"])
        rc = recon[mid]
        bs = boot_sys[mid]
        systems.append({
            "model": mid,
            "name": a["name"],
            "date": a["date"],
            "month": a["date"][:7],
            "day_t": (d_obj - ORIGIN_DATE).days,
            "knot_u": (d_obj - KNOT_DATE).days,
            "is_preview": 1 if "preview" in a["name"].lower() else 0,
            "eval_items": int(rc["evaluated_items"]),
            "pub_p50": float(a["p50"]),
            "pub_p80": float(a["p80"]),
            "pub_score": float(a["score"]),
            "rep_score_eval": float(rc["rep_score_eval_exact_wt"]),
            "rep_p50": float(rc["rep_full_csv_p50_min"]),
            "rep_vs_pub_pct": float(rc["rep_vs_pub_p50_rel_pct"]),
            "no24_fixed_p50": float(rc["drop_2to4h_fixed_wt_p50_min"]),
            "no24_fixed_pct": float(rc["drop_2to4h_fixed_vs_rep_rel_pct"]),
            "no24_recomp_p50": float(rc["drop_2to4h_recomp_wt_p50_min"]),
            "no24_recomp_pct": float(rc["drop_2to4h_recomp_vs_rep_rel_pct"]),
            "base_fixed_p50": float(rc["baseline_fixed_wt_p50_min"]),
            "base_fixed_pct": float(rc["baseline_fixed_vs_rep_rel_pct"]),
            "base_status": rc["baseline_fixed_status"],
            "base_recomp_p50": float(rc["baseline_recomp_wt_p50_min"]),
            "base_recomp_status": rc["baseline_recomp_status"],
            "boot_p025": float(bs["boot_p50_p025_min"]),
            "boot_p975": float(bs["boot_p50_p975_min"]),
        })

    return {
        "systems": systems,
        "pub_trends": read_csv("horizonpace_published_trends.csv"),
        "subset_trends": read_csv("horizonpace_subset_trends.csv"),
        "loso": read_csv("horizonpace_loso_systems.csv"),
        "lofo": read_csv("horizonpace_lofo_families.csv"),
        "boot_summary": read_csv("horizonpace_sync_bootstrap_summary.csv"),
        "sources": read_csv("sources.csv"),
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How Stable Is the AI Time-Horizon Doubling Pace? — Retrospective Audit (METR 1.1 Extract)</title>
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
  --fast: #0f766e;
  --fast-bg: #ccfbf1;
  --slow: #b45309;
  --slow-bg: #fef3c7;
  --warn: #b91c1c;
  --warn-bg: #fee2e2;
  --ok: #15803d;
  --ok-bg: #dcfce7;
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
  max-width: 1050px;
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
section.panel h2 {
  font-size: 17.5px;
  margin: 0 0 6px;
}
section.panel p.desc {
  color: var(--muted);
  font-size: 13.5px;
  margin: 0 0 13px;
}
.controls {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 12px;
  background: var(--bg);
  border: 1px solid var(--line-soft);
  border-radius: 10px;
  padding: 12px 14px;
  margin-bottom: 12px;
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
.warn-banner {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  border-radius: 8px;
  padding: 9px 12px;
  font-size: 12.5px;
  margin-bottom: 12px;
  display: none;
}
.live-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(155px, 1fr));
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
.svg-box {
  width: 100%;
  overflow-x: auto;
  border: 1px solid var(--line-soft);
  border-radius: 8px;
  background: #fff;
  padding: 10px;
  margin-bottom: 13px;
}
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
tr.flip-row td { background: #fffbeb; }
.badge {
  display: inline-block;
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 700;
}
.b-fast { background: var(--fast-bg); color: var(--fast); }
.b-slow { background: var(--slow-bg); color: var(--slow); }
.b-ok { background: var(--ok-bg); color: var(--ok); }
.b-warn { background: var(--warn-bg); color: var(--warn); }
.b-prev { background: #ede9fe; color: #6d28d9; }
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
      <span class="eyebrow" data-i18n="eyebrow">Retrospective Trend &amp; Task-Subset Sensitivity Investigation · METR 1.1 Local Extract</span>
      <div class="lang-switch" role="group" aria-label="Language switch">
        <button id="btn-en" class="active" type="button" onclick="setLang('en')">English</button>
        <button id="btn-zh" type="button" onclick="setLang('zh')">简体中文</button>
      </div>
    </div>
    <h1 data-i18n="title">Full-Suite Horizon Doubling Pace (~122 Days) Resists Task Deletions, Whereas Post-2025 "Acceleration" Flips on a Single Early Model</h1>
    <p class="lead" data-i18n="lead">
      Retrospective investigation of the 23 AI systems and 228 anonymized tasks in the METR Time Horizons 1.1 public extract: testing whether fitted 50% human-reference-duration horizons yield a stable doubling time, whether growth accelerated after 2025-01-01, and whether the 7 tasks in [120, 240) min (2 to &lt;4 hours) or any single task family alter full-suite pace.
    </p>
    <div class="hero-two">
      <div class="hero-card hero-finding">
        <div class="hc-tag" data-i18n="hf_tag">Strongest Supportable Conclusion</div>
        <div id="hf-body"></div>
      </div>
      <div class="hero-card hero-limit">
        <div class="hc-tag" data-i18n="hl_tag">Strict Construct &amp; Sample Boundaries</div>
        <div id="hl-body"></div>
      </div>
    </div>
  </header>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="lbl" data-i18n="kpi1_lbl">Primary All-23 p50 Doubling Pace</div>
      <div class="val">122.4 days</div>
      <div class="sub" data-i18n="kpi1_sub">~4.0 months · p80 control: 124.7 days · Sync family 95% CI: [103.1, 148.3] days</div>
    </div>
    <div class="kpi">
      <div class="lbl" data-i18n="kpi2_lbl">Drop 2–4h (7 Tasks) Full-Suite Pace</div>
      <div class="val">119.2 / 119.7 d</div>
      <div class="sub" data-i18n="kpi2_sub">Fixed / recomputed family weights (-3.1 / -2.7 d); 79-family LOFO range: 119.5–125.4 d</div>
    </div>
    <div class="kpi">
      <div class="lbl" data-i18n="kpi3_lbl">2025-01-01 Hinge (All 23 Systems)</div>
      <div class="val">155.4 &rarr; 101.6 d</div>
      <div class="sub" data-i18n="kpi3_sub">9 pre vs 14 post systems (&Delta;&beta; = +0.00341 log2/day; apparent faster post-2025)</div>
    </div>
    <div class="kpi">
      <div class="lbl" data-i18n="kpi4_lbl">Minimal Reversal Counterexample</div>
      <div class="val">100.8 &rarr; 116.2 d</div>
      <div class="sub" data-i18n="kpi4_sub">Drop 1 point (M01 GPT-4 0314) &rarr; flips to slower post-2025; 2024+ start: 82.6 &rarr; 124.3 d</div>
    </div>
  </div>

  <section class="panel">
    <h2 data-i18n="sec1_title">1. Interactive Time-Horizon Scatter &amp; Continuous 2025-01-01 Hinge Explorer</h2>
    <p class="desc" data-i18n="sec1_desc">
      Switch cohort selections, weighting schemes, and horizon variants below to inspect how each system's human-reference horizon (log2 vertical scale) and both fitted trend lines—the single overall line (dashed) and the continuous broken-stick hinge joined at <code>2025-01-01</code> (solid)—respond in real time.
    </p>
    <div class="controls">
      <div class="ctrl">
        <label for="sel-metric" data-i18n="lbl_metric">Horizon Metric / Task-Pool Variant</label>
        <select id="sel-metric" onchange="renderInteractiveTrend()">
          <option value="pub_p50" data-i18n="opt_m_pub50">Published p50 (agents.csv — Primary Horizon)</option>
          <option value="pub_p80" data-i18n="opt_m_pub80">Published p80 (agents.csv — 80% Pass-Rate Control)</option>
          <option value="rep_p50" data-i18n="opt_m_rep50">Item-Replicated Full-Suite p50 (results.csv)</option>
          <option value="no24_fixed_p50" data-i18n="opt_m_no24f">Drop 2–4h (7 Tasks) — Fixed Official CSV Weights p50</option>
          <option value="no24_recomp_p50" data-i18n="opt_m_no24r">Drop 2–4h (7 Tasks) — Recomputed Family Weights p50</option>
          <option value="base_fixed_p50" data-i18n="opt_m_base">Measured Human Timing Only (timing=baseline — Diagnostic Only)</option>
        </select>
      </div>
      <div class="ctrl">
        <label for="sel-sample" data-i18n="lbl_sample">System Sample / Weighting Specification</label>
        <select id="sel-sample" onchange="renderInteractiveTrend()">
          <option value="all23" data-i18n="opt_s_all23">All 23 Systems — Equal System Weight (Primary)</option>
          <option value="noprev" data-i18n="opt_s_noprev">Exclude All Previews (21 Systems)</option>
          <option value="frontier" data-i18n="opt_s_front">Release-Date Running Record Highs Only (Frontier)</option>
          <option value="monthbal" data-i18n="opt_s_month">Month-Balanced Weights (Equal Weight per Release Month)</option>
          <option value="drop_m01" data-i18n="opt_s_m01">Drop Single Point M01 GPT-4 0314 (22 Systems — Minimal Counterexample)</option>
          <option value="from2024" data-i18n="opt_s_2024">Start from 2024-01-01 Onward (21 Systems — Short Pre-2025 Window)</option>
          <option value="nolast" data-i18n="opt_s_nolast">Exclude Final Release Date 2026-04-07 (22 Systems)</option>
        </select>
      </div>
    </div>
    <div class="warn-banner" id="base-warn-banner"></div>
    <div class="live-strip" id="live-strip"></div>
    <div class="svg-box" id="scatter-box"></div>
  </section>

  <section class="panel">
    <h2 data-i18n="sec2_title">2. Step 1 Audit: Published p50 &amp; p80 Doubling Pace, Cohort Sensitivity &amp; Minimal Counterexample</h2>
    <p class="desc" data-i18n="sec2_desc">
      All 23 systems span <code>2023-03-14</code> to <code>2026-04-07</code> (1,120 days), but sample density is heavily uneven: 9 systems before <code>2025-01-01</code> (632-day span, including a 237-day gap between M01 and M02 and virtually flat ~4-min p50 across the first 392 days) versus 14 systems after <code>2025-01-01</code> (407-day span). Highlighted amber rows show specifications where pre/post-2025 slope change flips negative.
    </p>
    <div class="table-wrap" style="margin-bottom:14px;">
      <table id="pub-trend-table">
        <thead id="pub-trend-thead"></thead>
        <tbody id="pub-trend-tbody"></tbody>
      </table>
    </div>
    <div class="two-col">
      <div class="callout" id="min-counterexample-box"></div>
      <div>
        <h3 style="font-size:14.5px; margin:0 0 6px;" data-i18n="sec2_loso_title">Leave-One-System-Out (23 Systems, Published p50)</h3>
        <div class="table-wrap" style="max-height:250px; overflow-y:auto;">
          <table id="loso-table">
            <thead id="loso-thead"></thead>
            <tbody id="loso-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <section class="panel">
    <h2 data-i18n="sec3_title">3. Step 2 Audit: Full-Suite Item Replication, Deleting the 2–4h (7 Tasks) &amp; Leave-One-Family-Out (79 Families)</h2>
    <p class="desc" data-i18n="sec3_desc">
      Independent full-suite weighted logistic MLE on <code>results.csv</code> reproduces published <code>p50</code> within <code>0.021%</code> across all 23 systems (and exact per-system evaluated family weights <code>1/sqrt(N_fam)</code> match published <code>score</code> to all 6 decimal places on 23/23 systems). Unlike the separate truncated (&lt;4h &rarr; &ge;4h) holdout experiment—where the 7 tasks in [120, 240) min sat at the unanchored right edge—full-suite fits are anchored by 55 tasks &ge;4h, so dropping those 7 tasks raises mid/high-horizon levels by up to +19.6% while changing 23-system doubling time by only -3.1 days (-2.7 days with recomputed family weights).
    </p>
    <div class="table-wrap" style="margin-bottom:15px;">
      <table id="subset-trend-table">
        <thead id="sub-trend-thead"></thead>
        <tbody id="sub-trend-tbody"></tbody>
      </table>
    </div>

    <div class="two-col" style="margin-bottom:15px;">
      <div class="callout" id="sys-vs-trend-box"></div>
      <div>
        <h3 style="font-size:14.5px; margin:0 0 6px;" data-i18n="sec3_lofo_title">Top Task Families by Single-System or Trend Impact (Out of All 79 Families)</h3>
        <div class="table-wrap" style="max-height:255px; overflow-y:auto;">
          <table id="lofo-table">
            <thead id="lofo-thead"></thead>
            <tbody id="lofo-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <h3 style="font-size:15px; margin:4px 0 6px;" data-i18n="sec3_sys_title">Complete 23-System Reconciliation, 2–4h Deletion &amp; Measured-Timing-Only Diagnostic Table</h3>
    <div class="table-wrap" style="max-height:420px; overflow-y:auto;">
      <table id="recon-table">
        <thead id="recon-thead"></thead>
        <tbody id="recon-tbody"></tbody>
      </table>
    </div>
  </section>

  <section class="panel">
    <h2 data-i18n="sec4_title">4. Synchronized Family-Cluster Bootstrap (B = 1,000) &amp; Public Data Provenance</h2>
    <p class="desc" data-i18n="sec4_desc">
      Because all 23 systems share the same benchmark task families, task-sampling uncertainty is estimated by resampling the 79 task families with replacement simultaneously across all 23 systems (1,000 deterministic draws). These intervals capture task-family sampling variability given the fixed 23 systems; they do not remove system-release selection sensitivity.
    </p>
    <div class="two-col" style="margin-bottom:15px;">
      <div class="table-wrap">
        <table id="boot-table">
          <thead id="boot-thead"></thead>
          <tbody id="boot-tbody"></tbody>
        </table>
      </div>
      <div class="callout" id="editorial-verdict-box"></div>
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
    Offline Reproducible Research Package · Retrospective Audit on METR Time Horizons 1.1 Public Extract · Python 3 Standard Library Only
  </footer>
</div>

<script>
const DATA = __PAYLOAD_JSON__;

const I18N = {
  en: {
    eyebrow: "Retrospective Trend & Task-Subset Sensitivity Investigation · METR 1.1 Local Extract",
    title: "Full-Suite Horizon Doubling Pace (~122 Days) Resists Task Deletions, Whereas Post-2025 \"Acceleration\" Flips on a Single Early Model",
    lead: "Retrospective investigation of the 23 AI systems and 228 anonymized tasks in the METR Time Horizons 1.1 public extract: testing whether fitted 50% human-reference-duration horizons yield a stable doubling time, whether growth accelerated after 2025-01-01, and whether the 7 tasks in [120, 240) min (2 to <4 hours) or any single task family alter full-suite pace.",
    hf_tag: "Strongest Supportable Conclusion",
    hf_html: "Across all 23 systems (<code>2023-03-14</code> to <code>2026-04-07</code>), equal-weighted regression of <code>log2(p50)</code> gives an overall doubling time of <strong>122.4 days</strong> (~4.0 months; <code>p80</code> control <strong>124.7 days</strong>; synchronized 79-family bootstrap 95% CI <strong>[103.1, 148.3] days</strong>). Unlike the prior truncated (&lt;4h &rarr; &ge;4h) holdout test, removing the <strong>7 tasks in 2–4h</strong> raises individual mid/high-horizon levels by up to <code>+19.6%</code> (M17 Opus 4.5) yet shifts full-suite doubling pace by only <strong><code>-3.1 days</code> (to 119.2 d fixed weights; 119.7 d recomputed family weights)</strong>, and dropping any of the 79 task families keeps doubling time within <strong>119.5–125.4 days</strong>. Instead, sensitivity lies in <strong>early release-window selection</strong>: starting in 2024 shortens overall doubling time to <strong>106.2 days</strong>, and removing <strong>just one data point (M01 GPT-4 0314)</strong> flips the continuous <code>2025-01-01</code> hinge from apparent acceleration (<code>155.4 &rarr; 101.6 d</code>) to deceleration (<code>100.8 &rarr; 116.2 d</code>).",
    hl_tag: "Strict Construct & Sample Boundaries",
    hl_html: "This is a <strong>retrospective analysis</strong> of a frozen METR Time Horizons 1.1 public extract (not live website status, not an official institutional growth-rate series, and not a causal forecast). Here <code>p50</code> (and <code>p80</code>) measures <strong>only the human reference task duration</strong> at 50% (or 80%) predicted benchmark pass rate—<strong>never</strong> autonomous continuous AI working time or economic productivity. The 23 released models are an unevenly spaced, non-random sample (9 pre-2025 vs. 14 post-2025) sharing one 228-task pool; short sub-windows lack power for strong acceleration claims; and measured-timing-only (<code>timing=baseline</code>) fits extrapolate <code>2.2&times;–5.2&times;</code> beyond the longest measured task (<code>1,111.9 min</code>) on top models (M19, M23) and must not replace published horizons.",
    kpi1_lbl: "Primary All-23 p50 Doubling Pace",
    kpi1_sub: "~4.0 months · p80 control: 124.7 days · Sync family 95% CI: [103.1, 148.3] days",
    kpi2_lbl: "Drop 2–4h (7 Tasks) Full-Suite Pace",
    kpi2_sub: "Fixed / recomputed family weights (-3.1 / -2.7 d); 79-family LOFO range: 119.5–125.4 d",
    kpi3_lbl: "2025-01-01 Hinge (All 23 Systems)",
    kpi3_sub: "9 pre vs 14 post systems (Δβ = +0.00341 log2/day; apparent faster post-2025)",
    kpi4_lbl: "Minimal Reversal Counterexample",
    kpi4_sub: "Drop 1 point (M01 GPT-4 0314) → flips to slower post-2025; 2024+ start: 82.6 → 124.3 d",
    sec1_title: "1. Interactive Time-Horizon Scatter & Continuous 2025-01-01 Hinge Explorer",
    sec1_desc: "Switch cohort selections, weighting schemes, and horizon variants below to inspect how each system's human-reference horizon (log2 vertical scale) and both fitted trend lines—the single overall line (dashed) and the continuous broken-stick hinge joined at 2025-01-01 (solid)—respond in real time.",
    lbl_metric: "Horizon Metric / Task-Pool Variant",
    opt_m_pub50: "Published p50 (agents.csv — Primary Horizon)",
    opt_m_pub80: "Published p80 (agents.csv — 80% Pass-Rate Control)",
    opt_m_rep50: "Item-Replicated Full-Suite p50 (results.csv)",
    opt_m_no24f: "Drop 2–4h (7 Tasks) — Fixed Official CSV Weights p50",
    opt_m_no24r: "Drop 2–4h (7 Tasks) — Recomputed Family Weights p50",
    opt_m_base: "Measured Human Timing Only (timing=baseline — Diagnostic Only)",
    lbl_sample: "System Sample / Weighting Specification",
    opt_s_all23: "All 23 Systems — Equal System Weight (Primary)",
    opt_s_noprev: "Exclude All Previews (21 Systems)",
    opt_s_front: "Release-Date Running Record Highs Only (Frontier)",
    opt_s_month: "Month-Balanced Weights (Equal Weight per Release Month)",
    opt_s_m01: "Drop Single Point M01 GPT-4 0314 (22 Systems — Minimal Counterexample)",
    opt_s_2024: "Start from 2024-01-01 Onward (21 Systems — Short Pre-2025 Window)",
    opt_s_nolast: "Exclude Final Release Date 2026-04-07 (22 Systems)",
    sec2_title: "2. Step 1 Audit: Published p50 & p80 Doubling Pace, Cohort Sensitivity & Minimal Counterexample",
    sec2_desc: "All 23 systems span 2023-03-14 to 2026-04-07 (1,120 days), but sample density is heavily uneven: 9 systems before 2025-01-01 (632-day span, including a 237-day gap between M01 and M02 and flat ~4-min p50 across the first 392 days) versus 14 systems after 2025-01-01 (407-day span). Amber rows highlight specifications where post-2025 slope change turns negative.",
    sec2_loso_title: "Leave-One-System-Out (23 Systems, Published p50)",
    min_ce_html: "<h3>Minimal Reader-Verifiable Acceleration Counterexample</h3><p style='margin:4px 0 8px;'>Why does post-2025 acceleration flip to deceleration without changing any post-2025 model?</p><ul><li><strong>Primary All-23 (<code>p50</code>):</strong> Pre-2025 hinge doubling = <code>155.35 d</code> (9 systems, 632 d) &rarr; Post-2025 = <code>101.57 d</code> (14 systems, 407 d), <code>&Delta;&beta; = +0.003408</code> (faster post-2025).</li><li><strong>Drop ONLY M01 (<code>GPT-4 0314</code>, <code>2023-03-14</code>, <code>p50 = 3.99 min</code>):</strong> Pre-2025 hinge doubling drops to <code>100.79 d</code> (8 systems, 395 d) &rarr; Post-2025 becomes <code>116.18 d</code>, <code>&Delta;&beta; = -0.001314</code> (<strong>slower post-2025</strong>). Identical sign reversal holds on <code>p80</code> (<code>96.90 d &rarr; 121.77 d</code>, <code>&Delta;&beta; = -0.002107</code>).</li><li><strong>Start in 2024 (drop M01 &amp; M02):</strong> Between Mar and Dec 2024 (7 systems, 276 d), <code>p50</code> jumped ~10&times; from <code>3.95 min</code> to <code>38.83 min</code> (<code>82.61 d</code> doubling), vs. <code>124.29 d</code> post-2025 (<code>&Delta;&beta; = -0.004059</code>). Thus 'acceleration' depends entirely on anchoring pre-2025 to the 2023 flat plateau.</li></ul>",
    sec3_title: "3. Step 2 Audit: Full-Suite Item Replication, Deleting the 2–4h (7 Tasks) & Leave-One-Family-Out (79 Families)",
    sec3_desc: "Independent full-suite weighted logistic MLE on results.csv reproduces published p50 within 0.021% across all 23 systems (and exact per-system evaluated family weights 1/sqrt(N_fam) match published score to 6 decimal places on 23/23 systems). Because 55 tasks >=4h anchor the full-suite right tail, deleting the 7 tasks in 2–4h shifts 23-system doubling time by only -3.13 days (-2.66 days with recomputed family weights).",
    sec3_lofo_title: "Top Task Families by Single-System or Trend Impact (All 79 Families)",
    sys_vs_trend_html: "<h3>System-Level Jump vs. Stable / Opposite Trend Counterexamples</h3><ul><li><strong>Opposite-direction counterexample (Family F25 / F22 / F79):</strong> Removing 7-item short HCAST family <code>F25</code> (6.0 min) raises <code>M06 Claude 3.5 Sonnet (Old)</code> <code>p50</code> by <strong><code>+16.38%</code></strong> (<code>11.39 &rarr; 13.26 min</code>), yet 23-system growth <strong>slows</strong> slightly (doubling time lengthens <code>+3.03 d</code> from <code>122.37</code> to <code>125.40 d</code>). Likewise, dropping <code>F79</code> raises <code>M03 Claude 3 Opus</code> by <strong><code>+16.82%</code></strong> while lengthening doubling time by <code>+2.36 d</code>.</li><li><strong>Large frontier jump, near-invariant pace (Drop 2–4h 7 tasks / Family F21):</strong> Dropping the 7 tasks in 2–4h boosts <code>M17 Claude Opus 4.5</code> <code>p50</code> by <strong><code>+19.64%</code></strong> (<code>293.0 &rarr; 350.6 min</code>) and <code>M15 Gemini 3 Pro</code> by <code>+18.82%</code>, yet post-2025 hinge doubling changes by only <code>-1.10 d</code> (<code>101.57 &rarr; 100.47 d</code>) and <code>&Delta;&beta;</code> ticks slightly <em>down</em> (<code>+0.003408 &rarr; +0.003192</code>) because late-2024 models also rise. Dropping long family <code>F21</code> lifts <code>M23 Mythos</code> <code>p50</code> by <strong><code>+19.94%</code></strong> (+208 min) while shifting overall doubling pace by just <code>-2.59 d</code>.</li></ul>",
    sec3_sys_title: "Complete 23-System Reconciliation, 2–4h Deletion & Measured-Timing-Only Diagnostic Table",
    sec4_title: "4. Synchronized Family-Cluster Bootstrap (B = 1,000) & Public Data Provenance",
    sec4_desc: "Because all 23 systems share the same benchmark task families, task-sampling uncertainty is estimated by resampling the 79 task families with replacement simultaneously across all 23 systems (1,000 deterministic draws). These intervals reflect task-family variation conditional on the fixed 23 releases.",
    ed_box_html: "<h3>Methodological &amp; Editorial Assessment</h3><ul><li><strong>What holds up robustly:</strong> Within this 23-system 2023–2026 extract, full-suite <code>p50</code> (and <code>p80</code>) doubling time is roughly <strong>3.5–4.3 months (103–129 days across sample definitions; ~122 days full-span)</strong> and is remarkably insensitive to dropping the 2–4h 7-task trough (<code>-3.1 d</code>) or any individual task family (<code>&plusmn;3.0 d</code>).</li><li><strong>What does NOT support a standalone hard-news acceleration headline:</strong> Claims that progress 'accelerated in 2025–2026' fail basic window-robustness checks because removing one 2023 release (<code>M01</code>) or starting in 2024 reverses the slope change sign. Moreover, <code>baseline</code>-only fits degrade into unsupported extrapolation (&gt;<code>1,111.9 min</code>) on top systems (<code>M19</code> at <code>2,411 min</code>, <code>M23</code> at <code>4,865 min</code>).</li></ul>",
    footer: "Offline Reproducible Research Package · Retrospective Audit on METR Time Horizons 1.1 Public Extract · Python 3 Standard Library Only"
  },
  zh: {
    eyebrow: "回顾性进展速度与删题敏感性调查 · METR 1.1 本地公开摘录",
    title: "全题库时间跨度约 122 天的翻倍周期对删题高度稳健，但“2025 年后是否加速”仅删去 1 个早期模型即发生方向逆转",
    lead: "基于 METR Time Horizons 1.1 本地公开汇总表（23 个 AI 系统、228 道匿名任务）的回顾性调查：检验公开 50% 人类参考时长跨度能否拟合出稳定的翻倍周期，2025-01-01 前后增速是否加快，以及在短推长试验中影响显著的 2 至不足 4 小时 7 道题（或任意单一任务族）对全题库增速是否有同等影响。",
    hf_tag: "最强可支持结论",
    hf_html: "在全部 23 个系统（<code>2023-03-14</code> 至 <code>2026-04-07</code>）等权线性拟合下，公开 <code>p50</code> 的整体翻倍周期为 <strong>122.4 天</strong>（约 4.0 个月；<code>p80</code> 对照为 <strong>124.7 天</strong>；79 个任务族全系统同步重抽样 95% 区间为 <strong>[103.1, 148.3] 天</strong>）。与上一份截断外推试验不同，在有 55 道 &ge;4h 长题锚定右尾的<strong>全题库拟合</strong>中，删去 <strong>2 至不足 4 小时的 7 道题</strong>虽使部分中后段系统跨度水平上浮达 <code>+19.6%</code>（M17 Opus 4.5），但整体翻倍周期仅微移 <strong><code>-3.1 天</code>（固定权重 119.2 天；重算族权重 119.7 天）</strong>，逐一删去全部 79 个任务族亦始终稳定在 <strong>119.5–125.4 天</strong>。真正敏感的是<strong>早期系统起算窗口</strong>：改从 2024 年起算会使整体翻倍周期缩短至 <strong>106.2 天</strong>；仅剔除<strong>最早 1 个系统（M01 GPT-4 0314）</strong>，<code>2025-01-01</code> 连续分段斜率就会从“后期加速”（<code>155.4 &rarr; 101.6 天</code>）翻转为“后期放缓”（<code>100.8 &rarr; 116.2 天</code>）。",
    hl_tag: "严格的能力定义与样本边界",
    hl_html: "本研究是受既有结果启发的<strong>回顾性调查</strong>，仅针对 METR Time Horizons 1.1 本地冻结摘录（不代表官网当前最新结果，非机构正式发布的官方增速或因果机制）。文中 <code>p50</code>（及 <code>p80</code>）仅指该评测拟合曲线预测通过率为 50%（或 80%）的<strong>人类参考任务时长</strong>，<strong>绝不能解释为 AI 自主连续工作时长或现实生产率</strong>，亦不能把此前短题外推误差说成官方跨度算错。23 个发布系统并非随机样本且前后期分布不均（2025 年前 9 个 vs 2025 年后 14 个），短窗口不足以支撑强加速结论；仅用实测计时题（<code>timing=baseline</code>，最大任务时长 <code>1,111.9 分钟</code>）拟合会使前沿模型（M19 达 <code>2,411 分钟</code>、M23 达 <code>4,865 分钟</code>）严重超出数据支持范围外推，不可替代公开值。",
    kpi1_lbl: "主口径全 23 系统 p50 翻倍周期",
    kpi1_sub: "约 4.0 个月 · p80 对照 124.7 天 · 按族同步重抽样 95% CI [103.1, 148.3] 天",
    kpi2_lbl: "删去 2–4h 七道题后全题库翻倍周期",
    kpi2_sub: "固定权重 119.2 天 / 重算族权重 119.7 天；79 族逐一剔除范围 119.5–125.4 天",
    kpi3_lbl: "2025-01-01 连续分段（全 23 系统）",
    kpi3_sub: "前 9 vs 后 14 系统（Δβ = +0.00341 log2/天；表面呈后期加快）",
    kpi4_lbl: "改变加速方向的最小具体反例",
    kpi4_sub: "仅剔除 1 点 (M01 GPT-4 0314) 即翻转为放缓；2024 起算为 82.6 → 124.3 天",
    sec1_title: "1. 交互式系统时间跨度散点与 2025-01-01 连续分段趋势检视器",
    sec1_desc: "在下方切换跨度指标/删题变体与系统样本选择，实时查看各系统人类参考跨度（纵轴对数刻度）以及两条回归线——全区间单斜率直线（虚线）与 2025-01-01 连续折线分段拟合（实线）——的倍增天数和斜率变化。",
    lbl_metric: "时间跨度指标 / 题库子集变体",
    opt_m_pub50: "已公布 p50（agents.csv — 主分析指标）",
    opt_m_pub80: "已公布 p80（agents.csv — 80% 通过率对照）",
    opt_m_rep50: "题级独立复现全样本 p50（results.csv）",
    opt_m_no24f: "删去 2–4h 七道题 — 保持原题权重固定 p50",
    opt_m_no24r: "删去 2–4h 七道题 — 按任务族重算权重 p50",
    opt_m_base: "仅实测计时题拟合（timing=baseline — 仅作退化诊断，不替代公开值）",
    lbl_sample: "系统样本选择 / 时间加权口径",
    opt_s_all23: "全部 23 个系统 — 等系统权重（主口径）",
    opt_s_noprev: "排除所有预览系统（21 个系统）",
    opt_s_front: "按发布日期只保留当时的新高（前沿记录系统）",
    opt_s_month: "按发布月份均衡权重（每个发布月总权重相等）",
    opt_s_m01: "仅剔除 M01 GPT-4 0314 一个点（22 系统 — 翻转加速方向的最小反例）",
    opt_s_2024: "改从 2024-01-01 起算（21 系统 — 前期短窗口）",
    opt_s_nolast: "剔除最后一个发布日期 2026-04-07（22 个系统）",
    sec2_title: "2. 第一步核查：已公布 p50 与 p80 翻倍周期、样本选择敏感性与最小反例",
    sec2_desc: "23 个系统横跨 2023-03-14 至 2026-04-07（1,120 天），但前后分布不均：2025-01-01 前仅 9 个系统（跨 632 天，其中 M01 与 M02 间隔 237 天，且首年 392 天内 p50 停留在 ~4 分钟平台），2025-01-01 后密集发布 14 个系统（跨 407 天）。琥珀色高亮行标出分段加速方向翻转为负的口径。",
    sec2_loso_title: "逐系统剔除敏感性（23 个系统，已公布 p50）",
    min_ce_html: "<h3>读者可直接复查的“加速方向翻转”最小反例</h3><p style='margin:4px 0 8px;'>无需改动任何 2025–2026 年模型，仅看早期基线锚点：</p><ul><li><strong>全 23 系统主口径（<code>p50</code>）：</strong>2025 前分段翻倍周期 <code>155.35 天</code>（9 系统，跨 632 天）&rarr; 2025 后 <code>101.57 天</code>（14 系统，跨 407 天），斜率差 <code>&Delta;&beta; = +0.003408</code>（表现为后期加快）。</li><li><strong>仅删去 M01 一个点（<code>GPT-4 0314</code>，<code>2023-03-14</code>，<code>p50 = 3.99 分钟</code>）：</strong>2025 前分段翻倍周期骤缩至 <code>100.79 天</code>（8 系统，跨 395 天）&rarr; 2025 后变为 <code>116.18 天</code>，<code>&Delta;&beta; = -0.001314</code>（<strong>翻转为后期放缓</strong>）。<code>p80</code> 对照完全同步翻转（<code>96.90 天 &rarr; 121.77 天</code>，<code>&Delta;&beta; = -0.002107</code>）。</li><li><strong>改从 2024 年起算（删 M01 与 M02）：</strong>2024 年 3 月至 12 月间（7 系统，仅 276 天）<code>p50</code> 从 <code>3.95</code> 跃升近 10 倍至 <code>38.83 分钟</code>（翻倍仅需 <code>82.61 天</code>），而 2025 年后为 <code>124.29 天</code>（<code>&Delta;&beta; = -0.004059</code>）。可见“加速与否”完全取决于是否把 2023 年稀疏平台期并入前期斜率。</li></ul>",
    sec3_title: "3. 第二步核查：题级全样本复现对账、删去 2–4h 七题与逐任务族剔除（79 族）",
    sec3_desc: "基于 results.csv 按官方权重独立极大似然拟合全样本曲线，23 个系统的复现 p50 与公开值相对差异全部在 0.021% 以内（按各系统实测题重算精确族权重 1/sqrt(N_fam) 时，加权总分 score 在 23/23 个系统上精确到小数点后 6 位零误差）。由于全题库有 55 道 >=4h 长题锚定曲线右尾，删去 2–4h 的 7 道题仅使整体翻倍周期微移 -3.13 天（重算族权重下微移 -2.66 天）。",
    sec3_lofo_title: "单系统或整体增速影响最大的代表性任务族（共 79 族）",
    sys_vs_trend_html: "<h3>单系统跨度大变、但整体增速不变或反向移动的反例</h3><ul><li><strong>单系统大涨但整体增速反而放缓（任务族 F25 / F22 / F79）：</strong>删去含 7 道 6 分钟短题的 <code>F25</code> 族，会使 <code>M06 Claude 3.5 Sonnet (Old)</code> 的 <code>p50</code> 大涨 <strong><code>+16.38%</code></strong>（<code>11.39 &rarr; 13.26 分钟</code>），但因抬高了早期系统基线，23 系统整体翻倍周期反而<strong>拉长放缓 <code>+3.03 天</code></strong>（<code>122.37 &rarr; 125.40 天</code>）。同理，删 <code>F79</code> 使早期 <code>M03 Claude 3 Opus</code> 跳升 <strong><code>+16.82%</code></strong>，整体翻倍周期反向拉长 <code>+2.36 天</code>。</li><li><strong>前沿系统大涨近两成但增速与加速几乎不动（删 2–4h 七题 / 任务族 F21）：</strong>删去 2–4h 的 7 道题使 <code>M17 Claude Opus 4.5</code> 的 <code>p50</code> 上涨 <strong><code>+19.64%</code></strong>（<code>+57.5 分钟</code>）、<code>M15 Gemini 3 Pro</code> 上涨 <code>+18.82%</code>，但因 2024 年末模型同步上移，2025 后分段翻倍周期仅变 <code>-1.10 天</code>（<code>101.57 &rarr; 100.47 天</code>），加速差值 <code>&Delta;&beta;</code> 甚至微降（<code>+0.003408 &rarr; +0.003192</code>）。删去长题族 <code>F21</code> 使 <code>M23 Mythos</code> 跨度跳升 <strong><code>+19.94%</code></strong>（+208 分钟），整体翻倍周期仅移 <code>-2.59 天</code>。</li></ul>",
    sec3_sys_title: "23 系统全样本复现对账、删去 2–4h 七题与仅实测计时题（timing=baseline）退化诊断总表",
    sec4_title: "4. 全系统按任务族同步重抽样（B = 1,000）不确定性与公开数据溯源",
    sec4_desc: "鉴于 23 个系统共用同一批任务族（不可当作独立系统试验），我们对 79 个任务族做有放回重抽样，并在每次抽样中同步重拟合全部 23 个系统的曲线（1,000 次确定性随机种子抽样）。该区间反映固定这 23 个发布系统时的题库抽样波动，不能消除系统发布选择偏差。",
    ed_box_html: "<h3>新闻调查定性与方法学结论</h3><ul><li><strong>稳健成立的部分：</strong>在 METR 1.1 这批 2023–2026 年系统中，全题库参考时间跨度大致呈 <strong>3.5 至 4.3 个月（不同样本口径下 103–129 天，全样本 122.4 天）</strong>的指数倍增，且该倍增速度对删去 2–4h 的 7 道题（<code>-3.1 天</code>）或任意单一任务族（<code>&plusmn;3.0 天</code>）高度稳健。</li><li><strong>不成立/不可作国际硬新闻头条的部分：</strong>“AI 进展在 2025 年后显著加速”缺乏窗口稳健性——仅删去 1 个 2023 年早期锚点（<code>M01</code>）或从 2024 年起算即翻转为放缓；同时仅用实测计时题（<code>timing=baseline</code>）拟合会导致顶部模型（<code>M19</code> 2,411 分钟、<code>M23</code> 4,865 分钟）严重超出实测题上限（<code>1,111.9 分钟</code>）发生退化外推。</li></ul>",
    footer: "独立离线可复现研究交付包 · 基于 METR Time Horizons 1.1 本地公开汇总摘录的回顾性调查 · 仅依赖 Python 3 标准库"
  }
};

let CUR_LANG = (location.hash === "#zh") ? "zh" : "en";

function t(enStr, zhStr) {
  return CUR_LANG === "zh" ? zhStr : enStr;
}

// Client-side exact WLS & 3x3 Continuous Hinge Solver for real-time interactive chart
function solve3x3(A, b) {
  const M = A.map((row, i) => [row[0], row[1], row[2], b[i]]);
  for (let c = 0; c < 3; c++) {
    let piv = c;
    for (let r = c + 1; r < 3; r++) if (Math.abs(M[r][c]) > Math.abs(M[piv][c])) piv = r;
    if (Math.abs(M[piv][c]) < 1e-14) return null;
    const tmp = M[c]; M[c] = M[piv]; M[piv] = tmp;
    const div = M[c][c];
    for (let j = c; j < 4; j++) M[c][j] /= div;
    for (let r = 0; r < 3; r++) {
      if (r !== c) {
        const f = M[r][c];
        for (let j = c; j < 4; j++) M[r][j] -= f * M[c][j];
      }
    }
  }
  return [M[0][3], M[1][3], M[2][3]];
}

function fitWLSLine(ts, ys, ws) {
  const sw = ws.reduce((a, b) => a + b, 0);
  if (sw <= 0 || ts.length < 2) return null;
  const mt = ts.reduce((s, x, i) => s + ws[i] * x, 0) / sw;
  const my = ys.reduce((s, y, i) => s + ws[i] * y, 0) / sw;
  let sxx = 0, sxy = 0, syy = 0;
  for (let i = 0; i < ts.length; i++) {
    sxx += ws[i] * (ts[i] - mt) * (ts[i] - mt);
    sxy += ws[i] * (ts[i] - mt) * (ys[i] - my);
    syy += ws[i] * (ys[i] - my) * (ys[i] - my);
  }
  if (sxx <= 1e-14) return null;
  const beta = sxy / sxx;
  const alpha = my - beta * mt;
  let sse = 0;
  for (let i = 0; i < ts.length; i++) {
    const e = ys[i] - (alpha + beta * ts[i]);
    sse += ws[i] * e * e;
  }
  return {
    alpha,
    beta,
    dbl: beta > 0 ? (1 / beta) : null,
    r2: syy > 1e-14 ? (1 - sse / syy) : 0
  };
}

function fitWLSHinge(us, ys, ws) {
  const nPre = us.filter(u => u < 0).length;
  const nPost = us.filter(u => u >= 0).length;
  if (nPre < 2 || nPost < 2) return null;
  const XtWX = [[0,0,0],[0,0,0],[0,0,0]];
  const XtWy = [0,0,0];
  for (let k = 0; k < us.length; k++) {
    const row = [1, Math.min(us[k], 0), Math.max(us[k], 0)];
    for (let i = 0; i < 3; i++) {
      XtWy[i] += ws[k] * row[i] * ys[k];
      for (let j = 0; j < 3; j++) XtWX[i][j] += ws[k] * row[i] * row[j];
    }
  }
  const sol = solve3x3(XtWX, XtWy);
  if (!sol) return null;
  const [ak, bPre, bPost] = sol;
  return {
    ak, bPre, bPost,
    dBeta: bPost - bPre,
    dblPre: bPre > 0 ? (1 / bPre) : null,
    dblPost: bPost > 0 ? (1 / bPost) : null
  };
}

function fmtDblJs(d) {
  return (d !== null && d > 0) ? `${d.toFixed(1)} ${t("days", "天")}` : t("No positive doubling", "斜率非正（不报倍增）");
}

function filterSample(allSys, sampleKey, metricKey) {
  let kept = allSys.slice();
  if (sampleKey === "noprev") {
    kept = kept.filter(s => !s.is_preview);
  } else if (sampleKey === "frontier") {
    const byDate = {};
    allSys.forEach(s => {
      if (!byDate[s.date] || s[metricKey] > byDate[s.date][metricKey]) byDate[s.date] = s;
    });
    kept = [];
    let rmax = -1;
    Object.keys(byDate).sort().forEach(d => {
      if (byDate[d][metricKey] > rmax) {
        kept.push(byDate[d]);
        rmax = byDate[d][metricKey];
      }
    });
  } else if (sampleKey === "drop_m01") {
    kept = kept.filter(s => s.model !== 1);
  } else if (sampleKey === "from2024") {
    kept = kept.filter(s => s.date >= "2024-01-01");
  } else if (sampleKey === "nolast") {
    kept = kept.filter(s => s.date !== "2026-04-07");
  }

  let ws = kept.map(() => 1.0);
  if (sampleKey === "monthbal") {
    const mcnt = {};
    kept.forEach(s => { mcnt[s.month] = (mcnt[s.month] || 0) + 1; });
    const nM = Object.keys(mcnt).length;
    ws = kept.map(s => (kept.length / nM) / mcnt[s.month]);
  }
  return { kept, ws };
}

function renderInteractiveTrend() {
  const metricKey = document.getElementById("sel-metric").value;
  const sampleKey = document.getElementById("sel-sample").value;

  const warnEl = document.getElementById("base-warn-banner");
  if (metricKey === "base_fixed_p50") {
    warnEl.style.display = "block";
    warnEl.innerHTML = t(
      "<strong>Diagnostic Warning (Do Not Substitute for Published p50):</strong> Fitting on measured-timing tasks only (<code>timing=baseline</code>, 154–162 tasks, max task duration <strong>1,111.9 min / 18.5 h</strong>) forces top systems far outside observed task support: <strong>M19 Claude Opus 4.6</strong> extrapolates to <code>2,410.8 min</code> (2.2&times; max task) and <strong>M23 Claude Mythos Preview</strong> extrapolates to <code>4,864.9 min</code> (4.4&times; max task, with sparse-failure warning).",
      "<strong>退化与超范围外推警示（严禁替代公开 p50 值）：</strong>仅用实测计时题（<code>timing=baseline</code>，154–162 题，实测题最大时长上限 <strong>1,111.9 分钟 / 18.5 小时</strong>）拟合时，顶部模型通过率过高导致拟合跨度严重超出实测支持范围外推：<strong>M19 Claude Opus 4.6</strong> 外推至 <code>2,410.8 分钟</code>（上限的 2.2 倍），<strong>M23 Claude Mythos Preview</strong> 外推至 <code>4,864.9 分钟</code>（上限的 4.4 倍且伴随稀疏失败尾部预警）。"
    );
  } else {
    warnEl.style.display = "none";
  }

  const { kept, ws } = filterSample(DATA.systems, sampleKey, metricKey);
  const keptIds = new Set(kept.map(s => s.model));
  const ts = kept.map(s => s.day_t);
  const us = kept.map(s => s.knot_u);
  const ys = kept.map(s => Math.log2(s[metricKey]));

  const ols = fitWLSLine(ts, ys, ws);
  const hng = fitWLSHinge(us, ys, ws);

  const preSys = kept.filter(s => s.knot_u < 0);
  const postSys = kept.filter(s => s.knot_u >= 0);
  const preSpan = preSys.length ? (preSys[preSys.length - 1].day_t - preSys[0].day_t) : 0;
  const postSpan = postSys.length ? (postSys[postSys.length - 1].day_t - postSys[0].day_t) : 0;

  const accTxt = !hng ? t("Insufficient data", "分段数据不足")
    : (hng.dBeta > 0 ? t("Faster post-2025 (+)", "2025 后斜率更陡 (+)") : t("Slower post-2025 (−)", "2025 后斜率放缓 (−)"));

  const strip = document.getElementById("live-strip");
  const cards = [
    [t("Included Systems", "纳入系统数"), `${kept.length} / 23`, `${kept[0].date} .. ${kept[kept.length-1].date}`],
    [t("Overall Doubling Time", "全区间翻倍周期"), ols ? fmtDblJs(ols.dbl) : "—", ols ? `R² = ${ols.r2.toFixed(3)} · β = ${ols.beta.toFixed(5)}/d` : ""],
    [t("Pre-2025 Segment", "2025-01-01 前分段"), hng ? fmtDblJs(hng.dblPre) : "—", t(`${preSys.length} sys (${preSpan}d span)`, `${preSys.length} 个系统（跨 ${preSpan} 天）`)],
    [t("Post-2025 Segment", "2025-01-01 后分段"), hng ? fmtDblJs(hng.dblPost) : "—", t(`${postSys.length} sys (${postSpan}d span)`, `${postSys.length} 个系统（跨 ${postSpan} 天）`)],
    [t("Hinge Slope Diff (Δβ)", "连续分段斜率差 Δβ"), hng ? `${hng.dBeta >= 0 ? "+" : ""}${hng.dBeta.toFixed(5)}` : "—", accTxt]
  ];
  strip.innerHTML = cards.map(([k, v, s]) => `<div class="mini-stat"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`).join("");

  // Render SVG Time-Trend Scatter
  const W = 900, H = 355, padL = 74, padR = 28, padT = 28, padB = 44;
  const pw = W - padL - padR, ph = H - padT - padB;
  const minT = -20, maxT = 1145; // days since 2023-03-14 (knot 2025-01-01 = day 659)
  const knotT = 659;
  const allVals = DATA.systems.map(s => Math.log2(s[metricKey]));
  const minY = Math.min(-1.2, Math.floor(Math.min(...allVals) * 2) / 2);
  const maxY = Math.max(10.6, Math.ceil(Math.max(...allVals) * 2) / 2);

  const xMap = td => padL + ((td - minT) / (maxT - minT)) * pw;
  const yMap = l2 => padT + (1 - (l2 - minY) / (maxY - minY)) * ph;

  let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="min-width:700px; display:block; font-family:inherit;">`;
  // Shaded post-2025 region
  const kx = xMap(knotT);
  svg += `<rect x="${kx}" y="${padT}" width="${padL + pw - kx}" height="${ph}" fill="#f8fafc"/>`;
  svg += `<line x1="${kx}" y1="${padT}" x2="${kx}" y2="${padT + ph}" stroke="#64748b" stroke-width="1.5" stroke-dasharray="5,4"/>`;
  svg += `<text x="${kx + 6}" y="${padT + 14}" font-size="11" font-weight="700" fill="#475569">2025-01-01 ${t("Knot", "分段节点")}</text>`;

  // Horizontal grid lines in human-friendly durations
  const yTicks = [
    [Math.log2(0.5), "0.5m"],
    [Math.log2(1), "1m"],
    [Math.log2(4), "4m"],
    [Math.log2(15), "15m"],
    [Math.log2(60), "1h (60m)"],
    [Math.log2(240), "4h (240m)"],
    [Math.log2(960), "16h (960m)"],
    [Math.log2(3840), "64h"]
  ];
  yTicks.forEach(([l2, lbl]) => {
    if (l2 < minY || l2 > maxY) return;
    const yp = yMap(l2);
    svg += `<line x1="${padL}" y1="${yp}" x2="${padL + pw}" y2="${yp}" stroke="#e2e8f0" stroke-width="1"/>`;
    svg += `<text x="${padL - 8}" y="${yp + 4}" font-size="11" fill="#64748b" text-anchor="end">${lbl}</text>`;
  });

  // If baseline-only, draw max observed baseline support ceiling (1,111.9 min)
  if (metricKey === "base_fixed_p50") {
    const supY = yMap(Math.log2(1111.9));
    svg += `<line x1="${padL}" y1="${supY}" x2="${padL + pw}" y2="${supY}" stroke="#dc2626" stroke-width="1.6" stroke-dasharray="3,3"/>`;
    svg += `<text x="${padL + 8}" y="${supY - 5}" font-size="11" font-weight="700" fill="#dc2626">${t("Max Measured Baseline Task Support = 1,111.9 min (18.5 h)", "实测计时题最大时长支持上限 = 1,111.9 分钟 (18.5 小时)")}</text>`;
  }

  // X-axis calendar ticks
  const dateTicks = [
    [0, "2023-03"], [293, "2024-01"], [475, "2024-07"],
    [659, "2025-01"], [840, "2025-07"], [1024, "2026-01"], [1120, "2026-04"]
  ];
  dateTicks.forEach(([td, lbl]) => {
    const xp = xMap(td);
    svg += `<line x1="${xp}" y1="${padT + ph}" x2="${xp}" y2="${padT + ph + 5}" stroke="#94a3b8"/>`;
    svg += `<text x="${xp}" y="${padT + ph + 18}" font-size="11" fill="#475569" text-anchor="middle">${lbl}</text>`;
  });
  svg += `<text x="${padL + pw / 2}" y="${H - 5}" font-size="11.5" fill="#475569" text-anchor="middle">${t("System Release Date (Continuous Days)", "系统发布日期（按连续日历天拟合）")}</text>`;

  // Overall OLS dashed line
  if (ols) {
    const t0 = kept[0].day_t, t1 = kept[kept.length - 1].day_t;
    svg += `<line x1="${xMap(t0)}" y1="${yMap(ols.alpha + ols.beta * t0)}" x2="${xMap(t1)}" y2="${yMap(ols.alpha + ols.beta * t1)}" stroke="#64748b" stroke-width="2" stroke-dasharray="6,4"/>`;
  }

  // Continuous 2025-01-01 Hinge solid 2-segment polyline
  if (hng) {
    const tStart = kept[0].day_t;
    const tEnd = kept[kept.length - 1].day_t;
    const uStart = tStart - knotT;
    const uEnd = tEnd - knotT;
    const yStart = hng.ak + hng.bPre * Math.min(uStart, 0);
    const yKnot = hng.ak;
    const yEnd = hng.ak + hng.bPost * Math.max(uEnd, 0);
    const hCol = hng.dBeta >= 0 ? "#0f766e" : "#b45309";
    svg += `<polyline fill="none" stroke="${hCol}" stroke-width="2.6" points="${xMap(tStart).toFixed(1)},${yMap(yStart).toFixed(1)} ${xMap(knotT).toFixed(1)},${yMap(yKnot).toFixed(1)} ${xMap(tEnd).toFixed(1)},${yMap(yEnd).toFixed(1)}"/>`;
  }

  // System points (excluded dimmed, included bold)
  DATA.systems.forEach(s => {
    const active = keptIds.has(s.model);
    const val = s[metricKey];
    const xp = xMap(s.day_t), yp = yMap(Math.log2(val));
    const outSup = (metricKey === "base_fixed_p50" && val > 1111.9);
    const fill = !active ? "#cbd5e1" : (outSup ? "#dc2626" : (s.is_preview ? "#7c3aed" : "#1d4ed8"));
    const r = active ? 5.0 : 3.6;
    svg += `<circle cx="${xp.toFixed(1)}" cy="${yp.toFixed(1)}" r="${r}" fill="${fill}" stroke="#fff" stroke-width="1.3"><title>M${String(s.model).padStart(2,"0")} ${s.name} (${s.date}): ${val.toFixed(2)} min</title></circle>`;
    if ([1, 2, 3, 5, 9, 11, 14, 19, 22, 23].includes(s.model)) {
      const shortName = `M${String(s.model).padStart(2,"0")}`;
      svg += `<text x="${xp.toFixed(1)}" y="${(yp - 7).toFixed(1)}" font-size="10" fill="${active ? "#1e293b" : "#94a3b8"}" text-anchor="middle">${shortName}</text>`;
    }
  });

  // Legend
  svg += `<line x1="${padL+8}" y1="${padT+12}" x2="${padL+28}" y2="${padT+12}" stroke="#64748b" stroke-width="2" stroke-dasharray="5,3"/><text x="${padL+33}" y="${padT+16}" font-size="11" fill="#334155">${t("Single Overall Line", "全区间单斜率直线")}</text>`;
  svg += `<line x1="${padL+165}" y1="${padT+12}" x2="${padL+185}" y2="${padT+12}" stroke="#0f766e" stroke-width="2.6"/><text x="${padL+190}" y="${padT+16}" font-size="11" fill="#334155">${t("2025-01-01 Continuous Hinge", "2025-01-01 连续分段折线")}</text>`;
  svg += `<circle cx="${padL+375}" cy="${padT+12}" r="4.5" fill="#1d4ed8"/><text x="${padL+384}" y="${padT+16}" font-size="11" fill="#334155">${t("Included Release", "纳入正式系统")}</text>`;
  svg += `<circle cx="${padL+495}" cy="${padT+12}" r="4.5" fill="#7c3aed"/><text x="${padL+504}" y="${padT+16}" font-size="11" fill="#334155">${t("Preview", "预览系统")}</text>`;

  svg += `</svg>`;
  document.getElementById("scatter-box").innerHTML = svg;
}

function renderStaticTables() {
  // Section 2: Published p50 & p80 cohort sensitivity
  const specLabels = {
    "primary_all23_equal_wt": ["All 23 Systems — Equal Weight (Primary)", "全部 23 个系统 — 等权重（主口径）"],
    "exclude_previews_21": ["Exclude All Previews (21 Systems)", "排除所有预览系统（21 个系统）"],
    "record_frontier_own": ["Release-Date Running Record Highs (Frontier)", "按发布日只保留当时新高（前沿记录）"],
    "month_balanced_all23": ["Month-Balanced Equal Month Weight (23 Systems)", "按发布月份均衡权重（23 个系统）"],
    "exclude_last_date_22": ["Exclude Final Release Date 2026-04-07 (22 Systems)", "剔除最后一个日期 2026-04-07（22 个系统）"],
    "exclude_first_point_M01_22": ["Drop Only M01 GPT-4 0314 (22 Systems — Minimal Counterexample)", "仅剔除首点 M01 GPT-4 0314（22 系统 — 最小翻转反例）"],
    "from_2024_onward_21": ["Start from 2024-01-01 Onward (21 Systems)", "改从 2024-01-01 起算（21 个系统）"],
    "from_2024_exclude_previews_19": ["Start from 2024-01-01 & Exclude Previews (19 Systems)", "2024 起算且排除预览系统（19 个系统）"]
  };

  document.getElementById("pub-trend-thead").innerHTML = `<tr>
    <th>${t("Horizon", "指标")}</th>
    <th>${t("Sample / Weighting Specification", "样本 / 加权口径")}</th>
    <th class="num">${t("N (Pre/Post)", "系统数(前/后)")}</th>
    <th class="num">${t("Span (Pre/Post d)", "跨度天(前/后)")}</th>
    <th class="num">${t("Overall Doubling", "全区间倍增天数")}</th>
    <th class="num">${t("Pre-2025 Hinge", "2025前倍增天数")}</th>
    <th class="num">${t("Post-2025 Hinge", "2025后倍增天数")}</th>
    <th class="num">${t("Δβ (log2/day)", "分段斜率差 Δβ")}</th>
    <th>${t("Direction", "加速度方向")}</th>
  </tr>`;

  const wantedOrder = [
    "primary_all23_equal_wt", "exclude_previews_21", "record_frontier_own",
    "month_balanced_all23", "exclude_last_date_22", "exclude_first_point_M01_22",
    "from_2024_onward_21", "from_2024_exclude_previews_19"
  ];
  const pubRows = [];
  ["published_p50", "published_p80"].forEach(m => {
    wantedOrder.forEach(sp => {
      const found = DATA.pub_trends.find(r => r.metric === m && r.spec === sp);
      if (found) pubRows.push(found);
    });
  });

  document.getElementById("pub-trend-tbody").innerHTML = pubRows.map(r => {
    const [enL, zhL] = specLabels[r.spec] || [r.spec, r.spec];
    const isPrim = (r.metric === "published_p50" && r.spec === "primary_all23_equal_wt");
    const isFlip = r.hinge_accel_direction === "SLOWER_POST_2025";
    const mTag = r.metric === "published_p50" ? "<strong>p50</strong>" : "p80";
    const badge = isFlip
      ? `<span class="badge b-slow">${t("Slower Post-2025", "后期放缓 (−)")}</span>`
      : `<span class="badge b-fast">${t("Faster Post-2025", "后期加快 (+)")}</span>`;
    return `<tr class="${isPrim ? "highlight-row" : (isFlip ? "flip-row" : "")}">
      <td>${mTag}</td>
      <td>${t(enL, zhL)}</td>
      <td class="num">${r.n_systems} (${r.n_pre_2025}/${r.n_post_2025})</td>
      <td class="num">${r.pre_span_days} / ${r.post_span_days}</td>
      <td class="num"><strong>${r.overall_doubling_days} d</strong></td>
      <td class="num">${r.hinge_doubling_pre_days} d</td>
      <td class="num">${r.hinge_doubling_post_days} d</td>
      <td class="num">${r.hinge_delta_beta}</td>
      <td>${badge}</td>
    </tr>`;
  }).join("");

  // LOSO table (published_p50)
  document.getElementById("loso-thead").innerHTML = `<tr>
    <th>${t("Dropped System", "剔除单个系统")}</th>
    <th>${t("Date", "发布日")}</th>
    <th class="num">${t("Overall D", "全区间倍增")}</th>
    <th class="num">${t("Pre → Post D", "前 → 后倍增")}</th>
    <th class="num">Δβ</th>
  </tr>`;
  document.getElementById("loso-tbody").innerHTML = DATA.loso
    .filter(r => r.metric === "published_p50")
    .map(r => {
      const flip = r.hinge_accel_direction === "SLOWER_POST_2025";
      return `<tr class="${flip ? "flip-row" : ""}">
        <td><strong>M${String(r.dropped_model).padStart(2,"0")} ${r.dropped_name.replace(" (Inspect)","")}</strong></td>
        <td>${r.dropped_date}</td>
        <td class="num">${r.overall_doubling_days} d</td>
        <td class="num">${r.hinge_doubling_pre_days} → ${r.hinge_doubling_post_days} d</td>
        <td class="num"><strong>${r.hinge_delta_beta}</strong></td>
      </tr>`;
    }).join("");

  // Section 3: Item-level subset trends
  const subWanted = [
    ["rep_full_csv_wt__all23", "Full 228-Task Pool (Official CSV Weights, All 23)", "全 228 题池复现（官方 CSV 权重，全 23 系统）"],
    ["rep_full_eval_exact_wt__all23", "Full 228-Task Pool (Exact 1/sqrt(N_fam) Weights, All 23)", "全 228 题池复现（精确 1/sqrt(N_fam) 权重，全 23 系统）"],
    ["drop_2to4h_fixed_wt__all23", "Drop 2–4h (7 Tasks) — Fixed CSV Weights (All 23)", "删去 2–4h 七道题 — 保持原权重固定（全 23 系统）"],
    ["drop_2to4h_recomp_global_wt__all23", "Drop 2–4h (7 Tasks) — Recomputed Family Weights (All 23)", "删去 2–4h 七道题 — 按任务族重算权重（全 23 系统）"],
    ["drop_2to4h_fixed_wt__exclude_previews_21", "Drop 2–4h (7 Tasks) — Exclude Previews (21 Systems)", "删去 2–4h 七道题 — 排除预览系统（21 系统）"],
    ["drop_2to4h_fixed_wt__from_2024_onward_21", "Drop 2–4h (7 Tasks) — Start from 2024 Onward (21 Systems)", "删去 2–4h 七道题 — 2024 年起算（21 系统）"],
    ["baseline_only_fixed_wt__all23", "Diagnostic Only: Measured Timing (timing=baseline, Fixed Wt)*", "退化诊断：仅实测计时题 (timing=baseline, 固定权重)*"],
    ["baseline_only_recomp_wt__all23", "Diagnostic Only: Measured Timing (timing=baseline, Recomp Wt)*", "退化诊断：仅实测计时题 (timing=baseline, 重算权重)*"]
  ];
  const subMap = Object.fromEntries(DATA.subset_trends.map(r => [r.spec, r]));
  document.getElementById("sub-trend-thead").innerHTML = `<tr>
    <th>${t("Item-Level Task-Pool & Weighting Variant (Fixed System Dates)", "题级曲线拟合与删题变体（固定相同系统日期）")}</th>
    <th class="num">${t("Sys", "系统")}</th>
    <th class="num">${t("Overall Doubling", "全区间倍增天数")}</th>
    <th class="num">${t("Pre-2025 Hinge", "2025前倍增")}</th>
    <th class="num">${t("Post-2025 Hinge", "2025后倍增")}</th>
    <th class="num">${t("Δβ (log2/day)", "斜率差 Δβ")}</th>
    <th>${t("Direction", "加速度方向")}</th>
  </tr>`;
  document.getElementById("sub-trend-tbody").innerHTML = subWanted.map(([k, enL, zhL], idx) => {
    const r = subMap[k];
    if (!r) return "";
    const flip = r.hinge_accel_direction === "SLOWER_POST_2025";
    const badge = flip
      ? `<span class="badge b-slow">${t("Slower Post-2025", "后期放缓 (−)")}</span>`
      : `<span class="badge b-fast">${t("Faster Post-2025", "后期加快 (+)")}</span>`;
    return `<tr class="${idx === 0 ? "highlight-row" : (flip ? "flip-row" : "")}">
      <td>${t(enL, zhL)}</td>
      <td class="num">${r.n_systems}</td>
      <td class="num"><strong>${r.overall_doubling_days} d</strong></td>
      <td class="num">${r.hinge_doubling_pre_days} d</td>
      <td class="num">${r.hinge_doubling_post_days} d</td>
      <td class="num">${r.hinge_delta_beta}</td>
      <td>${badge}</td>
    </tr>`;
  }).join("");

  // LOFO top families table
  const topLofo = DATA.lofo.slice().sort((a, b) => Math.abs(parseFloat(b.max_single_system_signed_pct)) - Math.abs(parseFloat(a.max_single_system_signed_pct))).slice(0, 14);
  document.getElementById("lofo-thead").innerHTML = `<tr>
    <th>${t("Fam", "族")}</th>
    <th class="num">${t("Tasks", "题数")}</th>
    <th class="num">${t("Fixed-Wt D", "固定权重倍增")}</th>
    <th class="num">${t("Recomp D", "重算权重倍增")}</th>
    <th class="num">${t("Shift", "变动")}</th>
    <th>${t("Largest Single-System p50 Shift", "单系统最大 p50 变化")}</th>
  </tr>`;
  document.getElementById("lofo-tbody").innerHTML = topLofo.map(r => `<tr>
    <td><strong>F${String(r.dropped_family).padStart(2,"0")}</strong></td>
    <td class="num">${r.items_in_family}</td>
    <td class="num">${r.overall_doubling_days_fixed_wt} d</td>
    <td class="num">${r.overall_doubling_days_recomp_wt} d</td>
    <td class="num">${r.doubling_shift_vs_full_days} d</td>
    <td>${r.max_single_system_p50_shift}</td>
  </tr>`).join("");

  // Complete 23-system reconciliation & deletion table
  document.getElementById("recon-thead").innerHTML = `<tr>
    <th>ID</th>
    <th>${t("System", "系统")}</th>
    <th>${t("Date", "日期")}</th>
    <th class="num">${t("Pub p50 (m)", "公开 p50")}</th>
    <th class="num">${t("Rep p50 (Δ%)", "复现 p50 (差%)")}</th>
    <th class="num">${t("Drop 2–4h Fixed (Δ%)", "删2-4h固定权重")}</th>
    <th class="num">${t("Drop 2–4h Recomp (Δ%)", "删2-4h重算权重")}</th>
    <th class="num">${t("Baseline-Only p50*", "仅实测计时 p50*")}</th>
    <th>${t("Baseline-Only Fit Status*", "仅实测计时诊断状态*")}</th>
  </tr>`;
  document.getElementById("recon-tbody").innerHTML = DATA.systems.map(s => {
    const prevB = s.is_preview ? ` <span class="badge b-prev">${t("Preview", "预览")}</span>` : "";
    const stB = s.base_status === "OK"
      ? `<span class="badge b-ok">OK (&le;1,111.9m)</span>`
      : `<span class="badge b-warn">${s.base_status}</span>`;
    return `<tr>
      <td>M${String(s.model).padStart(2,"0")}</td>
      <td><strong>${s.name}</strong>${prevB}</td>
      <td>${s.date}</td>
      <td class="num">${s.pub_p50.toFixed(2)}</td>
      <td class="num">${s.rep_p50.toFixed(2)} (<code>${s.rep_vs_pub_pct >= 0 ? "+" : ""}${s.rep_vs_pub_pct.toFixed(3)}%</code>)</td>
      <td class="num">${s.no24_fixed_p50.toFixed(2)} (<strong>+${s.no24_fixed_pct.toFixed(1)}%</strong>)</td>
      <td class="num">${s.no24_recomp_p50.toFixed(2)} (+${s.no24_recomp_pct.toFixed(1)}%)</td>
      <td class="num">${s.base_fixed_p50.toFixed(1)}</td>
      <td>${stB}</td>
    </tr>`;
  }).join("");

  // Section 4: Synchronized family bootstrap
  const bootLabels = {
    "overall_doubling_days_full_suite": ["Overall p50 Doubling Days (Full 228-Task Suite)", "全题库 23 系统整体 p50 倍增天数"],
    "overall_doubling_days_drop_2to4h_7items": ["Overall p50 Doubling Days (Drop 2–4h 7 Tasks)", "删去 2–4h 七题后整体 p50 倍增天数"],
    "paired_doubling_days_diff_drop2to4h_minus_full": ["Paired Difference: (Drop 2–4h) minus (Full Suite) Days", "成对差值：(删 2–4h 七题) 减 (全题库) 天数"],
    "hinge_doubling_pre_2025_days_full": ["2025-01-01 Hinge: Pre-2025 Doubling Days (Full)", "2025-01-01 分段：前期倍增天数（全题库）"],
    "hinge_doubling_post_2025_days_full": ["2025-01-01 Hinge: Post-2025 Doubling Days (Full)", "2025-01-01 分段：后期倍增天数（全题库）"],
    "hinge_delta_beta_post_minus_pre_full": ["2025-01-01 Hinge Slope Diff Δβ (Full, All 23 Fixed)", "2025-01-01 分段斜率差 Δβ（固定全 23 系统）"],
    "hinge_delta_beta_post_minus_pre_drop_2to4h": ["2025-01-01 Hinge Slope Diff Δβ (Drop 2–4h, All 23 Fixed)", "2025-01-01 分段斜率差 Δβ（删 2–4h 七题）"]
  };
  document.getElementById("boot-thead").innerHTML = `<tr>
    <th>${t("Synchronized 79-Family Cluster Bootstrap Quantity", "79 任务族全系统同步重抽样指标 (B=1,000)")}</th>
    <th class="num">${t("Point Est", "点估计")}</th>
    <th class="num">${t("95% Sync CI", "95% 同步重抽区间")}</th>
  </tr>`;
  document.getElementById("boot-tbody").innerHTML = DATA.boot_summary.map(r => {
    const [enL, zhL] = bootLabels[r.quantity] || [r.quantity, r.quantity];
    return `<tr>
      <td>${t(enL, zhL)}</td>
      <td class="num"><strong>${r.point_estimate}</strong></td>
      <td class="num">[${r.boot_p025}, ${r.boot_p975}]</td>
    </tr>`;
  }).join("");

  // Sources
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
  document.getElementById("min-counterexample-box").innerHTML = dict.min_ce_html;
  document.getElementById("sys-vs-trend-box").innerHTML = dict.sys_vs_trend_html;
  document.getElementById("editorial-verdict-box").innerHTML = dict.ed_box_html;
  renderInteractiveTrend();
  renderStaticTables();
}

window.addEventListener("hashchange", () => {
  if (location.hash === "#zh" && CUR_LANG !== "zh") setLang("zh");
  if (location.hash !== "#zh" && CUR_LANG !== "en") setLang("en");
});

setLang(CUR_LANG);
</script>
</body>
</html>
"""


def main():
    payload = build_payload()
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    html_out = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", payload_json)
    out_path = ROOT / "HorizonPace.html"
    out_path.write_text(html_out, encoding="utf-8")
    print(f"Wrote HorizonPace.html ({out_path.stat().st_size:,d} bytes)")


if __name__ == "__main__":
    main()
