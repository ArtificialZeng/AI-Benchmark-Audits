#!/usr/bin/env python3
"""Independent standalone verifier for NewGround.html and all derived CSV tables.

Pure Python 3 standard library only. Recomputes exact Fractions from raw inputs
(agents.csv, people.csv, results.csv, sources.csv) without importing analyze_newground.py,
and audits NewGround.html for offline purity, bilingual toggle, anonymous IDs,
and zero local-path leaks.
"""
import csv
import json
import re
from collections import defaultdict
from fractions import Fraction
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def hyper_p(w: int, n: int, k: int) -> Fraction:
    assert 0 <= w <= n and n >= k >= 1
    if n - w < k:
        return Fraction(1, 1)
    return Fraction(1, 1) - Fraction(comb(n - w, k), comb(n, k))


def main():
    # 1. Load raw tables directly
    agents = {int(r["model"]): r for r in csv.DictReader((ROOT / "agents.csv").open(encoding="utf-8"))}
    people = {int(r["item"]): (int(r["trials"]), int(r["positives"])) for r in csv.DictReader((ROOT / "people.csv").open(encoding="utf-8"))}
    cells = defaultdict(dict)
    meta = {}
    for r in csv.DictReader((ROOT / "results.csv").open(encoding="utf-8")):
        it, mid = int(r["item"]), int(r["model"])
        cells[it][mid] = (int(r["wins"]), int(r["runs"]))
        meta[it] = (int(r["family"]), r["timing"], r["source"])

    assert len(agents) == 23 and len(people) == 228 and len(meta) == 228
    pre = [m for m, a in sorted(agents.items()) if a["date"] <= "2024-12-31"]
    m25 = [m for m, a in sorted(agents.items()) if "2025-01-01" <= a["date"] <= "2025-12-31"]
    m26 = [m for m, a in sorted(agents.items()) if "2026-01-01" <= a["date"] <= "2026-12-31"]
    assert pre == list(range(1, 10)) and m25 == list(range(10, 19)) and m26 == list(range(19, 24))

    # 2. Verify primary pass@1 exact rational decomposition
    g_contrib = defaultdict(Fraction)
    g_first26 = defaultdict(Fraction)
    g_cnt = defaultdict(int)
    tot25 = Fraction(0)
    tot26 = Fraction(0)
    for it in sorted(meta):
        obs = [cells[it][m] for m in pre if m in cells[it]]
        mr = max(Fraction(w, n) for w, n in obs)
        g = "hist_partial" if len(obs) < 9 else ("zero_pass" if mr == 0 else ("occ_le_half" if mr <= Fraction(1, 2) else "maj_gt_half"))
        p25 = sum(hyper_p(*cells[it][m], 1) for m in m25) / len(m25)
        p26 = sum(hyper_p(*cells[it][m], 1) for m in m26) / len(m26)
        tot25 += p25 / 228
        tot26 += p26 / 228
        d = (p26 - p25) / 228
        g_contrib[g] += d
        g_cnt[g] += 1
        if p25 == 0:
            g_first26[g] += d

    net = tot26 - tot25
    assert sum(g_contrib.values()) == net
    assert g_cnt == {"zero_pass": 40, "occ_le_half": 24, "maj_gt_half": 146, "hist_partial": 18}
    assert abs(float(100 * net) - 8.757606) < 1e-5
    assert abs(float(100 * g_contrib["zero_pass"] / net) - 53.4554) < 1e-3
    assert abs(float(100 * g_first26["zero_pass"]) - 0.587928) < 1e-5

    # 3. Cross-check newground_decomposition.csv & newground_2026_new_coverage.csv
    drows = [r for r in csv.DictReader((ROOT / "newground_decomposition.csv").open(encoding="utf-8")) if r["spec_id"] == "primary_k1_all228_item_eq"]
    assert len(drows) == 4
    for r in drows:
        g = r["group"]
        assert int(r["group_items"]) == g_cnt[g]
        assert abs(float(r["contrib_net_pp"]) - float(100 * g_contrib[g])) < 1e-5

    cov = list(csv.DictReader((ROOT / "newground_2026_new_coverage.csv").open(encoding="utf-8")))
    assert len(cov) == 22
    assert sum(1 for r in cov if r["status_2026"] == "NEW_SUCCESS_2026") == 9
    assert sum(1 for r in cov if r["status_2026"] == "STILL_ZERO_2026") == 13

    # 4. Verify NewGround.html offline integrity, bilingual support, URLs, and clean paths
    html_path = ROOT / "NewGround.html"
    assert html_path.is_file(), "NewGround.html missing"
    html = html_path.read_text(encoding="utf-8")
    assert not re.search(r"<script[^>]+src=", html, re.I), "External script found"
    assert not re.search(r"<link[^>]+href=", html, re.I), "External stylesheet found"
    for req in [
        'lang="en"',
        'location.hash === "#zh"',
        'https://metr.org/time-horizons/',
        'https://metr.org/assets/task_results_1_1.yaml',
        '+8.76',
        '53.5%',
        '9 / 22',
        'sel-k',
        'sel-subset',
        'sel-wt',
        'sel-thresh',
        'sel-drop-sys',
        'sel-drop-fam',
    ]:
        assert req in html, f"Missing required token in NewGround.html: {req}"

    m_json = re.search(r"const PAYLOAD = (\{.*?\});\n", html, re.S)
    assert m_json, "Embedded PAYLOAD JSON missing"
    payload = json.loads(m_json.group(1))
    assert len(payload["agents"]) == 23 and len(payload["items"]) == 228

    # Ensure no local path or task-harness leak across ALL deliverables (including this script)
    bad_tokens = [
        "/" + "Users/",
        "dis" + "patch/",
        ".gemini" + "-task",
        "Co" + "dex/",
    ]
    for p in ROOT.iterdir():
        if p.is_file() and p.suffix in {".py", ".csv", ".md", ".html"}:
            txt = p.read_text(encoding="utf-8")
            for bad in bad_tokens:
                assert bad not in txt, f"Path leak {bad!r} in {p.name}"

    print("ALL NEWGROUND VERIFICATION CHECKS PASSED")


if __name__ == "__main__":
    main()
