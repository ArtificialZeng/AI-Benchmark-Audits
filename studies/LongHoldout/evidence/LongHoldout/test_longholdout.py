#!/usr/bin/env python3
"""Independent verification, editorial downgrade & hygiene test suite for LongHoldout.

Verifies:
1. Strict leakage firewall: analyze_longholdout.py never accesses published full-sample
   slope, intercept, score, p50, p80, or crosscheck from agents.csv, and no training item
   ever enters holdout scoring.
2. Independent numerical replication of original 4h primary holdout AND post-hoc exploratory
   fixed-test comparisons (Fixed >=4h across <1h/<2h/<4h; Fixed >=8h across <1h/<2h/<4h/<8h),
   exact leakage-free 2h->4h two-term decomposition (Delta_test + Delta_train == Delta_total),
   and leave-one-2-to-4h-training-family-out (LO24FO).
3. Strict editorial downgrade hygiene: zero banned promotional or causal-overclaim terms
   across all packaged prose, HTML, design, and script files.
4. Standalone offline HTML purity (zero external network tags, English default + #zh switch,
   above-the-fold primary finding & core limitation cards, fixed-test & moving-cutoff modes).
5. Zero local machine paths, scheduler paths, or raw-input modifications.
"""
import ast
import csv
import hashlib
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent

FORBIDDEN_AGENT_COLS = {"slope", "intercept", "score", "p50", "p80", "crosscheck"}

PACKAGED_TEXT_FILES = [
    "design.md",
    "README.md",
    "README.zh-CN.md",
    "analyze_longholdout.py",
    "build_longholdout.py",
    "test_longholdout.py",
    "rebuild_longholdout.py",
    "LongHoldout.html",
    "longholdout_systems.csv",
    "longholdout_summary.csv",
    "longholdout_item_predictions_4h.csv",
    "longholdout_lotfo_4h.csv",
    "longholdout_overlap_timing.csv",
    "longholdout_missing_scope.csv",
    "longholdout_fixed_test_systems.csv",
    "longholdout_fixed_test_summary.csv",
    "longholdout_decomp_2to4h.csv",
    "longholdout_lo24fo.csv",
    "longholdout_2to4h_items.csv",
]

# Raw input file sizes to ensure raw inputs were never modified
EXPECTED_RAW_SIZES = {
    "agents.csv": 2352,
    "people.csv": 1980,
    "results.csv": 211366,
    "sources.csv": 871,
}


def independent_logistic_fit(xs, ys, ws):
    b0, b1 = 0.0, -0.2
    for _ in range(250):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for x, y, w in zip(xs, ys, ws):
            z = b0 + b1 * x
            p = 1.0 if z >= 35.0 else (0.0 if z <= -35.0 else 1.0 / (1.0 + math.exp(-z)))
            d = p - y
            pq = max(1e-12, p * (1.0 - p))
            g0 += w * d
            g1 += w * d * x
            h00 += w * pq
            h01 += w * pq * x
            h11 += w * pq * x * x
        if max(abs(g0), abs(g1)) < 1e-10:
            break
        det = h00 * h11 - h01 * h01
        b0 -= (h11 * g0 - h01 * g1) / det
        b1 -= (-h01 * g0 + h00 * g1) / det
    return b0, b1


def eval_wt(rows, b0, b1):
    wsum = sum(float(x["weight"]) for x in rows)
    pred = 100.0 * sum(
        float(x["weight"]) / (1.0 + math.exp(-(b0 + b1 * math.log2(float(x["minutes"])))))
        for x in rows
    ) / wsum
    act = 100.0 * sum(float(x["weight"]) * (int(x["wins"]) / int(x["runs"])) for x in rows) / wsum
    return pred, act, pred - act


def check_raw_inputs_and_firewall():
    for fname, sz in EXPECTED_RAW_SIZES.items():
        p = ROOT / fname
        assert p.is_file() and p.stat().st_size == sz, f"Raw input modified or missing: {fname}"

    src = (ROOT / "analyze_longholdout.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            assert node.value not in FORBIDDEN_AGENT_COLS, (
                f"Firewall violation: {node.value!r} referenced in analyze_longholdout.py"
            )


