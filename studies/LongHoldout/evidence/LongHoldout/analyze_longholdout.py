#!/usr/bin/env python3
"""Retrospective duration holdout study & post-hoc fixed-test decomposition (LongHoldout).

Implements design.md strictly inside the current directory using only Python 3 stdlib:
  - Original primary comparison: <4h (<240m) train -> >=4h (>=240m) test, plus original
    moving-cutoff (1h, 2h, 8h), strict family-disjoint, baseline/estimate, overlap, LOTFO,
    common-210-task scope, and simple training-tail baselines.
  - Post-hoc exploratory addendum (formulated after observing the original 2h->4h flip):
      1. Fixed >=4h test set compared across <1h, <2h, <4h fits (main & strict family-disjoint).
      2. Fixed >=8h control test set compared across <1h, <2h, <4h, <8h fits (main & strict).
      3. Leakage-free sequential 2h->4h decomposition into Delta_test + Delta_train.
      4. Leave-one-2-to-4h-training-family-out (LO24FO) & 2-4h item/octave diagnostics.

Firewall rule: agents.csv is read ONLY for (model, name, date, key). Published full-sample
slope, intercept, score, p50, p80, and crosscheck are NEVER read or used anywhere, and no
training task ever enters holdout scoring.

Error sign convention everywhere (percentage points, pp):
  error_pp = predicted_pct - actual_pct  (>0 positive/over, <0 negative/under, ==0 tie)
"""
import csv
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TIE_TOL = 1e-9

CUTOFFS_MIN = [
    ("4h_primary", 240.0),
    ("1h_moving", 60.0),
    ("2h_moving", 120.0),
    ("8h_moving", 480.0),
]


