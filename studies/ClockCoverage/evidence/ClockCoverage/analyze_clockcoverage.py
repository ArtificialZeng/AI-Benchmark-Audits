#!/usr/bin/env python3
"""Full offline investigation of direct observational support around METR 50% time horizons.

Pure Python 3 standard library only. Reads strictly from the current directory:
  agents.csv, people.csv, results.csv, sources.csv
Preserves anonymous item IDs (1..228) and family IDs (1..79); never reconstructs prompts.

Key outputs:
  1. clockcoverage_neighborhood.csv : 23 systems x [p50/2, 2*p50] primary neighborhood
     (plus narrow [2/3, 3/2], wide [1/3, 3], and p80 [p80/2, 2*p80] controls), with all-task,
     measured-baseline, baseline-with-human-pass, family counts, effective weight shares,
     two-sided coverage (<p50/2, [p50/2,p50], (p50,2*p50], >2*p50), and range-exceedance flags.
  2. clockcoverage_slices.csv       : 23 systems x fixed duration slices at 1, 4, 8, 16, 24 hours
     (both disjoint brackets <1h, [1,4)h, [4,8)h, [8,16)h, [16,24)h, >=24h and cumulative >=1h..>=24h),
     reporting pass rates, measured baseline counts, estimate counts, effective families, and explicit NA
     whenever an empirical slice has zero tasks.
  3. clockcoverage_sensitivity.csv  : 23 systems full-sample MLE verification against official agents.csv
     (score, slope, intercept, p50, p80) plus separate sensitivity models (baseline-only 162 tasks with
     recomputed and original weights, human-solved 165 tasks, and leave-one-family-out LOFO min/max).
     Official values are NEVER replaced by sensitivity refits.
  4. clockcoverage_lofo.csv         : 23 systems x 79 families leave-one-family-out sensitivity audit.
  5. clockcoverage_high_end_items.csv : Anonymous item inventory for all 31 tasks >= 8h (480 min),
     distinguishing measured baseline (5), estimate with human trials (10), and estimate with 0 trials (16).
"""
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_data():
    agents = []
    with (ROOT / "agents.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            agents.append({
                "model": int(r["model"]),
                "name": r["name"],
                "date": r["date"],
                "key": r["key"],
                "slope": float(r["slope"]),
                "intercept": float(r["intercept"]),
                "score": float(r["score"]),
                "p50": float(r["p50"]),
                "p80": float(r["p80"]),
                "crosscheck": int(r["crosscheck"]),
                "is_preview": "YES" if "preview" in r["name"].lower() else "NO",
            })
    agents.sort(key=lambda x: x["model"])

    people = {}
    with (ROOT / "people.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            people[int(r["item"])] = (int(r["trials"]), int(r["positives"]))

    by_model = defaultdict(list)
    items_meta = {}
    seen = set()
    with (ROOT / "results.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            mid = int(r["model"])
            it = int(r["item"])
            assert (mid, it) not in seen, f"Duplicate cell ({mid}, {it})"
            seen.add((mid, it))
            w, n = int(r["wins"]), int(r["runs"])
            assert 0 <= w <= n and n >= 1
            tr, pos = people[it]
            rec = {
                "model": mid,
                "item": it,
                "family": int(r["family"]),
                "timing": r["timing"],
                "source": r["source"],
                "minutes": float(r["minutes"]),
                "wins": w,
                "runs": n,
                "rate": w / n,
                "csv_weight": float(r["weight"]),
                "human_trials": tr,
                "human_positives": pos,
            }
            by_model[mid].append(rec)
            if it not in items_meta:
                items_meta[it] = {
                    "item": it,
                    "family": rec["family"],
                    "timing": rec["timing"],
                    "source": rec["source"],
                    "minutes": rec["minutes"],
                    "human_trials": tr,
                    "human_positives": pos,
                }

    assert len(agents) == 23 and len(people) == 228 and len(items_meta) == 228
    return agents, people, by_model, items_meta


def fit_weighted_logistic(rows, orig_fam_cnt=None, use_csv_weight=False):
    """Fit P(pass) = sigmoid(b0 + b1 * log2(minutes)) with damped Newton-Raphson."""
    fam_cnt = orig_fam_cnt if orig_fam_cnt is not None else Counter(r["family"] for r in rows)
    xs = [math.log2(r["minutes"]) for r in rows]
    ys = [r["rate"] for r in rows]
    if use_csv_weight:
        ws = [r["csv_weight"] for r in rows]
    else:
        ws = [1.0 / math.sqrt(fam_cnt[r["family"]]) for r in rows]

    w_sum = sum(ws)
    w_score = sum(w * y for w, y in zip(ws, ys)) / w_sum

    b0, b1 = 2.0, -0.5

    def nll(a0, a1):
        val = 0.0
        for x, y, w in zip(xs, ys, ws):
            z = a0 + a1 * x
            lz = (z + math.log1p(math.exp(-z))) if z > 0 else math.log1p(math.exp(z))
            val += w * (lz - y * z)
        return val

    for _ in range(120):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for x, y, w in zip(xs, ys, ws):
            z = max(-35.0, min(35.0, b0 + b1 * x))
            p = 1.0 / (1.0 + math.exp(-z))
            diff = p - y
            pq = max(1e-12, p * (1.0 - p))
            g0 += w * diff
            g1 += w * diff * x
            h00 += w * pq
            h01 += w * pq * x
            h11 += w * pq * x * x
        det = h00 * h11 - h01 * h01
        if abs(det) < 1e-16:
            break
        db0 = (h11 * g0 - h01 * g1) / det
        db1 = (-h01 * g0 + h00 * g1) / det
        if abs(db0) + abs(db1) < 1e-13:
            break
        cur = nll(b0, b1)
        step = 1.0
        while step > 1e-9 and nll(b0 - step * db0, b1 - step * db1) > cur:
            step *= 0.5
        b0 -= step * db0
        b1 -= step * db1

    p50 = 2.0 ** (-b0 / b1)
    p80 = 2.0 ** ((math.log(4.0) - b0) / b1)
    return {
        "intercept": b0,
        "slope": b1,
        "p50_min": p50,
        "p80_min": p80,
        "weighted_score": w_score,
        "weight_sum": w_sum,
    }


def write_csv(name: str, rows: list[dict]):
    path = ROOT / name
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {name:38s} ({len(rows):4d} rows)")


def main():
    agents, people, by_model, items_meta = load_data()

    # Global duration extrema
    max_all_min = max(v["minutes"] for v in items_meta.values())
    max_base_min = max(v["minutes"] for v in items_meta.values() if v["timing"] == "baseline")
    print(f"MAX DURATION: all={max_all_min:.3f}m ({max_all_min/60:.2f}h) | baseline={max_base_min:.3f}m ({max_base_min/60:.2f}h)")

    # 1. Neighborhood table around official p50 (and controls)
    nb_rows = []
    for a in agents:
        mid = a["model"]
        mrows = by_model[mid]
        fc = Counter(r["family"] for r in mrows)
        for r in mrows:
            r["exact_wt"] = 1.0 / math.sqrt(fc[r["family"]])
        wt_total = sum(r["exact_wt"] for r in mrows)

        p50 = a["p50"]
        p80 = a["p80"]
        lo, hi = 0.5 * p50, 2.0 * p50

        nb_all = [r for r in mrows if lo <= r["minutes"] <= hi]
        nb_base = [r for r in nb_all if r["timing"] == "baseline"]
        nb_base_hpos = [r for r in nb_base if r["human_positives"] > 0]
        nb_est = [r for r in nb_all if r["timing"] == "estimate"]
        nb_est_htrial = [r for r in nb_est if r["human_trials"] > 0]

        # Two-sided coverage relative to p50 and [p50/2, 2*p50]
        below_lo_all = [r for r in mrows if r["minutes"] < lo]
        left_half_all = [r for r in mrows if lo <= r["minutes"] <= p50]
        right_half_all = [r for r in mrows if p50 < r["minutes"] <= hi]
        above_hi_all = [r for r in mrows if r["minutes"] > hi]

        left_half_base = [r for r in left_half_all if r["timing"] == "baseline"]
        right_half_base = [r for r in right_half_all if r["timing"] == "baseline"]
        above_p50_all = [r for r in mrows if r["minutes"] > p50]
        above_p50_base = [r for r in above_p50_all if r["timing"] == "baseline"]
        above_hi_base = [r for r in above_hi_all if r["timing"] == "baseline"]

        wt_nb_all = sum(r["exact_wt"] for r in nb_all)
        wt_nb_base = sum(r["exact_wt"] for r in nb_base)
        kish_nb_all = (wt_nb_all ** 2) / sum(r["exact_wt"] ** 2 for r in nb_all) if nb_all else 0.0

        emp_nb_all = (
            100.0 * sum(r["exact_wt"] * r["rate"] for r in nb_all) / wt_nb_all
            if wt_nb_all > 0 else None
        )
        emp_nb_base = (
            100.0 * sum(r["exact_wt"] * r["rate"] for r in nb_base) / wt_nb_base
            if wt_nb_base > 0 else None
        )

        # Alternative neighborhood widths & p80 neighborhood
        nb_narrow_all = sum(1 for r in mrows if (p50 / 1.5) <= r["minutes"] <= (p50 * 1.5))
        nb_narrow_base = sum(1 for r in mrows if r["timing"] == "baseline" and (p50 / 1.5) <= r["minutes"] <= (p50 * 1.5))
        nb_wide_all = sum(1 for r in mrows if (p50 / 3.0) <= r["minutes"] <= (p50 * 3.0))
        nb_wide_base = sum(1 for r in mrows if r["timing"] == "baseline" and (p50 / 3.0) <= r["minutes"] <= (p50 * 3.0))
        nb_p80_all = sum(1 for r in mrows if (0.5 * p80) <= r["minutes"] <= (2.0 * p80))
        nb_p80_base = sum(1 for r in mrows if r["timing"] == "baseline" and (0.5 * p80) <= r["minutes"] <= (2.0 * p80))

        # Range exceedance flags
        p50_gt_max_all = p50 > max_all_min
        p50_gt_max_base = p50 > max_base_min
        hi2x_gt_max_all = hi > max_all_min
        hi2x_gt_max_base = hi > max_base_min

        nb_rows.append({
            "model": mid,
            "name": a["name"],
            "date": a["date"],
            "is_preview": a["is_preview"],
            "total_items_evaluated": len(mrows),
            "official_p50_min": f"{p50:.3f}",
            "official_p50_hr": f"{p50/60.0:.3f}",
            "official_p80_min": f"{p80:.3f}",
            "band_lo_min": f"{lo:.3f}",
            "band_hi_min": f"{hi:.3f}",
            "nb_all_items": len(nb_all),
            "nb_all_families": len({r["family"] for r in nb_all}),
            "nb_all_weight_sum": f"{wt_nb_all:.4f}",
            "nb_all_weight_share_pct": f"{100.0*wt_nb_all/wt_total:.2f}",
            "nb_all_kish_eff_n": f"{kish_nb_all:.2f}",
            "nb_all_weighted_pass_pct": f"{emp_nb_all:.2f}" if emp_nb_all is not None else "NA",
            "nb_baseline_items": len(nb_base),
            "nb_baseline_human_pos_items": len(nb_base_hpos),
            "nb_baseline_families": len({r["family"] for r in nb_base}),
            "nb_baseline_weight_share_pct": f"{100.0*wt_nb_base/wt_total:.2f}",
            "nb_baseline_weighted_pass_pct": f"{emp_nb_base:.2f}" if emp_nb_base is not None else "NA",
            "nb_estimate_items": len(nb_est),
            "nb_estimate_with_human_trials": len(nb_est_htrial),
            "below_half_p50_all": len(below_lo_all),
            "left_band_all": len(left_half_all),
            "right_band_all": len(right_half_all),
            "above_p50_all": len(above_p50_all),
            "above_2p50_all": len(above_hi_all),
            "left_band_baseline": len(left_half_base),
            "right_band_baseline": len(right_half_base),
            "above_p50_baseline": len(above_p50_base),
            "above_2p50_baseline": len(above_hi_base),
            "p50_exceeds_max_all_30h": "YES" if p50_gt_max_all else "NO",
            "p50_exceeds_max_baseline_18_53h": "YES" if p50_gt_max_base else "NO",
            "band_2p50_exceeds_max_all_30h": "YES" if hi2x_gt_max_all else "NO",
            "band_2p50_exceeds_max_baseline_18_53h": "YES" if hi2x_gt_max_base else "NO",
            "narrow_1_5x_all": nb_narrow_all,
            "narrow_1_5x_baseline": nb_narrow_base,
            "wide_3x_all": nb_wide_all,
            "wide_3x_baseline": nb_wide_base,
            "p80_2x_all": nb_p80_all,
            "p80_2x_baseline": nb_p80_base,
        })
    write_csv("clockcoverage_neighborhood.csv", nb_rows)

    # 2. Fixed duration slices at 1, 4, 8, 16, 24 hours (disjoint brackets + cumulative >= threshold)
    slice_defs = [
        ("bracket_lt_1h", "disjoint", 0.0, 60.0),
        ("bracket_1_to_4h", "disjoint", 60.0, 240.0),
        ("bracket_4_to_8h", "disjoint", 240.0, 480.0),
        ("bracket_8_to_16h", "disjoint", 480.0, 960.0),
        ("bracket_16_to_24h", "disjoint", 960.0, 1440.0),
        ("bracket_ge_24h", "disjoint", 1440.0, 1e9),
        ("cum_ge_1h", "cumulative", 60.0, 1e9),
        ("cum_ge_4h", "cumulative", 240.0, 1e9),
        ("cum_ge_8h", "cumulative", 480.0, 1e9),
        ("cum_ge_16h", "cumulative", 960.0, 1e9),
        ("cum_ge_24h", "cumulative", 1440.0, 1e9),
    ]
    slice_rows = []
    for a in agents:
        mid = a["model"]
        mrows = by_model[mid]
        for sid, stype, lo_m, hi_m in slice_defs:
            sub = [r for r in mrows if lo_m <= r["minutes"] < hi_m]
            sub_b = [r for r in sub if r["timing"] == "baseline"]
            sub_e = [r for r in sub if r["timing"] == "estimate"]

            def slice_stats(arr):
                if not arr:
                    return 0, 0, "0.00", "NA", "NA", "INDETERMINATE_ZERO_ITEMS"
                fams = len({r["family"] for r in arr})
                wsum = sum(r["exact_wt"] for r in arr)
                kish_f = (wsum ** 2) / sum(r["exact_wt"] ** 2 for r in arr)
                unwt_p = 100.0 * sum(r["rate"] for r in arr) / len(arr)
                wt_p = 100.0 * sum(r["exact_wt"] * r["rate"] for r in arr) / wsum
                return len(arr), fams, f"{kish_f:.2f}", f"{wt_p:.2f}", f"{unwt_p:.2f}", "OK"

            n_all, f_all, k_all, wp_all, up_all, st_all = slice_stats(sub)
            n_b, f_b, k_b, wp_b, up_b, st_b = slice_stats(sub_b)
            n_e, f_e, _, wp_e, _, _ = slice_stats(sub_e)

            slice_rows.append({
                "model": mid,
                "name": a["name"],
                "date": a["date"],
                "official_p50_hr": f"{a['p50']/60.0:.3f}",
                "slice_id": sid,
                "slice_type": stype,
                "min_hr": f"{lo_m/60.0:.1f}",
                "max_hr": "inf" if hi_m > 1e8 else f"{hi_m/60.0:.1f}",
                "all_items": n_all,
                "all_families": f_all,
                "all_kish_eff_n": k_all,
                "all_weighted_pass_pct": wp_all,
                "all_unweighted_pass_pct": up_all,
                "all_status": st_all,
                "baseline_items": n_b,
                "baseline_families": f_b,
                "baseline_kish_eff_n": k_b,
                "baseline_weighted_pass_pct": wp_b,
                "baseline_status": st_b,
                "estimate_items": n_e,
                "estimate_families": f_e,
                "estimate_weighted_pass_pct": wp_e,
            })
    write_csv("clockcoverage_slices.csv", slice_rows)

    # 3. Full-sample reconstruction check + Separate baseline-only & LOFO sensitivity models
    sens_rows = []
    lofo_rows = []
    all_families = sorted({v["family"] for v in items_meta.values()})

    for a in agents:
        mid = a["model"]
        mrows = by_model[mid]
        orig_fc = Counter(r["family"] for r in mrows)

        full_exact = fit_weighted_logistic(mrows, orig_fam_cnt=None, use_csv_weight=False)
        full_csvwt = fit_weighted_logistic(mrows, orig_fam_cnt=None, use_csv_weight=True)

        b_rows = [r for r in mrows if r["timing"] == "baseline"]
        base_rewt = fit_weighted_logistic(b_rows, orig_fam_cnt=None, use_csv_weight=False)
        base_origwt = fit_weighted_logistic(b_rows, orig_fam_cnt=orig_fc, use_csv_weight=False)

        h_rows = [r for r in mrows if r["human_positives"] > 0]
        hpos_rewt = fit_weighted_logistic(h_rows, orig_fam_cnt=None, use_csv_weight=False)

        # Leave-one-family-out across all 79 families (on full sample)
        m_fams = sorted({r["family"] for r in mrows})
        lofo_p50s = []
        for fam in all_families:
            if fam not in m_fams:
                continue
            sub = [r for r in mrows if r["family"] != fam]
            fit_f = fit_weighted_logistic(sub)
            lofo_p50s.append((fit_f["p50_min"], fam))
            lofo_rows.append({
                "model": mid,
                "name": a["name"],
                "dropped_family": fam,
                "dropped_items": len(mrows) - len(sub),
                "official_p50_min": f"{a['p50']:.3f}",
                "lofo_p50_min": f"{fit_f['p50_min']:.3f}",
                "lofo_delta_min": f"{fit_f['p50_min'] - a['p50']:+.3f}",
                "lofo_delta_pct": f"{100.0*(fit_f['p50_min'] - a['p50'])/a['p50']:+.2f}",
            })
        lofo_p50s.sort()
        lofo_min_val, lofo_min_fam = lofo_p50s[0]
        lofo_max_val, lofo_max_fam = lofo_p50s[-1]

        sens_rows.append({
            "model": mid,
            "name": a["name"],
            "date": a["date"],
            "is_preview": a["is_preview"],
            "n_full": len(mrows),
            "official_score": f"{a['score']:.6f}",
            "reconstructed_score": f"{full_exact['weighted_score']:.6f}",
            "official_intercept": f"{a['intercept']:.3f}",
            "reconstructed_intercept": f"{full_exact['intercept']:.3f}",
            "official_slope": f"{a['slope']:.3f}",
            "reconstructed_slope": f"{full_exact['slope']:.3f}",
            "official_p50_min": f"{a['p50']:.3f}",
            "reconstructed_p50_min": f"{full_exact['p50_min']:.3f}",
            "reconstructed_csvwt_p50_min": f"{full_csvwt['p50_min']:.3f}",
            "recon_p50_rel_err_pct": f"{100.0*abs(full_exact['p50_min']-a['p50'])/a['p50']:.4f}",
            "n_baseline_only": len(b_rows),
            "sens_baseline_rewt_p50_min": f"{base_rewt['p50_min']:.3f}",
            "sens_baseline_rewt_ratio": f"{base_rewt['p50_min']/a['p50']:.3f}",
            "sens_baseline_rewt_exceeds_max_base": "YES" if base_rewt["p50_min"] > max_base_min else "NO",
            "sens_baseline_origwt_p50_min": f"{base_origwt['p50_min']:.3f}",
            "sens_human_pos_165_p50_min": f"{hpos_rewt['p50_min']:.3f}",
            "lofo_min_p50_min": f"{lofo_min_val:.3f}",
            "lofo_min_dropped_family": lofo_min_fam,
            "lofo_max_p50_min": f"{lofo_max_val:.3f}",
            "lofo_max_dropped_family": lofo_max_fam,
        })

    write_csv("clockcoverage_sensitivity.csv", sens_rows)
    write_csv("clockcoverage_lofo.csv", lofo_rows)

    # 4. High-end items inventory (>= 8 hours = 480 minutes)
    high_items = sorted(
        [v for v in items_meta.values() if v["minutes"] >= 480.0],
        key=lambda x: (-x["minutes"], x["item"]),
    )
    high_rows = []
    for v in high_items:
        it = v["item"]
        if v["timing"] == "baseline":
            cat = "measured_baseline_with_human_pass"
        elif v["human_positives"] > 0:
            cat = "estimate_with_human_pass"
        elif v["human_trials"] > 0:
            cat = "estimate_with_human_trials_0_pass"
        else:
            cat = "estimate_no_human_trials"

        r18 = next(r["rate"] for r in by_model[18] if r["item"] == it)
        r19 = next(r["rate"] for r in by_model[19] if r["item"] == it)
        r21 = next(r["rate"] for r in by_model[21] if r["item"] == it)
        r23 = next(r["rate"] for r in by_model[23] if r["item"] == it)
        high_rows.append({
            "item": it,
            "family": v["family"],
            "source": v["source"],
            "timing": v["timing"],
            "evidence_category": cat,
            "minutes": f"{v['minutes']:.3f}",
            "hours": f"{v['minutes']/60.0:.2f}",
            "human_trials": v["human_trials"],
            "human_positives": v["human_positives"],
            "pass_M18_gpt5_2": f"{100*r18:.1f}",
            "pass_M19_opus4_6": f"{100*r19:.1f}",
            "pass_M21_gemini3_1": f"{100*r21:.1f}",
            "pass_M23_mythos_prev": f"{100*r23:.1f}",
        })
    write_csv("clockcoverage_high_end_items.csv", high_rows)
    print("CLOCKCOVERAGE ANALYSIS COMPLETE")


if __name__ == "__main__":
    main()