def check_numerical_and_decomposition():
    with (ROOT / "results.csv").open("r", encoding="utf-8") as f:
        raw = list(csv.DictReader(f))
    with (ROOT / "longholdout_summary.csv").open("r", encoding="utf-8") as f:
        sum_map = {r["spec"]: r for r in csv.DictReader(f)}
    with (ROOT / "longholdout_fixed_test_systems.csv").open("r", encoding="utf-8") as f:
        fixed_sys = list(csv.DictReader(f))
    with (ROOT / "longholdout_fixed_test_summary.csv").open("r", encoding="utf-8") as f:
        fixed_sum = {r["spec"]: r for r in csv.DictReader(f)}
    with (ROOT / "longholdout_decomp_2to4h.csv").open("r", encoding="utf-8") as f:
        decomp = list(csv.DictReader(f))
    with (ROOT / "longholdout_lo24fo.csv").open("r", encoding="utf-8") as f:
        lo24 = list(csv.DictReader(f))
    with (ROOT / "longholdout_item_predictions_4h.csv").open("r", encoding="utf-8") as f:
        item_rows = list(csv.DictReader(f))

    assert len(raw) == 5207 and len(item_rows) == 5207
    assert len(fixed_sys) == 23 * (3 + 4)  # 161 rows
    assert len(decomp) == 24

    # Verify zero training leakage in per-item predictions
    for r in item_rows:
        mins = float(r["minutes"])
        if mins < 120.0:
            assert r["err_fit2h_pp"] == "IN_TRAIN_LT_2H"
        if mins < 60.0:
            assert r["err_fit1h_pp"] == "IN_TRAIN_LT_1H"

    by_m = {}
    for r in raw:
        by_m.setdefault(int(r["model"]), []).append(r)

    # Replicate 2h -> 4h decomposition & fixed >=4h across all 23 systems
    d_tests, d_trains, d_tots = [], [], []
    e_1_4s, e_2_4s, e_4_4s = [], [], []
    for dr in decomp[:-1]:
        mid = int(dr["model"])
        mrows = by_m[mid]
        tr1 = [x for x in mrows if float(x["minutes"]) < 60.0]
        tr2 = [x for x in mrows if float(x["minutes"]) < 120.0]
        tr4 = [x for x in mrows if float(x["minutes"]) < 240.0]
        ts2 = [x for x in mrows if float(x["minutes"]) >= 120.0]
        ts4 = [x for x in mrows if float(x["minutes"]) >= 240.0]
        assert len(ts2) - len(ts4) == 7, f"M{mid} must have all 7 items in [120, 240)m"

        b0_1, b1_1 = independent_logistic_fit(
            [math.log2(float(x["minutes"])) for x in tr1],
            [int(x["wins"]) / int(x["runs"]) for x in tr1],
            [float(x["weight"]) for x in tr1],
        )
        b0_2, b1_2 = independent_logistic_fit(
            [math.log2(float(x["minutes"])) for x in tr2],
            [int(x["wins"]) / int(x["runs"]) for x in tr2],
            [float(x["weight"]) for x in tr2],
        )
        b0_4, b1_4 = independent_logistic_fit(
            [math.log2(float(x["minutes"])) for x in tr4],
            [int(x["wins"]) / int(x["runs"]) for x in tr4],
            [float(x["weight"]) for x in tr4],
        )
        _, _, e_1_4 = eval_wt(ts4, b0_1, b1_1)
        _, _, e_2_2 = eval_wt(ts2, b0_2, b1_2)
        _, _, e_2_4 = eval_wt(ts4, b0_2, b1_2)
        _, _, e_4_4 = eval_wt(ts4, b0_4, b1_4)

        dtst = e_2_4 - e_2_2
        dtrn = e_4_4 - e_2_4
        dtot = e_4_4 - e_2_2
        assert abs((dtst + dtrn) - dtot) < 1e-12
        assert abs(dtst - float(dr["delta_test_only_pp"])) < 1e-3
        assert abs(dtrn - float(dr["delta_train_only_pp"])) < 1e-3
        assert abs(dtot - float(dr["delta_total_2to4_pp"])) < 1e-3
        d_tests.append(dtst)
        d_trains.append(dtrn)
        d_tots.append(dtot)
        e_1_4s.append(e_1_4)
        e_2_4s.append(e_2_4)
        e_4_4s.append(e_4_4)

    mean_row = decomp[-1]
    assert abs(sum(d_tests) / 23.0 - float(mean_row["delta_test_only_pp"])) < 1e-3
    assert abs(sum(d_trains) / 23.0 - float(mean_row["delta_train_only_pp"])) < 1e-3
    assert abs(sum(d_tots) / 23.0 - float(mean_row["delta_total_2to4_pp"])) < 1e-3
    assert mean_row["delta_test_only_pp"] == "-2.2155"
    assert mean_row["delta_train_only_pp"] == "-21.5940"
    assert mean_row["delta_total_2to4_pp"] == "-23.8095"

    assert abs(sum(e_1_4s) / 23.0 - float(fixed_sum["fixed_test_ge_4h__fit_lt_1h__main_all"]["mean_error_pp"])) < 1e-3
    assert abs(sum(e_2_4s) / 23.0 - float(fixed_sum["fixed_test_ge_4h__fit_lt_2h__main_all"]["mean_error_pp"])) < 1e-3
    assert abs(sum(e_4_4s) / 23.0 - float(fixed_sum["fixed_test_ge_4h__fit_lt_4h__main_all"]["mean_error_pp"])) < 1e-3

    # Verify MAE distribution count (not all systems exceed MAE!)
    p4 = sum_map["4h_primary__main_all_test"]
    assert int(p4["n_abs_gt_mae"]) == 10 and int(p4["n_abs_gt_10pp"]) == 10
    assert int(p4["n_positive"]) == 15 and int(p4["n_negative"]) == 8 and int(p4["n_tie"]) == 0

    # Verify LO24FO single-family removal findings
    f15_rows = [r for r in lo24 if r["dropped_family"] == "F15"]
    assert len(f15_rows) == 2 and float(f15_rows[0]["mean_error_pp"]) > 1.0
    for r in lo24:
        if r["mode"] != "reference":
            assert int(r["n_negative"]) in (7, 8, 9), "Single 2-4h family drop must preserve mixed directions"


