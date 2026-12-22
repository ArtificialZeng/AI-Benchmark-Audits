#!/usr/bin/env python3
"""Exact rational decomposition of AI pass-rate gains (METR Time Horizons 1.1 public counts).

Pure Python 3 standard library only. Reads strictly from the current directory:
  agents.csv, people.csv, results.csv, sources.csv
Preserves anonymous item IDs (1..228) and family IDs (1..79); never reconstructs task prompts.

Methodological design:
1. Pre-2025 historical grouping (9 systems released <= 2024-12-31, models 1..9):
   - Primary 4-group rule (strict_over_half + separate partial history):
       * zero_pass     : observed on all 9 pre-2025 systems and max(wins/runs) == 0 (40 items)
       * occ_le_half   : observed on all 9 pre-2025 systems and 0 < max(wins/runs) <= 1/2 (24 items;
                         splits into 10 strictly < 1/2 and 14 exact == 1/2)
       * maj_gt_half   : observed on all 9 pre-2025 systems and max(wins/runs) > 1/2 (146 items)
       * hist_partial  : missing on >=1 pre-2025 system (18 items; observed on 6..8 systems; 0 items have 0/9)
   - Sensitivity rules also evaluated:
       * weak >= 1/2 threshold (moves the 14 exact-1/2 items into maj_ge_half)
       * pooling the 18 partial-history items by their observed pre-2025 max rate (9 zero, 3 <=1/2, 6 >1/2)
       * biased in-sample 2025 grouping control (demonstrating regression-to-the-mean distortion)
2. Scoring comparison (strictly out-of-sample post-2024 systems):
   - 2025 cohort: 9 systems (models 10..18, 2025-02-24..2025-12-11)
   - 2026 cohort: 5 systems (models 19..23, 2026-02-05..2026-04-07)
   - Equal weight across systems within each cohort; missing records are NEVER treated as failures.
   - Exact without-replacement hypergeometric expectation at attempt budget k in {1, 2, 4}:
       pass@k(w, n) = 1 - comb(n - w, k) / comb(n, k)   (requires runs n >= k).
   - Fixed common panels:
       * k=1 (primary) & k=2: all 14 post-2024 systems x all 228 items (zero missing cells).
       * k=4 Option A (all 14 post-2024 systems): 220 common items where all 14 systems have runs >= 4.
       * k=4 Option B (all 228 items): 11 common systems (6 in 2025 + 5 in 2026) with runs >= 4 on all 228 items.
3. Separate new-coverage metric (NOT mixed with the pre-2025 decomposition):
   - Items with 0 wins across ALL observed systems through 2025-12-31 (models 1..18) vs >=1 win in 2026.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRE_MODELS = list(range(1, 10))
M25_MODELS = list(range(10, 19))
M26_MODELS = list(range(19, 24))


def pass_at_k(w: int, n: int, k: int) -> Fraction:
    if n < k or k < 1 or w < 0 or w > n:
        raise ValueError(f"Invalid pass_at_k({w}, {n}, {k})")
    if n - w < k:
        return Fraction(1, 1)
    return Fraction(1, 1) - Fraction(comb(n - w, k), comb(n, k))


def load_inputs():
    agents = {}
    with (ROOT / "agents.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            mid = int(r["model"])
            agents[mid] = {
                "model": mid,
                "name": r["name"],
                "date": r["date"],
                "key": r["key"],
                "year": int(r["date"][:4]),
            }

    people = {}
    with (ROOT / "people.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            it = int(r["item"])
            people[it] = (int(r["trials"]), int(r["positives"]))

    items_meta = {}
    cells = defaultdict(dict)
    with (ROOT / "results.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            it = int(r["item"])
            mid = int(r["model"])
            meta = {
                "family": int(r["family"]),
                "timing": r["timing"],
                "source": r["source"],
                "minutes": float(r["minutes"]),
            }
            if it in items_meta:
                assert items_meta[it] == meta, f"Inconsistent item metadata for item {it}"
            items_meta[it] = meta
            assert mid not in cells[it], f"Duplicate (item={it}, model={mid})"
            w, n = int(r["wins"]), int(r["runs"])
            assert 0 <= w <= n and n >= 1
            cells[it][mid] = (w, n)

    assert len(agents) == 23
    assert len(items_meta) == 228 and len(people) == 228
    # Confirm complete coverage on 2025 + 2026 models
    for it in items_meta:
        for m in M25_MODELS + M26_MODELS:
            assert m in cells[it], f"Missing post-2024 cell ({it}, {m})"
    return agents, people, items_meta, cells


def classify_item(it, cells, pre_models=PRE_MODELS, strict_half=True, separate_partial=True):
    obs = [cells[it][m] for m in pre_models if m in cells[it]]
    if len(obs) == 0:
        return "hist_missing"
    if separate_partial and len(obs) < len(pre_models):
        return "hist_partial"
    mr = max(Fraction(w, n) for w, n in obs)
    if mr == 0:
        return "zero_pass"
    if strict_half:
        return "occ_le_half" if mr <= Fraction(1, 2) else "maj_gt_half"
    return "occ_lt_half" if mr < Fraction(1, 2) else "maj_ge_half"


def exact_fine_tag(it, cells):
    obs = [cells[it][m] for m in PRE_MODELS if m in cells[it]]
    prefix = "complete9_" if len(obs) == 9 else f"partial{len(obs)}_"
    mr = max(Fraction(w, n) for w, n in obs)
    if mr == 0:
        return prefix + "zero"
    if mr < Fraction(1, 2):
        return prefix + "lt_half"
    if mr == Fraction(1, 2):
        return prefix + "eq_half"
    return prefix + "gt_half"


def run_decomposition(
    spec_id,
    item_ids,
    mod25,
    mod26,
    cells,
    items_meta,
    k=1,
    pre_models=PRE_MODELS,
    strict_half=True,
    separate_partial=True,
    family_equal=False,
    in_sample_2025_groups=False,
):
    if in_sample_2025_groups:
        group_order = ["zero_25", "occ_le_half_25", "maj_gt_half_25"]
    else:
        group_order = [
            "zero_pass",
            "occ_le_half" if strict_half else "occ_lt_half",
            "maj_gt_half" if strict_half else "maj_ge_half",
        ]
        if separate_partial:
            group_order.append("hist_partial")

    N = len(item_ids)
    if not family_equal:
        w_map = {it: Fraction(1, N) for it in item_ids}
        n_fams = len({items_meta[it]["family"] for it in item_ids})
    else:
        fam_buckets = defaultdict(list)
        for it in item_ids:
            fam_buckets[items_meta[it]["family"]].append(it)
        n_fams = len(fam_buckets)
        w_map = {}
        for fam, its in fam_buckets.items():
            for it in its:
                w_map[it] = Fraction(1, n_fams * len(its))

    tot_p25 = Fraction(0)
    tot_p26 = Fraction(0)
    g_data = {
        g: {
            "count": 0,
            "weight_sum": Fraction(0),
            "w_p25": Fraction(0),
            "w_p26": Fraction(0),
            "pos_items": 0,
            "zero_items": 0,
            "neg_items": 0,
            "pos_contrib": Fraction(0),
            "neg_contrib": Fraction(0),
            "first26_items": 0,
            "first26_contrib": Fraction(0),
            "already25_contrib": Fraction(0),
        }
        for g in group_order
    }

    for it in item_ids:
        if in_sample_2025_groups:
            mr25 = max(Fraction(*cells[it][m]) for m in mod25)
            g = "zero_25" if mr25 == 0 else ("occ_le_half_25" if mr25 <= Fraction(1, 2) else "maj_gt_half_25")
        else:
            g = classify_item(it, cells, pre_models=pre_models, strict_half=strict_half, separate_partial=separate_partial)
        p25 = sum(pass_at_k(*cells[it][m], k) for m in mod25) / len(mod25)
        p26 = sum(pass_at_k(*cells[it][m], k) for m in mod26) / len(mod26)
        wi = w_map[it]
        d_w = wi * (p26 - p25)

        tot_p25 += wi * p25
        tot_p26 += wi * p26
        gd = g_data[g]
        gd["count"] += 1
        gd["weight_sum"] += wi
        gd["w_p25"] += wi * p25
        gd["w_p26"] += wi * p26
        if p26 > p25:
            gd["pos_items"] += 1
            gd["pos_contrib"] += d_w
        elif p26 < p25:
            gd["neg_items"] += 1
            gd["neg_contrib"] += d_w
        else:
            gd["zero_items"] += 1

        if p25 == 0:
            if p26 > 0:
                gd["first26_items"] += 1
            gd["first26_contrib"] += d_w
        else:
            gd["already25_contrib"] += d_w

    net = tot_p26 - tot_p25
    # Exact rational identity check: sum of group contributions == net
    assert sum((gd["w_p26"] - gd["w_p25"]) for gd in g_data.values()) == net

    rows = []
    for g in group_order:
        gd = g_data[g]
        wt = gd["weight_sum"]
        c_net = gd["w_p26"] - gd["w_p25"]
        mean25 = (gd["w_p25"] / wt) if wt > 0 else Fraction(0)
        mean26 = (gd["w_p26"] / wt) if wt > 0 else Fraction(0)
        sh_net = (100 * c_net / net) if net != 0 else Fraction(0)
        rows.append({
            "spec_id": spec_id,
            "k_budget": k,
            "weighting": "family_equal" if family_equal else "item_equal",
            "n_total_items": N,
            "n_families": n_fams,
            "n_models_2025": len(mod25),
            "n_models_2026": len(mod26),
            "total_p25_pct": f"{float(100*tot_p25):.6f}",
            "total_p26_pct": f"{float(100*tot_p26):.6f}",
            "total_net_gain_pp": f"{float(100*net):.6f}",
            "group": g,
            "group_items": gd["count"],
            "group_weight_pct": f"{float(100*wt):.6f}",
            "group_mean_2025_pct": f"{float(100*mean25):.6f}",
            "group_mean_2026_pct": f"{float(100*mean26):.6f}",
            "group_mean_delta_pp": f"{float(100*(mean26-mean25)):.6f}",
            "contrib_net_pp": f"{float(100*c_net):.6f}",
            "share_of_total_gain_pct": f"{float(sh_net):.4f}",
            "pos_items": gd["pos_items"],
            "flat_items": gd["zero_items"],
            "neg_items": gd["neg_items"],
            "pos_contrib_pp": f"{float(100*gd['pos_contrib']):.6f}",
            "neg_contrib_pp": f"{float(100*gd['neg_contrib']):.6f}",
            "first_record_in_2026_items": gd["first26_items"],
            "first_record_in_2026_contrib_pp": f"{float(100*gd['first26_contrib']):.6f}",
            "already_active_in_2025_contrib_pp": f"{float(100*gd['already25_contrib']):.6f}",
        })
    return rows, net, g_data


def write_csv(name: str, rows: list[dict]):
    path = ROOT / name
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {name:38s} ({len(rows):4d} rows)")


def main():
    agents, people, items_meta, cells = load_inputs()
    all_items = sorted(items_meta.keys())

    # 1. Per-item full table (228 anonymous items)
    item_rows = []
    for it in all_items:
        meta = items_meta[it]
        h_tr, h_pos = people[it]
        obs_pre = [(m, *cells[it][m]) for m in PRE_MODELS if m in cells[it]]
        pre_max = max(Fraction(w, n) for _, w, n in obs_pre)
        pre_wins = sum(w for _, w, _ in obs_pre)
        pre_runs = sum(n for _, _, n in obs_pre)

        p1_25 = sum(pass_at_k(*cells[it][m], 1) for m in M25_MODELS) / len(M25_MODELS)
        p1_26 = sum(pass_at_k(*cells[it][m], 1) for m in M26_MODELS) / len(M26_MODELS)
        p2_25 = sum(pass_at_k(*cells[it][m], 2) for m in M25_MODELS) / len(M25_MODELS)
        p2_26 = sum(pass_at_k(*cells[it][m], 2) for m in M26_MODELS) / len(M26_MODELS)

        ok_k4_all14 = all(cells[it][m][1] >= 4 for m in M25_MODELS + M26_MODELS)
        if ok_k4_all14:
            p4_25 = sum(pass_at_k(*cells[it][m], 4) for m in M25_MODELS) / len(M25_MODELS)
            p4_26 = sum(pass_at_k(*cells[it][m], 4) for m in M26_MODELS) / len(M26_MODELS)
            p4_25_s = f"{float(100*p4_25):.6f}"
            p4_26_s = f"{float(100*p4_26):.6f}"
            p4_d_s = f"{float(100*(p4_26-p4_25)):.6f}"
        else:
            p4_25_s = p4_26_s = p4_d_s = ""

        w25_tot = sum(cells[it][m][0] for m in M25_MODELS)
        r25_tot = sum(cells[it][m][1] for m in M25_MODELS)
        w26_tot = sum(cells[it][m][0] for m in M26_MODELS)
        r26_tot = sum(cells[it][m][1] for m in M26_MODELS)
        zero_thru_25 = (pre_wins + w25_tot == 0)

        item_rows.append({
            "item": it,
            "family": meta["family"],
            "source": meta["source"],
            "timing": meta["timing"],
            "minutes": f"{meta['minutes']:.3f}",
            "human_trials": h_tr,
            "human_positives": h_pos,
            "human_ever_solved": "YES" if h_pos > 0 else "NO",
            "pre2025_obs_models": len(obs_pre),
            "pre2025_wins": pre_wins,
            "pre2025_runs": pre_runs,
            "pre2025_max_rate": f"{float(pre_max):.6f}",
            "group_primary": classify_item(it, cells, strict_half=True, separate_partial=True),
            "group_ge_half": classify_item(it, cells, strict_half=False, separate_partial=True),
            "group_pooled_partial": classify_item(it, cells, strict_half=True, separate_partial=False),
            "fine_tag": exact_fine_tag(it, cells),
            "wins_2025": w25_tot,
            "runs_2025": r25_tot,
            "wins_2026": w26_tot,
            "runs_2026": r26_tot,
            "p1_2025_pct": f"{float(100*p1_25):.6f}",
            "p1_2026_pct": f"{float(100*p1_26):.6f}",
            "delta_p1_pp": f"{float(100*(p1_26-p1_25)):.6f}",
            "p2_2025_pct": f"{float(100*p2_25):.6f}",
            "p2_2026_pct": f"{float(100*p2_26):.6f}",
            "delta_p2_pp": f"{float(100*(p2_26-p2_25)):.6f}",
            "eligible_k4_all14": "YES" if ok_k4_all14 else "NO",
            "p4_2025_pct": p4_25_s,
            "p4_2026_pct": p4_26_s,
            "delta_p4_pp": p4_d_s,
            "zero_through_2025": "YES" if zero_thru_25 else "NO",
            "new_coverage_in_2026": "YES" if (zero_thru_25 and w26_tot > 0) else "NO",
        })
    write_csv("newground_items.csv", item_rows)

    # 2. Main & stratified decompositions across budgets, thresholds, subsets, and weightings
    decomp_rows = []
    items_k4_all14 = [it for it in all_items if all(cells[it][m][1] >= 4 for m in M25_MODELS + M26_MODELS)]
    m25_k4_all228 = [m for m in M25_MODELS if all(cells[it][m][1] >= 4 for it in all_items)]
    human_solved = [it for it in all_items if people[it][1] > 0]
    human_tested_zero = [it for it in all_items if people[it][0] > 0 and people[it][1] == 0]
    human_untested = [it for it in all_items if people[it][0] == 0]
    timing_base = [it for it in all_items if items_meta[it]["timing"] == "baseline"]
    timing_est = [it for it in all_items if items_meta[it]["timing"] == "estimate"]

    specs = [
        ("primary_k1_all228_item_eq", all_items, M25_MODELS, M26_MODELS, 1, True, True, False, False),
        ("supp_k2_all228_item_eq", all_items, M25_MODELS, M26_MODELS, 2, True, True, False, False),
        ("supp_k4_common220_all14models", items_k4_all14, M25_MODELS, M26_MODELS, 4, True, True, False, False),
        ("supp_k4_all228_common11models", all_items, m25_k4_all228, M26_MODELS, 4, True, True, False, False),
        ("thresh_ge_half_k1_all228", all_items, M25_MODELS, M26_MODELS, 1, False, True, False, False),
        ("partial_pooled_k1_all228", all_items, M25_MODELS, M26_MODELS, 1, True, False, False, False),
        ("family_equal_k1_all228", all_items, M25_MODELS, M26_MODELS, 1, True, True, True, False),
        ("human_solved_165_item_eq_k1", human_solved, M25_MODELS, M26_MODELS, 1, True, True, False, False),
        ("human_solved_165_fam_eq_k1", human_solved, M25_MODELS, M26_MODELS, 1, True, True, True, False),
        ("timing_baseline_162_item_eq_k1", timing_base, M25_MODELS, M26_MODELS, 1, True, True, False, False),
        ("timing_estimate_66_item_eq_k1", timing_est, M25_MODELS, M26_MODELS, 1, True, True, False, False),
        ("human_tested_0pos_23_item_eq_k1", human_tested_zero, M25_MODELS, M26_MODELS, 1, True, True, False, False),
        ("human_untested_40_item_eq_k1", human_untested, M25_MODELS, M26_MODELS, 1, True, True, False, False),
        ("biased_insample_2025_groups_k1", all_items, M25_MODELS, M26_MODELS, 1, True, True, False, True),
    ]
    for sid, its, mod25, mod26, k, sh, sp, feq, ins in specs:
        r_list, _, _ = run_decomposition(
            sid, its, mod25, mod26, cells, items_meta,
            k=k, strict_half=sh, separate_partial=sp, family_equal=feq, in_sample_2025_groups=ins,
        )
        decomp_rows.extend(r_list)
    write_csv("newground_decomposition.csv", decomp_rows)

    # 3. Separate direct statistic: 0 wins through 2025-12-31 (all observed models 1..18) -> 2026 coverage
    cov_rows = []
    for it in all_items:
        obs_18 = [m for m in PRE_MODELS + M25_MODELS if m in cells[it]]
        w_18 = sum(cells[it][m][0] for m in obs_18)
        r_18 = sum(cells[it][m][1] for m in obs_18)
        if w_18 == 0:
            w_26 = sum(cells[it][m][0] for m in M26_MODELS)
            r_26 = sum(cells[it][m][1] for m in M26_MODELS)
            winners_26 = [m for m in M26_MODELS if cells[it][m][0] > 0]
            p1_26 = sum(pass_at_k(*cells[it][m], 1) for m in M26_MODELS) / len(M26_MODELS)
            h_tr, h_pos = people[it]
            meta = items_meta[it]
            cov_rows.append({
                "item": it,
                "family": meta["family"],
                "source": meta["source"],
                "timing": meta["timing"],
                "minutes": f"{meta['minutes']:.3f}",
                "human_trials": h_tr,
                "human_positives": h_pos,
                "obs_models_thru_2025": len(obs_18),
                "runs_thru_2025": r_18,
                "wins_thru_2025": 0,
                "wins_2026": w_26,
                "runs_2026": r_26,
                "n_winning_models_2026": len(winners_26),
                "winning_models_2026": ";".join(f"M{m}:{agents[m]['key']}" for m in winners_26),
                "mean_p1_2026_pct": f"{float(100*p1_26):.6f}",
                "status_2026": "NEW_SUCCESS_2026" if w_26 > 0 else "STILL_ZERO_2026",
            })
    write_csv("newground_2026_new_coverage.csv", cov_rows)

    # 4. Leave-one-system-out (all 23 systems: 9 pre-2025, 9 in 2025, 5 in 2026) & date-cutoff checks
    loso_rows = []
    for m in PRE_MODELS + M25_MODELS + M26_MODELS:
        if m in PRE_MODELS:
            role = "drop_pre2025_classifier"
            pre_s = [x for x in PRE_MODELS if x != m]
            m25_s, m26_s = M25_MODELS, M26_MODELS
        elif m in M25_MODELS:
            role = "drop_2025_scorer"
            pre_s = PRE_MODELS
            m25_s = [x for x in M25_MODELS if x != m]
            m26_s = M26_MODELS
        else:
            role = "drop_2026_scorer"
            pre_s = PRE_MODELS
            m25_s = M25_MODELS
            m26_s = [x for x in M26_MODELS if x != m]
        _, net, gd = run_decomposition(
            f"loso_M{m:02d}", all_items, m25_s, m26_s, cells, items_meta, k=1, pre_models=pre_s
        )
        z_c = gd["zero_pass"]["w_p26"] - gd["zero_pass"]["w_p25"]
        o_c = gd["occ_le_half"]["w_p26"] - gd["occ_le_half"]["w_p25"]
        m_c = gd["maj_gt_half"]["w_p26"] - gd["maj_gt_half"]["w_p25"]
        p_c = gd["hist_partial"]["w_p26"] - gd["hist_partial"]["w_p25"]
        loso_rows.append({
            "dropped_model": m,
            "model_name": agents[m]["name"],
            "release_date": agents[m]["date"],
            "role": role,
            "net_gain_pp": f"{float(100*net):.6f}",
            "zero_pass_items": gd["zero_pass"]["count"],
            "zero_pass_contrib_pp": f"{float(100*z_c):.6f}",
            "zero_pass_share_pct": f"{float(100*z_c/net):.4f}",
            "occ_le_half_items": gd["occ_le_half"]["count"],
            "occ_le_half_contrib_pp": f"{float(100*o_c):.6f}",
            "occ_le_half_share_pct": f"{float(100*o_c/net):.4f}",
            "maj_gt_half_items": gd["maj_gt_half"]["count"],
            "maj_gt_half_share_pct": f"{float(100*m_c/net):.4f}",
            "hist_partial_items": gd["hist_partial"]["count"],
            "hist_partial_share_pct": f"{float(100*p_c/net):.4f}",
        })
    write_csv("newground_loso.csv", loso_rows)

    # 5. Leave-one-family-out (all 79 families)
    lofo_rows = []
    families = sorted({items_meta[it]["family"] for it in all_items})
    for fam in families:
        sub = [it for it in all_items if items_meta[it]["family"] != fam]
        _, net, gd = run_decomposition(f"lofo_F{fam:02d}", sub, M25_MODELS, M26_MODELS, cells, items_meta, k=1)
        z_c = gd["zero_pass"]["w_p26"] - gd["zero_pass"]["w_p25"]
        o_c = gd["occ_le_half"]["w_p26"] - gd["occ_le_half"]["w_p25"]
        m_c = gd["maj_gt_half"]["w_p26"] - gd["maj_gt_half"]["w_p25"]
        p_c = gd["hist_partial"]["w_p26"] - gd["hist_partial"]["w_p25"]
        lofo_rows.append({
            "dropped_family": fam,
            "family_size": len(all_items) - len(sub),
            "remaining_items": len(sub),
            "net_gain_pp": f"{float(100*net):.6f}",
            "zero_pass_share_pct": f"{float(100*z_c/net):.4f}",
            "occ_le_half_share_pct": f"{float(100*o_c/net):.4f}",
            "maj_gt_half_share_pct": f"{float(100*m_c/net):.4f}",
            "hist_partial_share_pct": f"{float(100*p_c/net):.4f}",
        })
    write_csv("newground_lofo.csv", lofo_rows)

    # 6. Date cutoff sensitivity table
    cutoff_specs = [
        ("main_2024_end", "<=2024-12-31 (M1-9)", "2025 (M10-18)", "2026 (M19-23)", list(range(1, 10)), list(range(10, 19)), list(range(19, 24))),
        ("alt_pre_o1_2024_10", "<=2024-10-31 (M1-8)", "2024.12-2025.08 (M9-14)", "2025.11-2026.04 (M15-23)", list(range(1, 9)), list(range(9, 15)), list(range(15, 24))),
        ("alt_mid_2024_06", "<=2024-06-30 (M1-6)", "2024H2-2025H1 (M7-13)", "2025H2-2026 (M14-23)", list(range(1, 7)), list(range(7, 14)), list(range(14, 24))),
        ("alt_mid_2025_05", "<=2025-05-31 (M1-12)", "2025H2 (M13-18)", "2026 (M19-23)", list(range(1, 13)), list(range(13, 19)), list(range(19, 24))),
    ]
    date_rows = []
    for cid, h_lbl, p1_lbl, p2_lbl, hm, p1m, p2m in cutoff_specs:
        common_its = [it for it in all_items if all(m in cells[it] for m in p1m + p2m)]
        _, net, gd = run_decomposition(cid, common_its, p1m, p2m, cells, items_meta, k=1, pre_models=hm)
        z_c = gd["zero_pass"]["w_p26"] - gd["zero_pass"]["w_p25"]
        o_c = gd["occ_le_half"]["w_p26"] - gd["occ_le_half"]["w_p25"]
        m_c = gd["maj_gt_half"]["w_p26"] - gd["maj_gt_half"]["w_p25"]
        p_c = gd["hist_partial"]["w_p26"] - gd["hist_partial"]["w_p25"]
        date_rows.append({
            "cutoff_id": cid,
            "history_cohort": h_lbl,
            "period_1": p1_lbl,
            "period_2": p2_lbl,
            "common_items": len(common_its),
            "net_gain_pp": f"{float(100*net):.6f}",
            "zero_pass_contrib_pp": f"{float(100*z_c):.6f}",
            "zero_pass_share_pct": f"{float(100*z_c/net):.4f}",
            "occ_le_half_contrib_pp": f"{float(100*o_c):.6f}",
            "occ_le_half_share_pct": f"{float(100*o_c/net):.4f}",
            "maj_gt_half_share_pct": f"{float(100*m_c/net):.4f}",
            "hist_partial_share_pct": f"{float(100*p_c/net):.4f}",
        })
    write_csv("newground_date_cutoffs.csv", date_rows)
    print("ANALYSIS COMPLETE")


if __name__ == "__main__":
    main()