def load_data():
    agents = []
    allowed_agent_cols = {"model", "name", "date", "key"}
    with (ROOT / "agents.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            safe_r = {k: r[k] for k in allowed_agent_cols}
            name = safe_r["name"]
            agents.append({
                "model": int(safe_r["model"]),
                "name": name,
                "date": safe_r["date"],
                "key": safe_r["key"],
                "is_preview": "YES" if "preview" in name.lower() else "NO",
            })
    agents.sort(key=lambda x: x["model"])

    people = {}
    with (ROOT / "people.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            people[int(r["item"])] = (int(r["trials"]), int(r["positives"]))

    by_model = defaultdict(list)
    all_items = {}
    item_eval_count = defaultdict(int)
    seen = set()
    with (ROOT / "results.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            mid = int(r["model"])
            it = int(r["item"])
            assert (mid, it) not in seen, f"Duplicate ({mid}, {it})"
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
                "log2_min": math.log2(float(r["minutes"])),
                "wins": w,
                "runs": n,
                "actual": w / n,
                "weight": float(r["weight"]),
                "human_trials": tr,
                "human_positives": pos,
            }
            by_model[mid].append(rec)
            item_eval_count[it] += 1
            if it not in all_items:
                all_items[it] = {
                    "item": it,
                    "family": rec["family"],
                    "timing": rec["timing"],
                    "source": rec["source"],
                    "minutes": rec["minutes"],
                    "weight": rec["weight"],
                }

    assert len(agents) == 23 and len(all_items) == 228 and len(people) == 228
    common_items_23 = {it for it, cnt in item_eval_count.items() if cnt == len(agents)}
    return agents, people, by_model, all_items, common_items_23


def sigmoid(z: float) -> float:
    if z >= 35.0:
        return 1.0
    if z <= -35.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def fit_short_logistic(train_rows):
    """Fit P = sigmoid(b0 + b1 * log2(minutes)) on train_rows using official CSV weights."""
    n_tr = len(train_rows)
    n_fam = len({r["family"] for r in train_rows})
    if n_tr < 20 or n_fam < 5:
        return None, None, f"INSUFFICIENT_TRAIN(n={n_tr},fams={n_fam})"
    ys = [r["actual"] for r in train_rows]
    ws = [r["weight"] for r in train_rows]
    if all(y == 0.0 for y in ys) or all(y == 1.0 for y in ys):
        return None, None, "DEGENERATE_ALL_ZERO_OR_ONE"

    eff_wins = sum(w * y for w, y in zip(ws, ys))
    eff_losses = sum(w * (1.0 - y) for w, y in zip(ws, ys))

    xs = [r["log2_min"] for r in train_rows]
    b0, b1 = 1.0, -0.5

    def nll(a0, a1):
        val = 0.0
        for x, y, w in zip(xs, ys, ws):
            z = a0 + a1 * x
            lz = (z + math.log1p(math.exp(-z))) if z > 0 else math.log1p(math.exp(z))
            val += w * (lz - y * z)
        return val

    converged = False
    h00 = h01 = h11 = det = 0.0
    for _ in range(200):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for x, y, w in zip(xs, ys, ws):
            p = sigmoid(b0 + b1 * x)
            diff = p - y
            pq = max(1e-12, p * (1.0 - p))
            g0 += w * diff
            g1 += w * diff * x
            h00 += w * pq
            h01 += w * pq * x
            h11 += w * pq * x * x
        if max(abs(g0), abs(g1)) < 1e-9:
            det = h00 * h11 - h01 * h01
            converged = True
            break
        det = h00 * h11 - h01 * h01
        if abs(det) < 1e-16:
            break
        db0 = (h11 * g0 - h01 * g1) / det
        db1 = (-h01 * g0 + h00 * g1) / det
        if abs(db0) + abs(db1) < 1e-10:
            converged = True
            break
        cur = nll(b0, b1)
        step = 1.0
        while step > 1e-12 and nll(b0 - step * db0, b1 - step * db1) > cur + 1e-13:
            step *= 0.5
        b0 -= step * db0
        b1 -= step * db1

    se_b0 = math.sqrt(h11 / det) if det > 1e-16 else float("inf")
    se_b1 = math.sqrt(h00 / det) if det > 1e-16 else float("inf")

    flags = []
    if not converged:
        flags.append("NON_CONVERGED")
    if b1 >= 0.0:
        flags.append("NON_NEGATIVE_SLOPE")
    if abs(b1) > 5.0 or abs(b0) > 30.0:
        flags.append("EXTREME_COEF")
    if se_b1 >= 0.30:
        flags.append("WARN_HIGH_SLOPE_SE")
    if min(eff_wins, eff_losses) < 5.0:
        flags.append("WARN_SPARSE_TAIL")
    status = "OK" if not flags else ";".join(flags)
    meta = {
        "se_b0": se_b0,
        "se_b1": se_b1,
        "eff_wins": eff_wins,
        "eff_losses": eff_losses,
    }
    return (b0, b1), meta, status


def assert_no_leakage(train_rows, test_rows):
    tr_ids = {r["item"] for r in train_rows}
    ts_ids = {r["item"] for r in test_rows}
    overlap = tr_ids & ts_ids
    assert not overlap, f"Holdout leakage detected on items: {sorted(overlap)}"


def eval_predictions(test_rows, coefs, family_equal=False):
    if not test_rows or coefs is None:
        return None
    b0, b1 = coefs
    if not family_equal:
        w_sum = sum(r["weight"] for r in test_rows)
        pred = 100.0 * sum(r["weight"] * sigmoid(b0 + b1 * r["log2_min"]) for r in test_rows) / w_sum
        act = 100.0 * sum(r["weight"] * r["actual"] for r in test_rows) / w_sum
    else:
        fam_buckets = defaultdict(list)
        for r in test_rows:
            fam_buckets[r["family"]].append(r)
        nf = len(fam_buckets)
        pred = 100.0 * sum(
            sum(sigmoid(b0 + b1 * r["log2_min"]) for r in arr) / len(arr)
            for arr in fam_buckets.values()
        ) / nf
        act = 100.0 * sum(
            sum(r["actual"] for r in arr) / len(arr)
            for arr in fam_buckets.values()
        ) / nf
    err = pred - act
    return {
        "n_items": len(test_rows),
        "n_fams": len({r["family"] for r in test_rows}),
        "pred_pct": pred,
        "act_pct": act,
        "err_pp": err,
        "abs_err_pp": abs(err),
        "dir": "OVER" if err > TIE_TOL else ("UNDER" if err < -TIE_TOL else "TIE"),
    }


def summarize_across_systems(spec_label, per_sys_list, stage="original_plan"):
    valid = [x for x in per_sys_list if x is not None]
    m_cnt = len(valid)
    errs = sorted(x["err_pp"] for x in valid)
    abs_errs = sorted(x["abs_err_pp"] for x in valid)
    mean_pred = sum(x["pred_pct"] for x in valid) / m_cnt
    mean_act = sum(x["act_pct"] for x in valid) / m_cnt
    mean_err = sum(x["err_pp"] for x in valid) / m_cnt
    med_err = errs[m_cnt // 2] if m_cnt % 2 == 1 else 0.5 * (errs[m_cnt // 2 - 1] + errs[m_cnt // 2])
    mae = sum(x["abs_err_pp"] for x in valid) / m_cnt
    med_abs = abs_errs[m_cnt // 2] if m_cnt % 2 == 1 else 0.5 * (abs_errs[m_cnt // 2 - 1] + abs_errs[m_cnt // 2])
    rmse = math.sqrt(sum(x["err_pp"] ** 2 for x in valid) / m_cnt)
    n_pos = sum(1 for x in valid if x["err_pp"] > TIE_TOL)
    n_neg = sum(1 for x in valid if x["err_pp"] < -TIE_TOL)
    n_tie = m_cnt - n_pos - n_neg
    n_gt_mae = sum(1 for x in valid if x["abs_err_pp"] > mae)
    n_gt_10pp = sum(1 for x in valid if x["abs_err_pp"] > 10.0)
    best_cal = min(valid, key=lambda x: x["abs_err_pp"])
    max_over = max(valid, key=lambda x: x["err_pp"])
    max_under = min(valid, key=lambda x: x["err_pp"])
    return {
        "stage": stage,
        "spec": spec_label,
        "n_systems": m_cnt,
        "mean_pred_pct": f"{mean_pred:.4f}",
        "mean_actual_pct": f"{mean_act:.4f}",
        "mean_error_pp": f"{mean_err:+.4f}",
        "median_error_pp": f"{med_err:+.4f}",
        "mae_pp": f"{mae:.4f}",
        "median_abs_error_pp": f"{med_abs:.4f}",
        "rmse_pp": f"{rmse:.4f}",
        "n_positive": n_pos,
        "n_negative": n_neg,
        "n_tie": n_tie,
        "n_abs_gt_mae": n_gt_mae,
        "n_abs_gt_10pp": n_gt_10pp,
        "best_calibrated_system": f"M{best_cal['model']:02d} {best_cal['name']} ({best_cal['err_pp']:+.2f}pp)",
        "most_positive_error": f"M{max_over['model']:02d} {max_over['name']} ({max_over['err_pp']:+.2f}pp)",
        "most_negative_error": f"M{max_under['model']:02d} {max_under['name']} ({max_under['err_pp']:+.2f}pp)",
    }


def write_csv(name: str, rows: list[dict]):
    path = ROOT / name
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {name:42s} ({len(rows):4d} rows)")


def main():
    agents, people, by_model, all_items, common_items_23 = load_data()
    all_item_ids = set(all_items.keys())

    # 1. Missingness & evaluation scope inventory
    missing_scope_rows = []
    for a in agents:
        mid = a["model"]
        eval_ids = {r["item"] for r in by_model[mid]}
        miss_ids = sorted(all_item_ids - eval_ids)
        if not miss_ids:
            missing_scope_rows.append({
                "model": mid,
                "name": a["name"],
                "date": a["date"],
                "evaluated_total": len(eval_ids),
                "missing_total": 0,
                "missing_lt_4h": 0,
                "missing_ge_4h": 0,
                "missing_ge_8h": 0,
                "missing_items_detail": "NONE (full 228-task scope)",
            })
        else:
            miss_lt4 = [i for i in miss_ids if all_items[i]["minutes"] < 240.0]
            miss_ge4 = [i for i in miss_ids if all_items[i]["minutes"] >= 240.0]
            miss_ge8 = [i for i in miss_ids if all_items[i]["minutes"] >= 480.0]
            detail = "; ".join(
                f"item={i}(fam={all_items[i]['family']},{all_items[i]['minutes']:.1f}m,{all_items[i]['timing']},{all_items[i]['source']})"
                for i in miss_ids
            )
            missing_scope_rows.append({
                "model": mid,
                "name": a["name"],
                "date": a["date"],
                "evaluated_total": len(eval_ids),
                "missing_total": len(miss_ids),
                "missing_lt_4h": len(miss_lt4),
                "missing_ge_4h": len(miss_ge4),
                "missing_ge_8h": len(miss_ge8),
                "missing_items_detail": detail,
            })

    # 2. Original Primary (4h) & Moving-Cutoff Splits (1h, 2h, 8h)
    sys_rows = []
    item_pred_rows = []
    summary_rows = []
    lotfo_rows = []
    overlap_rows = []

    for cut_label, t_cut in CUTOFFS_MIN:
        bucket_main_all = []
        bucket_main_noprev = []
        bucket_main_fameq = []
        bucket_main_base = []
        bucket_main_est = []
        bucket_strict_all = []
        bucket_strict_base = []
        bucket_strict_est = []
        bucket_naive_top_oct = []
        bucket_naive_top_2oct = []
        bucket_common_scope = []

        primary_models_cache = []

        for a in agents:
            mid = a["model"]
            mrows = sorted(by_model[mid], key=lambda r: r["item"])
            missing_ids = sorted(all_item_ids - {r["item"] for r in mrows})
            missing_ge_cut = [i for i in missing_ids if all_items[i]["minutes"] >= t_cut]

            train_main = [r for r in mrows if r["minutes"] < t_cut]
            test_all = [r for r in mrows if r["minutes"] >= t_cut]
            assert_no_leakage(train_main, test_all)

            test_fams = {r["family"] for r in test_all}
            train_strict = [r for r in train_main if r["family"] not in test_fams]
            assert_no_leakage(train_strict, test_all)
            shared_short_dropped = len(train_main) - len(train_strict)

            coefs_main, meta_main, st_main = fit_short_logistic(train_main)
            coefs_strict, meta_strict, st_strict = fit_short_logistic(train_strict)

            ev_main = eval_predictions(test_all, coefs_main, family_equal=False)
            ev_fameq = eval_predictions(test_all, coefs_main, family_equal=True)
            ev_strict = eval_predictions(test_all, coefs_strict, family_equal=False)
            ev_strict_fameq = eval_predictions(test_all, coefs_strict, family_equal=True)

            test_base = [r for r in test_all if r["timing"] == "baseline"]
            test_est = [r for r in test_all if r["timing"] == "estimate"]
            ev_m_base = eval_predictions(test_base, coefs_main, family_equal=False)
            ev_m_est = eval_predictions(test_est, coefs_main, family_equal=False)
            ev_s_base = eval_predictions(test_base, coefs_strict, family_equal=False)
            ev_s_est = eval_predictions(test_est, coefs_strict, family_equal=False)

            c_train = [r for r in train_main if r["item"] in common_items_23]
            c_test = [r for r in test_all if r["item"] in common_items_23]
            assert_no_leakage(c_train, c_test)
            coefs_common, _, _ = fit_short_logistic(c_train)
            ev_common = eval_predictions(c_test, coefs_common, family_equal=False)

            top_oct_rows = [r for r in train_main if (0.5 * t_cut) <= r["minutes"] < t_cut]
            naive_pred_pct = (
                100.0 * sum(r["weight"] * r["actual"] for r in top_oct_rows) / sum(r["weight"] for r in top_oct_rows)
                if top_oct_rows else None
            )
            naive_err_pp = (naive_pred_pct - ev_main["act_pct"]) if (naive_pred_pct is not None and ev_main) else None

            top_2oct_rows = [r for r in train_main if (0.25 * t_cut) <= r["minutes"] < t_cut]
            naive2_pred_pct = (
                100.0 * sum(r["weight"] * r["actual"] for r in top_2oct_rows) / sum(r["weight"] for r in top_2oct_rows)
                if top_2oct_rows else None
            )
            naive2_err_pp = (naive2_pred_pct - ev_main["act_pct"]) if (naive2_pred_pct is not None and ev_main) else None

            for b_arr, ev_obj in [
                (bucket_main_all, ev_main),
                (bucket_main_fameq, ev_fameq),
                (bucket_main_base, ev_m_base),
                (bucket_main_est, ev_m_est),
                (bucket_strict_all, ev_strict),
                (bucket_strict_base, ev_s_base),
                (bucket_strict_est, ev_s_est),
                (bucket_common_scope, ev_common),
            ]:
                if ev_obj is not None:
                    b_arr.append({**ev_obj, "model": mid, "name": a["name"]})
            if ev_main is not None and a["is_preview"] == "NO":
                bucket_main_noprev.append({**ev_main, "model": mid, "name": a["name"]})
            if naive_err_pp is not None:
                bucket_naive_top_oct.append({
                    "model": mid,
                    "name": a["name"],
                    "pred_pct": naive_pred_pct,
                    "act_pct": ev_main["act_pct"],
                    "err_pp": naive_err_pp,
                    "abs_err_pp": abs(naive_err_pp),
                })
            if naive2_err_pp is not None:
                bucket_naive_top_2oct.append({
                    "model": mid,
                    "name": a["name"],
                    "pred_pct": naive2_pred_pct,
                    "act_pct": ev_main["act_pct"],
                    "err_pp": naive2_err_pp,
                    "abs_err_pp": abs(naive2_err_pp),
                })

            sys_rows.append({
                "cutoff_id": cut_label,
                "cutoff_min": f"{t_cut:.1f}",
                "model": mid,
                "name": a["name"],
                "date": a["date"],
                "is_preview": a["is_preview"],
                "evaluated_total": len(mrows),
                "missing_total": len(missing_ids),
                "missing_in_test_range": len(missing_ge_cut),
                "train_main_items": len(train_main),
                "train_main_fams": len({r["family"] for r in train_main}),
                "train_strict_items": len(train_strict),
                "train_strict_fams": len({r["family"] for r in train_strict}),
                "shared_short_items_dropped": shared_short_dropped,
                "test_all_items": len(test_all),
                "test_all_fams": len(test_fams),
                "test_baseline_items": len(test_base),
                "test_estimate_items": len(test_est),
                "fit_main_status": st_main,
                "fit_main_b0": f"{coefs_main[0]:.6f}" if coefs_main else "",
                "fit_main_b1": f"{coefs_main[1]:.6f}" if coefs_main else "",
                "fit_main_se_b1": f"{meta_main['se_b1']:.4f}" if meta_main else "",
                "fit_strict_status": st_strict,
                "fit_strict_b0": f"{coefs_strict[0]:.6f}" if coefs_strict else "",
                "fit_strict_b1": f"{coefs_strict[1]:.6f}" if coefs_strict else "",
                "fit_strict_se_b1": f"{meta_strict['se_b1']:.4f}" if meta_strict else "",
                "main_pred_pct": f"{ev_main['pred_pct']:.4f}",
                "main_actual_pct": f"{ev_main['act_pct']:.4f}",
                "main_error_pp": f"{ev_main['err_pp']:+.4f}",
                "main_abs_error_pp": f"{ev_main['abs_err_pp']:.4f}",
                "main_direction": ev_main["dir"],
                "strict_pred_pct": f"{ev_strict['pred_pct']:.4f}",
                "strict_error_pp": f"{ev_strict['err_pp']:+.4f}",
                "strict_abs_error_pp": f"{ev_strict['abs_err_pp']:.4f}",
                "strict_direction": ev_strict["dir"],
                "fameq_pred_pct": f"{ev_fameq['pred_pct']:.4f}",
                "fameq_actual_pct": f"{ev_fameq['act_pct']:.4f}",
                "fameq_error_pp": f"{ev_fameq['err_pp']:+.4f}",
                "strict_fameq_pred_pct": f"{ev_strict_fameq['pred_pct']:.4f}",
                "strict_fameq_error_pp": f"{ev_strict_fameq['err_pp']:+.4f}",
                "baseline_pred_pct": f"{ev_m_base['pred_pct']:.4f}",
                "baseline_actual_pct": f"{ev_m_base['act_pct']:.4f}",
                "baseline_error_pp": f"{ev_m_base['err_pp']:+.4f}",
                "estimate_pred_pct": f"{ev_m_est['pred_pct']:.4f}",
                "estimate_actual_pct": f"{ev_m_est['act_pct']:.4f}",
                "estimate_error_pp": f"{ev_m_est['err_pp']:+.4f}",
                "strict_baseline_pred_pct": f"{ev_s_base['pred_pct']:.4f}",
                "strict_baseline_error_pp": f"{ev_s_base['err_pp']:+.4f}",
                "strict_estimate_pred_pct": f"{ev_s_est['pred_pct']:.4f}",
                "strict_estimate_error_pp": f"{ev_s_est['err_pp']:+.4f}",
                "naive_top_octave_items": len(top_oct_rows),
                "naive_top_octave_pred_pct": f"{naive_pred_pct:.4f}" if naive_pred_pct is not None else "",
                "naive_top_octave_error_pp": f"{naive_err_pp:+.4f}" if naive_err_pp is not None else "",
                "naive_top_2oct_items": len(top_2oct_rows),
                "naive_top_2oct_pred_pct": f"{naive2_pred_pct:.4f}" if naive2_pred_pct is not None else "",
                "naive_top_2oct_error_pp": f"{naive2_err_pp:+.4f}" if naive2_err_pp is not None else "",
            })

            if cut_label == "4h_primary":
                primary_models_cache.append((a, test_all, coefs_main, coefs_strict))
                shared_set = test_fams
                # Also fit <1h and <2h curves for per-item fixed-4h inspection
                tr1 = [r for r in mrows if r["minutes"] < 60.0]
                tr2 = [r for r in mrows if r["minutes"] < 120.0]
                c1, _, _ = fit_short_logistic(tr1)
                c2, _, _ = fit_short_logistic(tr2)
                for r in mrows:
                    is_test = r["minutes"] >= t_cut
                    role = (
                        "TEST_GE_4H"
                        if is_test
                        else ("TRAIN_DROPPED_SHARED_FAM" if r["family"] in shared_set else "TRAIN_STRICT_KEPT")
                    )
                    p_main = 100.0 * sigmoid(coefs_main[0] + coefs_main[1] * r["log2_min"])
                    p_strict = 100.0 * sigmoid(coefs_strict[0] + coefs_strict[1] * r["log2_min"])
                    p_fit1h = 100.0 * sigmoid(c1[0] + c1[1] * r["log2_min"])
                    p_fit2h = 100.0 * sigmoid(c2[0] + c2[1] * r["log2_min"])
                    act_p = 100.0 * r["actual"]
                    item_pred_rows.append({
                        "model": mid,
                        "system_name": a["name"],
                        "date": a["date"],
                        "item": r["item"],
                        "family": r["family"],
                        "source": r["source"],
                        "timing": r["timing"],
                        "minutes": f"{r['minutes']:.3f}",
                        "weight": f"{r['weight']:.3f}",
                        "wins": r["wins"],
                        "runs": r["runs"],
                        "role_4h": role,
                        "actual_pct": f"{act_p:.4f}",
                        "pred_fit4h_main_pct": f"{p_main:.4f}",
                        "err_fit4h_main_pp": f"{p_main - act_p:+.4f}",
                        "pred_fit4h_strict_pct": f"{p_strict:.4f}",
                        "err_fit4h_strict_pp": f"{p_strict - act_p:+.4f}",
                        "pred_fit2h_pct": f"{p_fit2h:.4f}",
                        "err_fit2h_pp": f"{p_fit2h - act_p:+.4f}" if r["minutes"] >= 120.0 else "IN_TRAIN_LT_2H",
                        "pred_fit1h_pct": f"{p_fit1h:.4f}",
                        "err_fit1h_pp": f"{p_fit1h - act_p:+.4f}" if r["minutes"] >= 60.0 else "IN_TRAIN_LT_1H",
                    })

        summary_rows.append(summarize_across_systems(f"{cut_label}__main_all_test", bucket_main_all))
        summary_rows.append(summarize_across_systems(f"{cut_label}__strict_family_holdout_all_test", bucket_strict_all))
        summary_rows.append(summarize_across_systems(f"{cut_label}__main_no_preview_21sys", bucket_main_noprev))
        summary_rows.append(summarize_across_systems(f"{cut_label}__main_family_equal_wt", bucket_main_fameq))
        summary_rows.append(summarize_across_systems(f"{cut_label}__main_common_210_scope", bucket_common_scope))
        summary_rows.append(summarize_across_systems(f"{cut_label}__main_test_baseline_only", bucket_main_base))
        summary_rows.append(summarize_across_systems(f"{cut_label}__main_test_estimate_only", bucket_main_est))
        summary_rows.append(summarize_across_systems(f"{cut_label}__strict_test_baseline_only", bucket_strict_base))
        summary_rows.append(summarize_across_systems(f"{cut_label}__strict_test_estimate_only", bucket_strict_est))
        summary_rows.append(summarize_across_systems(f"{cut_label}__naive_train_top_octave", bucket_naive_top_oct))
        summary_rows.append(summarize_across_systems(f"{cut_label}__naive_train_top_2oct", bucket_naive_top_2oct))

        if cut_label == "4h_primary":
            all_test_fams = sorted({r["family"] for _, t_arr, _, _ in primary_models_cache for r in t_arr})
            for dfam in all_test_fams:
                per_m = []
                per_s = []
                dropped_n = 0
                for a, t_arr, cm, cs in primary_models_cache:
                    sub = [r for r in t_arr if r["family"] != dfam]
                    dropped_n = max(dropped_n, len(t_arr) - len(sub))
                    per_m.append({**eval_predictions(sub, cm), "model": a["model"], "name": a["name"]})
                    per_s.append({**eval_predictions(sub, cs), "model": a["model"], "name": a["name"]})
                mean_m = sum(x["err_pp"] for x in per_m) / len(per_m)
                mae_m = sum(x["abs_err_pp"] for x in per_m) / len(per_m)
                pos_m = sum(1 for x in per_m if x["err_pp"] > TIE_TOL)
                neg_m = sum(1 for x in per_m if x["err_pp"] < -TIE_TOL)
                tie_m = len(per_m) - pos_m - neg_m
                mean_s = sum(x["err_pp"] for x in per_s) / len(per_s)
                lotfo_rows.append({
                    "dropped_test_family": dfam,
                    "max_test_items_in_family": dropped_n,
                    "mean_main_error_pp": f"{mean_m:+.4f}",
                    "main_mae_pp": f"{mae_m:.4f}",
                    "main_n_positive": pos_m,
                    "main_n_negative": neg_m,
                    "main_n_tie": tie_m,
                    "mean_strict_error_pp": f"{mean_s:+.4f}",
                })

            base_mins = [v["minutes"] for v in all_items.values() if v["timing"] == "baseline"]
            est_mins = [v["minutes"] for v in all_items.values() if v["timing"] == "estimate"]
            ov_lo = max(min(base_mins), min(est_mins))
            ov_hi = min(max(base_mins), max(est_mins))

            overlap_brackets = [
                ("exact_full_overlap_all", ov_lo, ov_hi + 1e-6),
                ("train_overlap_1_to_4h", 60.0, 240.0),
                ("test_exact_overlap_4h_to_maxbase", 240.0, max(base_mins) + 1e-6),
                ("test_overlap_4_to_8h", 240.0, 480.0),
                ("test_overlap_8h_to_maxbase", 480.0, max(base_mins) + 1e-6),
                ("test_nonoverlap_gt_maxbase", max(base_mins) + 1e-6, 2000.0),
            ]
            for b_id, lo_m, hi_m in overlap_brackets:
                for timing_tag in ["baseline", "estimate"]:
                    errs_m, errs_s, acts, preds, mean_mins = [], [], [], [], []
                    n_it_max = 0
                    for a in agents:
                        mid = a["model"]
                        mrows = by_model[mid]
                        t_m = [r for r in mrows if r["minutes"] < 240.0]
                        test_f = {r["family"] for r in mrows if r["minutes"] >= 240.0}
                        t_s = [r for r in t_m if r["family"] not in test_f]
                        cm, _, _ = fit_short_logistic(t_m)
                        cs, _, _ = fit_short_logistic(t_s)
                        sub = [r for r in mrows if lo_m <= r["minutes"] < hi_m and r["timing"] == timing_tag]
                        if not sub:
                            continue
                        n_it_max = max(n_it_max, len(sub))
                        w_sub = sum(r["weight"] for r in sub)
                        mean_mins.append(sum(r["weight"] * r["minutes"] for r in sub) / w_sub)
                        evm = eval_predictions(sub, cm)
                        evs = eval_predictions(sub, cs)
                        acts.append(evm["act_pct"])
                        preds.append(evm["pred_pct"])
                        errs_m.append(evm["err_pp"])
                        errs_s.append(evs["err_pp"])
                    if not acts:
                        overlap_rows.append({
                            "bracket": b_id,
                            "min_minutes": f"{lo_m:.2f}",
                            "max_minutes": f"{hi_m:.2f}",
                            "timing": timing_tag,
                            "max_items_per_system": 0,
                            "weighted_mean_minutes": "NA",
                            "mean_pred_main_pct": "NA",
                            "mean_actual_pct": "NA",
                            "mean_err_main_pp": "NA",
                            "mean_err_strict_pp": "NA",
                            "n_systems_positive_main": "NA",
                        })
                    else:
                        overlap_rows.append({
                            "bracket": b_id,
                            "min_minutes": f"{lo_m:.2f}",
                            "max_minutes": f"{hi_m:.2f}",
                            "timing": timing_tag,
                            "max_items_per_system": n_it_max,
                            "weighted_mean_minutes": f"{sum(mean_mins)/len(mean_mins):.1f}",
                            "mean_pred_main_pct": f"{sum(preds)/len(preds):.4f}",
                            "mean_actual_pct": f"{sum(acts)/len(acts):.4f}",
                            "mean_err_main_pp": f"{sum(errs_m)/len(errs_m):+.4f}",
                            "mean_err_strict_pp": f"{sum(errs_s)/len(errs_s):+.4f}",
                            "n_systems_positive_main": f"{sum(1 for e in errs_m if e > TIE_TOL)}/{len(errs_m)}",
                        })

    # =========================================================================
    # 3. POST-HOC EXPLORATORY ADDENDUM:
    #    A. Fixed >=4h test set across <1h, <2h, <4h fits (and Fixed >=8h across <1h, <2h, <4h, <8h)
    # =========================================================================
    fixed_sys_rows = []
    fixed_sum_rows = []

    fixed_configs = [
        ("fixed_test_ge_4h", 240.0, [("fit_lt_1h", 60.0), ("fit_lt_2h", 120.0), ("fit_lt_4h", 240.0)]),
        ("fixed_test_ge_8h", 480.0, [("fit_lt_1h", 60.0), ("fit_lt_2h", 120.0), ("fit_lt_4h", 240.0), ("fit_lt_8h", 480.0)]),
    ]
    for fixed_id, test_min, train_specs in fixed_configs:
        for fit_id, train_max in train_specs:
            assert train_max <= test_min, "Training cutoff cannot exceed fixed test cutoff (leakage guard)"
            b_main, b_strict, b_noprev, b_fameq = [], [], [], []
            b_base_m, b_est_m, b_base_s, b_est_s, b_common = [], [], [], [], []

            for a in agents:
                mid = a["model"]
                mrows = sorted(by_model[mid], key=lambda r: r["item"])
                missing_ids = sorted(all_item_ids - {r["item"] for r in mrows})
                missing_in_fixed_test = [i for i in missing_ids if all_items[i]["minutes"] >= test_min]

                test_fixed = [r for r in mrows if r["minutes"] >= test_min]
                fixed_test_fams = {r["family"] for r in test_fixed}

                train_m = [r for r in mrows if r["minutes"] < train_max]
                train_s = [r for r in train_m if r["family"] not in fixed_test_fams]
                assert_no_leakage(train_m, test_fixed)
                assert_no_leakage(train_s, test_fixed)

                cm, metam, stm = fit_short_logistic(train_m)
                cs, metas, sts = fit_short_logistic(train_s)

                ev_m = eval_predictions(test_fixed, cm, family_equal=False)
                ev_s = eval_predictions(test_fixed, cs, family_equal=False)
                ev_feq = eval_predictions(test_fixed, cm, family_equal=True)
                ev_s_feq = eval_predictions(test_fixed, cs, family_equal=True)

                t_base = [r for r in test_fixed if r["timing"] == "baseline"]
                t_est = [r for r in test_fixed if r["timing"] == "estimate"]
                ev_mb = eval_predictions(t_base, cm)
                ev_me = eval_predictions(t_est, cm)
                ev_sb = eval_predictions(t_base, cs)
                ev_se = eval_predictions(t_est, cs)

                # Common 210-task intersection scope
                c_tr = [r for r in train_m if r["item"] in common_items_23]
                c_ts = [r for r in test_fixed if r["item"] in common_items_23]
                assert_no_leakage(c_tr, c_ts)
                cc, _, _ = fit_short_logistic(c_tr)
                ev_c = eval_predictions(c_ts, cc)

                for arr, obj in [
                    (b_main, ev_m),
                    (b_strict, ev_s),
                    (b_fameq, ev_feq),
                    (b_base_m, ev_mb),
                    (b_est_m, ev_me),
                    (b_base_s, ev_sb),
                    (b_est_s, ev_se),
                    (b_common, ev_c),
                ]:
                    arr.append({**obj, "model": mid, "name": a["name"]})
                if a["is_preview"] == "NO":
                    b_noprev.append({**ev_m, "model": mid, "name": a["name"]})

                fixed_sys_rows.append({
                    "fixed_test_id": fixed_id,
                    "fixed_test_min": f"{test_min:.1f}",
                    "fit_id": fit_id,
                    "train_max_min": f"{train_max:.1f}",
                    "model": mid,
                    "name": a["name"],
                    "date": a["date"],
                    "is_preview": a["is_preview"],
                    "evaluated_total": len(mrows),
                    "missing_in_fixed_test": len(missing_in_fixed_test),
                    "train_main_items": len(train_m),
                    "train_main_fams": len({r["family"] for r in train_m}),
                    "train_strict_items": len(train_s),
                    "train_strict_fams": len({r["family"] for r in train_s}),
                    "shared_short_dropped": len(train_m) - len(train_s),
                    "fixed_test_items": len(test_fixed),
                    "fixed_test_fams": len(fixed_test_fams),
                    "fixed_test_baseline_items": len(t_base),
                    "fixed_test_estimate_items": len(t_est),
                    "fit_main_status": stm,
                    "fit_main_b0": f"{cm[0]:.6f}",
                    "fit_main_b1": f"{cm[1]:.6f}",
                    "fit_main_se_b1": f"{metam['se_b1']:.4f}",
                    "fit_strict_status": sts,
                    "fit_strict_b0": f"{cs[0]:.6f}",
                    "fit_strict_b1": f"{cs[1]:.6f}",
                    "fit_strict_se_b1": f"{metas['se_b1']:.4f}",
                    "main_pred_pct": f"{ev_m['pred_pct']:.4f}",
                    "main_actual_pct": f"{ev_m['act_pct']:.4f}",
                    "main_error_pp": f"{ev_m['err_pp']:+.4f}",
                    "main_abs_error_pp": f"{ev_m['abs_err_pp']:.4f}",
                    "main_direction": ev_m["dir"],
                    "strict_pred_pct": f"{ev_s['pred_pct']:.4f}",
                    "strict_error_pp": f"{ev_s['err_pp']:+.4f}",
                    "strict_abs_error_pp": f"{ev_s['abs_err_pp']:.4f}",
                    "strict_direction": ev_s["dir"],
                    "fameq_pred_pct": f"{ev_feq['pred_pct']:.4f}",
                    "fameq_actual_pct": f"{ev_feq['act_pct']:.4f}",
                    "fameq_error_pp": f"{ev_feq['err_pp']:+.4f}",
                    "strict_fameq_pred_pct": f"{ev_s_feq['pred_pct']:.4f}",
                    "strict_fameq_error_pp": f"{ev_s_feq['err_pp']:+.4f}",
                    "baseline_pred_pct": f"{ev_mb['pred_pct']:.4f}",
                    "baseline_actual_pct": f"{ev_mb['act_pct']:.4f}",
                    "baseline_error_pp": f"{ev_mb['err_pp']:+.4f}",
                    "estimate_pred_pct": f"{ev_me['pred_pct']:.4f}",
                    "estimate_actual_pct": f"{ev_me['act_pct']:.4f}",
                    "estimate_error_pp": f"{ev_me['err_pp']:+.4f}",
                    "strict_baseline_pred_pct": f"{ev_sb['pred_pct']:.4f}",
                    "strict_baseline_error_pp": f"{ev_sb['err_pp']:+.4f}",
                    "strict_estimate_pred_pct": f"{ev_se['pred_pct']:.4f}",
                    "strict_estimate_error_pp": f"{ev_se['err_pp']:+.4f}",
                })

            tag = f"{fixed_id}__{fit_id}"
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__main_all", b_main, "posthoc_exploratory"))
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__strict_family_disjoint", b_strict, "posthoc_exploratory"))
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__main_no_preview_21sys", b_noprev, "posthoc_exploratory"))
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__main_family_equal_wt", b_fameq, "posthoc_exploratory"))
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__main_common_210_scope", b_common, "posthoc_exploratory"))
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__main_baseline_only", b_base_m, "posthoc_exploratory"))
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__main_estimate_only", b_est_m, "posthoc_exploratory"))
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__strict_baseline_only", b_base_s, "posthoc_exploratory"))
            fixed_sum_rows.append(summarize_across_systems(f"{tag}__strict_estimate_only", b_est_s, "posthoc_exploratory"))

    # =========================================================================
    #    B. Exact Leakage-Free Two-Term Decomposition of Original 2h -> 4h Shift
    #       Path: (fit <2h, test >=2h) -> (fit <2h, test >=4h) -> (fit <4h, test >=4h)
    # =========================================================================
    decomp_rows = []
    exact_decomp = []
    for a in agents:
        mid = a["model"]
        mrows = sorted(by_model[mid], key=lambda r: r["item"])
        tr2 = [r for r in mrows if r["minutes"] < 120.0]
        tr4 = [r for r in mrows if r["minutes"] < 240.0]
        ts2 = [r for r in mrows if r["minutes"] >= 120.0]
        ts4 = [r for r in mrows if r["minutes"] >= 240.0]
        assert_no_leakage(tr2, ts2)
        assert_no_leakage(tr2, ts4)
        assert_no_leakage(tr4, ts4)

        c2, _, _ = fit_short_logistic(tr2)
        c4, _, _ = fit_short_logistic(tr4)
        ev_2_2 = eval_predictions(ts2, c2)
        ev_2_4 = eval_predictions(ts4, c2)
        ev_4_4 = eval_predictions(ts4, c4)

        d_test = ev_2_4["err_pp"] - ev_2_2["err_pp"]
        d_train = ev_4_4["err_pp"] - ev_2_4["err_pp"]
        d_total = ev_4_4["err_pp"] - ev_2_2["err_pp"]
        assert abs((d_test + d_train) - d_total) < 1e-12
        exact_decomp.append((ev_2_2["pred_pct"], ev_2_2["act_pct"], ev_2_2["err_pp"], ev_2_4["pred_pct"], ev_2_4["act_pct"], ev_2_4["err_pp"], ev_4_4["pred_pct"], ev_4_4["err_pp"], d_test, d_train, d_total))

        decomp_rows.append({
            "model": mid,
            "name": a["name"],
            "date": a["date"],
            "is_preview": a["is_preview"],
            "items_2_to_4h_shifted": len(ts2) - len(ts4),
            "test_ge_2h_items": len(ts2),
            "test_ge_4h_items": len(ts4),
            "pred_lt2_ge2_pct": f"{ev_2_2['pred_pct']:.4f}",
            "act_ge2_pct": f"{ev_2_2['act_pct']:.4f}",
            "err_lt2_ge2_pp": f"{ev_2_2['err_pp']:+.4f}",
            "pred_lt2_ge4_pct": f"{ev_2_4['pred_pct']:.4f}",
            "act_ge4_pct": f"{ev_2_4['act_pct']:.4f}",
            "err_lt2_ge4_pp": f"{ev_2_4['err_pp']:+.4f}",
            "pred_lt4_ge4_pct": f"{ev_4_4['pred_pct']:.4f}",
            "err_lt4_ge4_pp": f"{ev_4_4['err_pp']:+.4f}",
            "delta_test_only_pp": f"{d_test:+.4f}",
            "delta_train_only_pp": f"{d_train:+.4f}",
            "delta_total_2to4_pp": f"{d_total:+.4f}",
        })

    # Append 23-system equal-weight mean row to decomp_rows
    n_m = len(exact_decomp)
    mean_d_test = sum(x[8] for x in exact_decomp) / n_m
    mean_d_train = sum(x[9] for x in exact_decomp) / n_m
    mean_d_tot = sum(x[10] for x in exact_decomp) / n_m
    assert abs((mean_d_test + mean_d_train) - mean_d_tot) < 1e-12
    decomp_rows.append({
        "model": 0,
        "name": "MEAN_ALL_23_SYSTEMS",
        "date": "ALL",
        "is_preview": "ALL",
        "items_2_to_4h_shifted": 7,
        "test_ge_2h_items": round(sum(int(r["test_ge_2h_items"]) for r in decomp_rows) / n_m, 2),
        "test_ge_4h_items": round(sum(int(r["test_ge_4h_items"]) for r in decomp_rows) / n_m, 2),
        "pred_lt2_ge2_pct": f"{sum(x[0] for x in exact_decomp)/n_m:.4f}",
        "act_ge2_pct": f"{sum(x[1] for x in exact_decomp)/n_m:.4f}",
        "err_lt2_ge2_pp": f"{sum(x[2] for x in exact_decomp)/n_m:+.4f}",
        "pred_lt2_ge4_pct": f"{sum(x[3] for x in exact_decomp)/n_m:.4f}",
        "act_ge4_pct": f"{sum(x[4] for x in exact_decomp)/n_m:.4f}",
        "err_lt2_ge4_pp": f"{sum(x[5] for x in exact_decomp)/n_m:+.4f}",
        "pred_lt4_ge4_pct": f"{sum(x[6] for x in exact_decomp)/n_m:.4f}",
        "err_lt4_ge4_pp": f"{sum(x[7] for x in exact_decomp)/n_m:+.4f}",
        "delta_test_only_pp": f"{mean_d_test:+.4f}",
        "delta_train_only_pp": f"{mean_d_train:+.4f}",
        "delta_total_2to4_pp": f"{mean_d_tot:+.4f}",
    })

    # =========================================================================
    #    C. Leave-One-2-to-4h-Training-Family-Out (LO24FO) & 2-4h Pocket Diagnostics
    # =========================================================================
    items_2_4 = sorted([v for v in all_items.values() if 120.0 <= v["minutes"] < 240.0], key=lambda x: x["item"])
    fams_2_4 = sorted({v["family"] for v in items_2_4})
    lo24fo_rows = []

    # Baseline references: full <4h fit and full <2h fit (which drops ALL 6 families' 2-4h items)
    for ref_label, drop_fn, desc in [
        ("REF_FULL_LT_4H", lambda r: False, "Full <4h training set (all 7 items in 2-4h kept)"),
        ("REF_DROP_ALL_2TO4H_EQ_LT_2H", lambda r: 120.0 <= r["minutes"] < 240.0, "Drop all 7 items in 2-4h (identical to <2h training)"),
    ]:
        evs = []
        for a in agents:
            mrows = by_model[a["model"]]
            ts4 = [r for r in mrows if r["minutes"] >= 240.0]
            tr = [r for r in mrows if r["minutes"] < 240.0 and not drop_fn(r)]
            assert_no_leakage(tr, ts4)
            c, _, _ = fit_short_logistic(tr)
            evs.append({**eval_predictions(ts4, c), "model": a["model"], "name": a["name"]})
        s = summarize_across_systems(ref_label, evs, "posthoc_exploratory")
        lo24fo_rows.append({
            "mode": "reference",
            "dropped_family": "NONE" if ref_label == "REF_FULL_LT_4H" else "ALL_6_FAMS_IN_2TO4H",
            "items_dropped_per_system": 0 if ref_label == "REF_FULL_LT_4H" else 7,
            "dropped_items_summary": desc,
            "mean_pred_pct": s["mean_pred_pct"],
            "mean_actual_pct": s["mean_actual_pct"],
            "mean_error_pp": s["mean_error_pp"],
            "median_error_pp": s["median_error_pp"],
            "mae_pp": s["mae_pp"],
            "n_positive": s["n_positive"],
            "n_negative": s["n_negative"],
            "n_tie": s["n_tie"],
        })

    for mode_name in ["drop_2to4h_items_of_family", "drop_entire_family_from_lt4h"]:
        for dfam in fams_2_4:
            evs = []
            dropped_ids = set()
            for a in agents:
                mrows = by_model[a["model"]]
                ts4 = [r for r in mrows if r["minutes"] >= 240.0]
                if mode_name == "drop_2to4h_items_of_family":
                    tr = [r for r in mrows if r["minutes"] < 240.0 and not (120.0 <= r["minutes"] < 240.0 and r["family"] == dfam)]
                    for r in mrows:
                        if 120.0 <= r["minutes"] < 240.0 and r["family"] == dfam:
                            dropped_ids.add(r["item"])
                else:
                    tr = [r for r in mrows if r["minutes"] < 240.0 and r["family"] != dfam]
                    for r in mrows:
                        if r["minutes"] < 240.0 and r["family"] == dfam:
                            dropped_ids.add(r["item"])
                assert_no_leakage(tr, ts4)
                c, _, _ = fit_short_logistic(tr)
                evs.append({**eval_predictions(ts4, c), "model": a["model"], "name": a["name"]})
            s = summarize_across_systems(f"{mode_name}__F{dfam}", evs, "posthoc_exploratory")
            item_desc = "; ".join(
                f"item={i}({all_items[i]['minutes']:.1f}m,wt={all_items[i]['weight']:.3f},{all_items[i]['timing']})"
                for i in sorted(dropped_ids)
            )
            lo24fo_rows.append({
                "mode": mode_name,
                "dropped_family": f"F{dfam:02d}",
                "items_dropped_per_system": len(dropped_ids),
                "dropped_items_summary": item_desc,
                "mean_pred_pct": s["mean_pred_pct"],
                "mean_actual_pct": s["mean_actual_pct"],
                "mean_error_pp": s["mean_error_pp"],
                "median_error_pp": s["median_error_pp"],
                "mae_pp": s["mae_pp"],
                "n_positive": s["n_positive"],
                "n_negative": s["n_negative"],
                "n_tie": s["n_tie"],
            })

    # Also export the 7-item 2-4h pocket + duration-octave profile table
    pocket_rows = []
    for it in items_2_4:
        it_id = it["item"]
        vals = [r["actual"] * 100.0 for m in by_model.values() for r in m if r["item"] == it_id]
        nz = sum(1 for v in vals if v > 0.0)
        in_ge4_fam = any(v["family"] == it["family"] and v["minutes"] >= 240.0 for v in all_items.values())
        pocket_rows.append({
            "item": it_id,
            "family": f"F{it['family']:02d}",
            "source": it["source"],
            "timing": it["timing"],
            "minutes": f"{it['minutes']:.1f}",
            "weight": f"{it['weight']:.3f}",
            "evaluated_systems": len(vals),
            "systems_with_nonzero_score": f"{nz}/{len(vals)}",
            "mean_pass_rate_23sys_pct": f"{sum(vals)/len(vals):.4f}",
            "shares_family_with_ge4h_test": "YES" if in_ge4_fam else "NO",
        })

    write_csv("longholdout_systems.csv", sys_rows)
    write_csv("longholdout_summary.csv", summary_rows)
    write_csv("longholdout_item_predictions_4h.csv", item_pred_rows)
    write_csv("longholdout_lotfo_4h.csv", lotfo_rows)
    write_csv("longholdout_overlap_timing.csv", overlap_rows)
    write_csv("longholdout_missing_scope.csv", missing_scope_rows)
    write_csv("longholdout_fixed_test_systems.csv", fixed_sys_rows)
    write_csv("longholdout_fixed_test_summary.csv", fixed_sum_rows)
    write_csv("longholdout_decomp_2to4h.csv", decomp_rows)
    write_csv("longholdout_lo24fo.csv", lo24fo_rows)
    write_csv("longholdout_2to4h_items.csv", pocket_rows)

    print("\n=== POST-HOC FIXED TEST SUMMARY ===")
    for r in fixed_sum_rows:
        if r["spec"].endswith("__main_all") or r["spec"].endswith("__strict_family_disjoint"):
            print(
                f"  {r['spec']:50s} | err={r['mean_error_pp']:8s}pp MAE={r['mae_pp']:7s}pp "
                f"+/-/0={r['n_positive']:2d}/{r['n_negative']:2d}/{r['n_tie']} | best={r['best_calibrated_system']}"
            )
    print("\n=== 2H -> 4H DECOMPOSITION MEAN ===")
    mr = decomp_rows[-1]
    print(
        f"  E(<2,>=2)={mr['err_lt2_ge2_pp']}pp -> E(<2,>=4)={mr['err_lt2_ge4_pp']}pp "
        f"[Delta_test={mr['delta_test_only_pp']}pp] -> E(<4,>=4)={mr['err_lt4_ge4_pp']}pp "
        f"[Delta_train={mr['delta_train_only_pp']}pp] | Total={mr['delta_total_2to4_pp']}pp"
    )


if __name__ == "__main__":
    main()