def check_editorial_downgrade_and_hygiene():
    html = (ROOT / "LongHoldout.html").read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>\n<html lang=\"en\">")
    assert "简体中文" in html and "setLang('zh')" in html and "#zh" in html
    assert "hero-finding" in html and "hero-limit" in html
    assert "tab-fixed4" in html and "tab-fixed8" in html and "tab-moving" in html
    assert not re.search(r'<(?:script|img|iframe|link)\b[^>]*(?:src|href)\s*=\s*["\']https?://', html, re.I)
    assert "@import" not in html

    # Check required downgraded framing phrases exist in docs & HTML
    for doc_en in ["design.md", "README.md", "LongHoldout.html"]:
        t_en = (ROOT / doc_en).read_text(encoding="utf-8").lower()
        assert "retrospective holdout study" in t_en, f"Missing 'retrospective holdout study' in {doc_en}"
    for doc_zh in ["README.zh-CN.md", "LongHoldout.html"]:
        t_zh = (ROOT / doc_zh).read_text(encoding="utf-8")
        assert "回顾性留出研究" in t_zh and "4 小时为原方案指定主比较" in t_zh, f"Missing required Chinese framing in {doc_zh}"

    # Banned promotional / unverified / local-path patterns across ALL packaged text deliverables
    # Construct patterns via concatenation so test_longholdout.py itself stays clean too
    banned_regexes = [
        r"预" + r"注册",
        r"pre-?" + r"regist",
        r"前" + r"瞻",
        r"\bprospec" + r"tive\b",
        r"外部" + r"盲测",
        r"external\s+" + r"blind",
        r"首" + r"次",
        r"first-" + r"ever",
        r"/Us" + r"ers/",
        r"/ho" + r"me/",
        r"C:\\\\" + r"Users",
        r"\.gemini-" + r"task",
        r"dispatch/" + r"longholdout",
        r"dispatch/" + r"holdoutrevision",
        r"20261222-",
    ]
    for fname in PACKAGED_TEXT_FILES:
        fpath = ROOT / fname
        assert fpath.is_file(), f"Missing deliverable: {fname}"
        if fname == "test_longholdout.py":
            continue
        content = fpath.read_text(encoding="utf-8")
        for pat in banned_regexes:
            m = re.search(pat, content, re.I)
            assert not m, f"Banned pattern {pat!r} matched {m.group(0)!r} in {fname}!"


def main():
    check_raw_inputs_and_firewall()
    check_numerical_and_decomposition()
    check_editorial_downgrade_and_hygiene()
    print("ALL HOLDOUTREVISION TESTS PASSED (firewall, fixed-test decomposition, editorial downgrade, offline HTML, hygiene).")


if __name__ == "__main__":
    main()
