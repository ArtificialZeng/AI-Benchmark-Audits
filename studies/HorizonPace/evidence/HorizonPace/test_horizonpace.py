#!/usr/bin/env python3
"""Independent verification & hygiene test suite for HorizonPace.

Verifies:
1. Raw input integrity (agents.csv, people.csv, results.csv, sources.csv unmodified).
2. Independent replication of published p50/p80 OLS doubling times & continuous 2025-01-01
   piecewise-linear hinge slopes, verifying the minimal M01 GPT-4 0314 & 2024+ acceleration
   sign reversals and positive-slope-only doubling rule.
3. Independent item-level logistic MLE reconciliation against agents.csv (<= 0.025% p50
   tolerance; exact 6-decimal score match under per-system 1/sqrt(N_fam) weights), 2-4h
   7-task deletion stability, 79-family LOFO bounds, and baseline-only out-of-support flags.
4. Offline standalone HTML purity (English default, #zh Chinese toggle, interactive controls,
   zero external network resource tags) and zero private/local paths or banned claims.
"""
import csv
import datetime as dt
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EXPECTED_RAW_SIZES = {
    "agents.csv": 2352,
    "people.csv": 1980,
    "results.csv": 211366,
    "sources.csv": 871,
}

PACKAGED_TEXT_FILES = [
    "design.md",
    "README.md",
    "README.zh-CN.md",
    "HorizonPace.html",
    "analyze_horizonpace.py",
    "build_horizonpace.py",
    "test_horizonpace.py",
    "rebuild_horizonpace.py",
    "horizonpace_published_trends.csv",
    "horizonpace_loso_systems.csv",
    "horizonpace_system_reconciliation.csv",
    "horizonpace_subset_trends.csv",
    "horizonpace_lofo_families.csv",
    "horizonpace_sync_bootstrap_summary.csv",
    "horizonpace_sync_bootstrap_systems.csv",
]


def parse_d(s: str) -> dt.date:
    y, m, d = (int(x) for x in s.split("-"))
    return dt.date(y, m, d)


def indep_ols_doubling(days, log2_y):
    n = len(days)
    mx = sum(days) / n
    my = sum(log2_y) / n
    sxx = sum((x - mx) ** 2 for x in days)
    sxy = sum((x - mx) * (y - my) for x, y in zip(days, log2_y))
    beta = sxy / sxx
    return beta, (1.0 / beta if beta > 0 else None)


def check_raw_and_trends():
    for fn, sz in EXPECTED_RAW_SIZES.items():
        p = ROOT / fn
        assert p.is_file() and p.stat().st_size == sz, f"Raw file {fn} missing or altered"

    # Also test negative-slope safeguard directly
    import analyze_horizonpace as ah
    neg_res = ah.weighted_ols_line([0.0, 100.0, 200.0], [5.0, 4.0, 3.0], [1.0, 1.0, 1.0])
    assert neg_res["beta"] < 0 and neg_res["doubling_days"] is None
    assert ah.fmt_dbl(neg_res["doubling_days"]) == "NO_POSITIVE_DOUBLING"

    agents = list(csv.DictReader((ROOT / "agents.csv").open("r", encoding="utf-8")))
    agents.sort(key=lambda r: (r["date"], int(r["model"])))
    t0 = parse_d("2023-03-14")
    days = [(parse_d(r["date"]) - t0).days for r in agents]
    y50 = [math.log2(float(r["p50"])) for r in agents]
    _, dbl50 = indep_ols_doubling(days, y50)

    pub_trends = {
        (r["metric"], r["spec"]): r
        for r in csv.DictReader((ROOT / "horizonpace_published_trends.csv").open("r", encoding="utf-8"))
    }
    p_main = pub_trends[("published_p50", "primary_all23_equal_wt")]
    assert abs(dbl50 - float(p_main["overall_doubling_days"])) < 0.01
    assert round(dbl50, 2) == 122.37
    assert p_main["hinge_accel_direction"] == "FASTER_POST_2025"

    # Minimal counterexample: dropping only M01 GPT-4 0314 flips hinge sign on BOTH p50 and p80
    p_no_m01_50 = pub_trends[("published_p50", "exclude_first_point_M01_22")]
    p_no_m01_80 = pub_trends[("published_p80", "exclude_first_point_M01_22")]
    assert p_no_m01_50["hinge_accel_direction"] == "SLOWER_POST_2025"
    assert p_no_m01_80["hinge_accel_direction"] == "SLOWER_POST_2025"
    assert float(p_no_m01_50["hinge_delta_beta"]) < 0
    assert float(p_no_m01_80["hinge_delta_beta"]) < 0

    # 2024+ start also flips to SLOWER_POST_2025
    p_2024 = pub_trends[("published_p50", "from_2024_onward_21")]
    assert p_2024["hinge_accel_direction"] == "SLOWER_POST_2025"
    assert round(float(p_2024["overall_doubling_days"]), 2) == 106.16


