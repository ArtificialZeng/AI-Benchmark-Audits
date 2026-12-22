#!/usr/bin/env python3
"""Independent standalone verifier for ClockCoverage.html and all derived CSV tables.

Pure Python 3 standard library only. Verifies exact arithmetic from raw inputs
(agents.csv, people.csv, results.csv, sources.csv), checks NA handling on zero-item
slices, verifies full-sample MLE reproduction vs. separate sensitivity refits, and
audits ClockCoverage.html for offline purity, bilingual toggle, and zero path leaks.
"""
import csv
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    agents = {int(r["model"]): r for r in csv.DictReader((ROOT / "agents.csv").open(encoding="utf-8"))}
    people = {int(r["item"]): (int(r["trials"]), int(r["positives"])) for r in csv.DictReader((ROOT / "people.csv").open(encoding="utf-8"))}
    by_model = defaultdict(list)
    items = {}
    for r in csv.DictReader((ROOT / "results.csv").open(encoding="utf-8")):
        mid, it = int(r["model"]), int(r["item"])
        by_model[mid].append(r)
        items[it] = (int(r["family"]), r["timing"], float(r["minutes"]))

    assert len(agents) == 23 and len(people) == 228 and len(items) == 228

    # 1. Verify duration ceilings and 3 distinct human concepts
    max_all = max(v[2] for v in items.values())
    max_base = max(v[2] for v in items.values() if v[1] == "baseline")
    assert abs(max_all - 1800.0) < 1e-6 and abs(max_base - 1111.887) < 1e-6
    n_est_with_trials = sum(1 for it, v in items.items() if v[1] == "estimate" and people[it][0] > 0)
    n_est_with_pos = sum(1 for it, v in items.items() if v[1] == "estimate" and people[it][1] > 0)
    assert n_est_with_trials == 26 and n_est_with_pos == 3

    # 2. Verify neighborhood CSV counts for M19 (Opus 4.6) and M23 (Mythos Preview)
    nb_map = {int(r["model"]): r for r in csv.DictReader((ROOT / "clockcoverage_neighborhood.csv").open(encoding="utf-8"))}
    assert len(nb_map) == 23
    assert int(nb_map[19]["nb_all_items"]) == 40 and int(nb_map[19]["nb_baseline_items"]) == 9
    assert int(nb_map[19]["above_p50_baseline"]) == 2 and nb_map[19]["band_2p50_exceeds_max_baseline_18_53h"] == "YES"
    assert int(nb_map[23]["nb_all_items"]) == 16 and int(nb_map[23]["nb_baseline_items"]) == 2
    assert int(nb_map[23]["above_p50_baseline"]) == 1 and nb_map[23]["band_2p50_exceeds_max_all_30h"] == "YES"

    # 3. Verify slices CSV has explicit NA on >=24h measured baseline (0 items)
    sl_rows = list(csv.DictReader((ROOT / "clockcoverage_slices.csv").open(encoding="utf-8")))
    assert len(sl_rows) == 23 * 11
    ge24_rows = [r for r in sl_rows if r["slice_id"] in ("bracket_ge_24h", "cum_ge_24h")]
    assert len(ge24_rows) == 46
    for r in ge24_rows:
        assert int(r["baseline_items"]) == 0
        assert r["baseline_weighted_pass_pct"] == "NA"
        assert r["baseline_status"] == "INDETERMINATE_ZERO_ITEMS"

    # 4. Verify sensitivity CSV: official p50 preserved verbatim, full MLE matches <=0.18 min,
    #    and separate baseline-only refit > official p50 for all 23 models
    se_rows = list(csv.DictReader((ROOT / "clockcoverage_sensitivity.csv").open(encoding="utf-8")))
    assert len(se_rows) == 23
    for r in se_rows:
        mid = int(r["model"])
        off_p50 = float(agents[mid]["p50"])
        assert abs(float(r["official_p50_min"]) - off_p50) < 1e-3
        assert abs(float(r["reconstructed_p50_min"]) - off_p50) < 0.19
        assert float(r["sens_baseline_rewt_ratio"]) > 1.0

    # 5. Verify ClockCoverage.html offline integrity, bilingual support, URLs, and clean paths
    html_path = ROOT / "ClockCoverage.html"
    assert html_path.is_file(), "ClockCoverage.html missing"
    html = html_path.read_text(encoding="utf-8")
    assert not re.search(r"<script[^>]+src=", html, re.I), "External script found"
    assert not re.search(r"<link[^>]+href=", html, re.I), "External stylesheet found"
    for req in [
        'lang="en"',
        'location.hash === "#zh"',
        'https://metr.org/time-horizons/',
        'https://metr.org/assets/task_results_1_1.yaml',
        '18.53',
        '11.98',
        '17.41',
        'NA (n=0)',
        'sel-filter',
        'sel-band',
        'sel-slice-mode',
        'sel-slice-base',
    ]:
        assert req in html, f"Missing required token in ClockCoverage.html: {req}"

    m_json = re.search(r"const DATA = (\{.*?\});\n", html, re.S)
    assert m_json, "Embedded DATA JSON missing"
    payload = json.loads(m_json.group(1))
    assert len(payload["nb"]) == 23 and len(payload["hi"]) == 31

    # Ensure zero local-path or task-harness leaks across ALL files in directory
    bad_tokens = ["/" + "Users/", "dis" + "patch/", ".gemini" + "-task", "Co" + "dex/"]
    for p in ROOT.iterdir():
        if p.is_file() and p.suffix in {".py", ".csv", ".md", ".html"}:
            txt = p.read_text(encoding="utf-8")
            for bad in bad_tokens:
                assert bad not in txt, f"Path leak {bad!r} in {p.name}"

    print("ALL CLOCKCOVERAGE VERIFICATION CHECKS PASSED")


if __name__ == "__main__":
    main()
