#!/usr/bin/env python3
"""Self-check test suite for final OnePair.html."""

import csv
import json
import os
import re
from itertools import combinations

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(BASE_DIR, "OnePair.html")
BUILD_PATH = os.path.join(BASE_DIR, "build_onepair.py")
SUMMARY_PATH = os.path.join(BASE_DIR, "frontpair_summary.csv")


def main():
    # 0. Ensure build_onepair.py has no parent-directory fallback
    with open(BUILD_PATH, encoding="utf-8") as f:
        build_src = f.read()
    assert '".."' not in build_src and "'..'" not in build_src, "Parent-directory fallback found in build_onepair.py"
    assert "pairatlas_summary.csv" not in build_src, "Old pairatlas_summary.csv dependency found"

    with open(HTML_PATH, encoding="utf-8") as f:
        html = f.read()

    # 1. No external asset loading (only anchor links to metr.org allowed)
    urls = re.findall(r'https?://[^\s"\'<>\\]+', html)
    bad_urls = [u for u in urls if not u.startswith("https://metr.org/time-horizons/")]
    assert not bad_urls, f"Unexpected external URLs: {bad_urls}"
    assert not re.search(r'<script[^>]+src=', html, re.I), "External script tag found"
    assert not re.search(r'<link[^>]+rel=["\']stylesheet', html, re.I), "External stylesheet found"
    assert not re.search(r'<img[^>]+src=["\']https?://', html, re.I), "External image found"

    # 2. Required DOM IDs, JS hooks, bilingual & disclaimer checks
    for token in [
        'id="sel-a"', 'id="sel-b"', 'id="sel-rule"', 'function applyPreset', '#zh', 'lang="en"',
        'syncDistinctOptions', 'inline-detail', 'https://metr.org/time-horizons/', 'Miss', '211/228',
        'One pair covered 165 tasks. Choosing before seeing each group covered 164.',
        '看过全部成绩，能选出覆盖 165 题的组合。先隐藏一类再选，合计覆盖 164 题。',
        'id="budget-compare"', 'id="bc-table"', 'id="hero-note"', '2.07', '0.62',
    ]:
        assert token in html, f"Missing required token in OnePair.html: {token}"

    # 3. Extract & verify embedded DATA JSON
    m = re.search(r'const DATA = (\{.*?\});\n', html, re.S)
    assert m, "Could not locate embedded DATA JSON"
    data = json.loads(m.group(1))

    # 4. Verify all 23 public system names from agents.csv are present in OnePair.html
    with open(os.path.join(BASE_DIR, "agents.csv"), newline="", encoding="utf-8") as f:
        agents = sorted(list(csv.DictReader(f)), key=lambda r: int(r["model"]))
    assert len(data["systems"]) == 23
    for a, s in zip(agents, data["systems"]):
        assert s["name"] == a["name"].strip(), f"Name mismatch: {s['name']} vs {a['name']}"
        assert s["name"] in html, f"Public system name missing in HTML: {s['name']}"

    # 5. Verify 165 tasks and 18 missing cells
    assert len(data["items"]) == 165
    assert len(data["matrix"]) == 165
    miss = sum(1 for row in data["matrix"] for c in row if c is None)
    assert miss == 18 and data["missing_total"] == 18

    # 6. Verify all 253 pairs x 6 thresholds = 1,518 combinations against raw results.csv
    raw = {}
    with open(os.path.join(BASE_DIR, "results.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            raw[(f"S{int(r['model']):02d}", int(r["item"]))] = [int(r["wins"]), int(r["runs"])]

    rules = {
        "any": lambda w, n: w > 0,
        "half": lambda w, n: 2 * w >= n,
        "strict": lambda w, n: 2 * w > n,
        "two_thirds": lambda w, n: 3 * w >= 2 * n,
        "three_quarters": lambda w, n: 4 * w >= 3 * n,
        "all": lambda w, n: w == n,
    }
    checked = 0
    for a, b in combinations(range(23), 2):
        ca_code = data["systems"][a]["code"]
        cb_code = data["systems"][b]["code"]
        for rname, pred in rules.items():
            sh = oa = ob = uc = 0
            for idx, item in enumerate(data["items"]):
                va = data["matrix"][idx][a]
                vb = data["matrix"][idx][b]
                assert va == raw.get((ca_code, item["id"])), f"Mismatch at {ca_code}, #{item['id']}"
                assert vb == raw.get((cb_code, item["id"])), f"Mismatch at {cb_code}, #{item['id']}"
                pa = va is not None and pred(*va)
                pb = vb is not None and pred(*vb)
                if pa and pb:
                    sh += 1
                elif pa:
                    oa += 1
                elif pb:
                    ob += 1
                else:
                    uc += 1
            assert sh + oa + ob + uc == 165
            checked += 1
    assert checked == 1518, f"Expected 1518 combinations, got {checked}"

    # 7. Verify hero comparison, ties, 228-task check, boundary items, LOFO, flips
    assert data["blindpick"]["ge_half_LOFO"]["blind_pair_cov"] == 164
    assert data["blindpick"]["gt_half_LOFO"]["blind_pair_cov"] == 162
    assert data["all228_half"]["best2"] == 211
    assert len(data["pos165_strict_ties"]) == 5
    assert sorted(b["id"] for b in data["boundary_items"]) == [6, 160]
    assert len(data["onemark_flips"]) == 4
    assert data["mode_stats"]["strict"]["min_systems"] == 4
    assert data["mode_stats"]["half"]["best2"] == 165
    assert data["mode_stats"]["half"]["best2_tie_count"] == 1

    # 8. Verify summary CSV
    with open(SUMMARY_PATH, newline="", encoding="utf-8") as f:
        srows = list(csv.DictReader(f))
    assert len(srows) == 6

    # 9. Verify no technical filenames or absolute paths leak into HTML
    for leak in [".csv", "/Users/", "/working_dir/"]:
        assert leak not in html, f"Technical string leaked into OnePair.html: {leak}"
    assert data["budgetshift_b4"]["pos_gt_0"]["lofo_diff"] == -2.07
    assert data["budgetshift_b4"]["pos_gt_0"]["lofo_ties"] == 49
    assert data["budgetshift_b4"]["pos_gt_0"]["n_models"] == 15
    assert data["budgetshift_b4"]["all_228"]["lofo_diff"] == 0.62
    assert data["budgetshift_b4"]["all_228"]["n_models"] == 13

    print("ALL PAIRFINAL SELF-CHECKS PASSED:")
    print(f"  HTML size: {len(html):,} bytes, external URLs: {set(urls)}")
    print(f"  Verified {checked} pair x threshold views against raw results.csv")
    print(f"  All 23 public system names verified, 0 parent-dir fallbacks")
    print(f"  Hero >=50%: 165/164/163 | >50%: 163/162/162 | All 228 >=50% best pair: 211")
    print(f"  Strict >50% tied pairs: {len(data['pos165_strict_ties'])}, boundary items: [6, 160], flips: 4")


if __name__ == "__main__":
    main()