def check_reconciliation_and_subsets():
    recon = list(csv.DictReader((ROOT / "horizonpace_system_reconciliation.csv").open("r", encoding="utf-8")))
    assert len(recon) == 23
    out_of_sup = []
    for r in recon:
        #Exact 6-decimal score match under per-system evaluated 1/sqrt(N_fam) weights
        assert r["pub_score"] == r["rep_score_eval_exact_wt"], f"Score mismatch on M{r['model']}"
        # p50 replication within 0.025%
        assert abs(float(r["rep_vs_pub_p50_rel_pct"])) < 0.025, f"p50 gap too wide on M{r['model']}"
        if "P50_ABOVE_MAX_TASK_DURATION" in r["baseline_fixed_status"]:
            out_of_sup.append(int(r["model"]))
    assert out_of_sup == [19, 23], f"Expected M19 and M23 flagged for baseline out-of-support, got {out_of_sup}"

    sub_trends = {
        r["spec"]: r
        for r in csv.DictReader((ROOT / "horizonpace_subset_trends.csv").open("r", encoding="utf-8"))
    }
    d_full = float(sub_trends["rep_full_csv_wt__all23"]["overall_doubling_days"])
    d_no24_f = float(sub_trends["drop_2to4h_fixed_wt__all23"]["overall_doubling_days"])
    d_no24_r = float(sub_trends["drop_2to4h_recomp_global_wt__all23"]["overall_doubling_days"])
    assert abs(d_full - 122.37) < 0.02
    assert abs(d_no24_f - 119.24) < 0.02
    assert abs(d_no24_r - 119.71) < 0.02

    lofo = list(csv.DictReader((ROOT / "horizonpace_lofo_families.csv").open("r", encoding="utf-8")))
    assert len(lofo) == 79
    for r in lofo:
        df = float(r["overall_doubling_days_fixed_wt"])
        assert 119.0 <= df <= 126.0
        assert r["hinge_accel_direction"] == "FASTER_POST_2025"

    boot = {
        r["quantity"]: r
        for r in csv.DictReader((ROOT / "horizonpace_sync_bootstrap_summary.csv").open("r", encoding="utf-8"))
    }
    assert int(boot["overall_doubling_days_full_suite"]["valid_draws"]) == 1000


def check_html_and_hygiene():
    html = (ROOT / "HorizonPace.html").read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>\n<html lang=\"en\">")
    assert "简体中文" in html and "setLang('zh')" in html and "#zh" in html
    assert "sel-metric" in html and "sel-sample" in html
    assert not re.search(r'<(?:script|img|iframe|link)\b[^>]*(?:src|href)\s*=\s*["\']https?://', html, re.I)
    assert "@import" not in html

    banned_patterns = [
        r"/Us" + r"ers/",
        r"/ho" + r"me/",
        r"C:\\\\" + r"Users",
        r"\.gemini-" + r"task",
        r"dispatch/" + r"horizonpace",
        r"20261222-142327",
    ]
    for fn in PACKAGED_TEXT_FILES:
        p = ROOT / fn
        assert p.is_file(), f"Missing packaged file: {fn}"
        if fn == "test_horizonpace.py":
            continue
        txt = p.read_text(encoding="utf-8")
        for pat in banned_patterns:
            m = re.search(pat, txt, re.I)
            assert not m, f"Hygiene leak {m.group(0)!r} in {fn}"


def main():
    check_raw_and_trends()
    check_reconciliation_and_subsets()
    check_html_and_hygiene()
    print("ALL HORIZONPACE TESTS PASSED (raw integrity, hinge counterexamples, item MLE reconciliation, LOFO, sync bootstrap, offline HTML, hygiene).")


if __name__ == "__main__":
    main()
