#!/usr/bin/env python3
"""Retrospective audit of METR Time Horizons 1.1 doubling pace & task-subset sensitivity.

Implements design.md strictly offline inside the current directory using only Python 3 stdlib:
  Step 1: Published p50 (and p80 control) doubling-time regressions + continuous 2025-01-01
          piecewise-linear hinge slope comparison across cohorts, weights, and LOSO.
  Step 2: Independent item-level weighted logistic replication from results.csv, reconciliation
          against agents.csv, deletion of the 7 tasks in [120, 240) min (fixed vs recomputed
          family weights), leave-one-task-family-out (all families), baseline-timing-only fit
          diagnostics (flagging out-of-support extrapolation & fit degradation), and
          synchronized family-cluster bootstrap (B=1000) across all 23 systems.
"""
import csv
import datetime as dt
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIGIN_DATE = dt.date(2023, 3, 14)
KNOT_DATE = dt.date(2025, 1, 1)
KNOT_DAY = (KNOT_DATE - ORIGIN_DATE).days  # 659 days after 2023-03-14
LN4 = math.log(4.0)  # logit(0.80) = +1.3862943611198906


def parse_date(s: str) -> dt.date:
    y, m, d = (int(x) for x in s.split("-"))
    return dt.date(y, m, d)


def load_data():
    agents = []
    with (ROOT / "agents.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            d_obj = parse_date(r["date"])
            name = r["name"]
            agents.append({
                "model": int(r["model"]),
                "name": name,
                "date": r["date"],
                "date_obj": d_obj,
                "month": r["date"][:7],
                "day_t": float((d_obj - ORIGIN_DATE).days),
                "knot_u": float((d_obj - KNOT_DATE).days),
                "key": r["key"],
                "pub_slope": float(r["slope"]),
                "pub_intercept": float(r["intercept"]),
                "pub_score": float(r["score"]),
                "pub_p50": float(r["p50"]),
                "pub_p80": float(r["p80"]),
                "crosscheck": int(r["crosscheck"]),
                "is_preview": "preview" in name.lower(),
            })
    agents.sort(key=lambda x: (x["date"], x["model"]))

    people = {}
    with (ROOT / "people.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            people[int(r["item"])] = (int(r["trials"]), int(r["positives"]))

    by_model = defaultdict(list)
    all_items = {}
    seen = set()
    with (ROOT / "results.csv").open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            mid = int(r["model"])
            it = int(r["item"])
            assert (mid, it) not in seen
            seen.add((mid, it))
            w, n = int(r["wins"]), int(r["runs"])
            mins = float(r["minutes"])
            rec = {
                "model": mid,
                "item": it,
                "family": int(r["family"]),
                "timing": r["timing"],
                "source": r["source"],
                "minutes": mins,
                "log2_min": math.log2(mins),
                "wins": w,
                "runs": n,
                "actual": w / n,
                "csv_weight": float(r["weight"]),
            }
            by_model[mid].append(rec)
            if it not in all_items:
                all_items[it] = {
                    "item": it,
                    "family": rec["family"],
                    "timing": rec["timing"],
                    "source": rec["source"],
                    "minutes": mins,
                    "csv_weight": rec["csv_weight"],
                }

    assert len(agents) == 23 and len(all_items) == 228 and len(people) == 228
    return agents, people, by_model, all_items


# =============================================================================
# Weighted Linear & Continuous Piecewise-Linear (Hinge) Regression Solvers
# =============================================================================
def solve_linear_3x3(A, b):
    """Gaussian elimination with partial pivoting for 3x3 linear system."""
    M = [row[:] + [rhs] for row, rhs in zip(A, b)]
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-15:
            return None
        M[col], M[piv] = M[piv], M[col]
        div = M[col][col]
        for j in range(col, 4):
            M[col][j] /= div
        for r in range(3):
            if r != col:
                fac = M[r][col]
                for j in range(col, 4):
                    M[r][j] -= fac * M[col][j]
    return [M[i][3] for i in range(3)]


def weighted_ols_line(ts, ys, ws):
    """Fit y = alpha + beta * t with weights ws."""
    sw = sum(ws)
    if sw <= 0 or len(ts) < 2:
        return None
    mt = sum(w * t for w, t in zip(ws, ts)) / sw
    my = sum(w * y for w, y in zip(ws, ys)) / sw
    sxx = sum(w * (t - mt) ** 2 for w, t in zip(ws, ts))
    if sxx <= 1e-15:
        return None
    sxy = sum(w * (t - mt) * (y - my) for w, t, y in zip(ws, ts, ys))
    syy = sum(w * (y - my) ** 2 for w, y in zip(ws, ys))
    beta = sxy / sxx
    alpha = my - beta * mt
    sse = sum(w * (y - (alpha + beta * t)) ** 2 for w, t, y in zip(ws, ts, ys))
    r2 = 1.0 - (sse / syy) if syy > 1e-15 else 0.0
    dof = len(ts) - 2
    se_beta = math.sqrt((sse / dof) / sxx) if dof > 0 and sxx > 0 else float("nan")
    return {
        "alpha": alpha,
        "beta": beta,
        "se_beta": se_beta,
        "doubling_days": (1.0 / beta) if beta > 0 else None,
        "r2": r2,
    }


def weighted_hinge_2025(us, ys, ws):
    """Continuous piecewise-linear fit at u=0 (2025-01-01):
    y = alpha_k + beta_pre * min(u, 0) + beta_post * max(u, 0).
    """
    n_pre = sum(1 for u in us if u < 0)
    n_post = sum(1 for u in us if u >= 0)
    if n_pre < 2 or n_post < 2 or len(us) < 4:
        return None
    X = [[1.0, min(u, 0.0), max(u, 0.0)] for u in us]
    XtWX = [[0.0] * 3 for _ in range(3)]
    XtWy = [0.0] * 3
    for row, y, w in zip(X, ys, ws):
        for i in range(3):
            XtWy[i] += w * row[i] * y
            for j in range(3):
                XtWX[i][j] += w * row[i] * row[j]
    sol = solve_linear_3x3(XtWX, XtWy)
    if sol is None:
        return None
    ak, b_pre, b_post = sol
    d_beta = b_post - b_pre

    # Compute standard error of delta_beta = [0, -1, +1] @ cov @ [0, -1, +1]^T under homoskedastic WLS
    sw = sum(ws)
    my = sum(w * y for w, y in zip(ws, ys)) / sw
    syy = sum(w * (y - my) ** 2 for w, y in zip(ws, ys))
    sse = sum(w * (y - (ak + b_pre * row[1] + b_post * row[2])) ** 2 for row, y, w in zip(X, ys, ws))
    r2 = 1.0 - (sse / syy) if syy > 1e-15 else 0.0
    dof = len(us) - 3
    se_db = float("nan")
    if dof > 0:
        # Solve XtWX * v = [0, -1, 1]^T
        v = solve_linear_3x3(XtWX, [0.0, -1.0, 1.0])
        if v is not None:
            s2 = sse / dof
            var_db = s2 * (-v[1] + v[2])
            if var_db >= 0:
                se_db = math.sqrt(var_db)

    return {
        "alpha_knot": ak,
        "beta_pre": b_pre,
        "beta_post": b_post,
        "delta_beta": d_beta,
        "se_delta_beta": se_db,
        "doubling_pre": (1.0 / b_pre) if b_pre > 0 else None,
        "doubling_post": (1.0 / b_post) if b_post > 0 else None,
        "r2_hinge": r2,
    }


def fmt_dbl(val):
    return f"{val:.2f}" if (val is not None and val > 0) else "NO_POSITIVE_DOUBLING"


def analyze_trend_spec(spec_id, stage, metric_name, sub_agents, horizons_map, weights=None):
    """Run overall linear + continuous 2025-01-01 hinge + separate-segment diagnostic."""
    rows = sorted(sub_agents, key=lambda a: (a["date"], a["model"]))
    n = len(rows)
    if weights is None:
        ws = [1.0] * n
    else:
        ws = weights
    ts = [a["day_t"] for a in rows]
    us = [a["knot_u"] for a in rows]
    ys = [math.log2(horizons_map[a["model"]]) for a in rows]

    ols = weighted_ols_line(ts, ys, ws)
    hinge = weighted_hinge_2025(us, ys, ws)

    pre_rows = [(a, y, w) for a, y, w in zip(rows, ys, ws) if a["knot_u"] < 0]
    post_rows = [(a, y, w) for a, y, w in zip(rows, ys, ws) if a["knot_u"] >= 0]

    sep_pre = weighted_ols_line([x[0]["day_t"] for x in pre_rows], [x[1] for x in pre_rows], [x[2] for x in pre_rows]) if len(pre_rows) >= 2 else None
    sep_post = weighted_ols_line([x[0]["day_t"] for x in post_rows], [x[1] for x in post_rows], [x[2] for x in post_rows]) if len(post_rows) >= 2 else None
    sep_db = (sep_post["beta"] - sep_pre["beta"]) if (sep_pre and sep_post) else None

    pre_span = (pre_rows[-1][0]["date_obj"] - pre_rows[0][0]["date_obj"]).days if pre_rows else 0
    post_span = (post_rows[-1][0]["date_obj"] - post_rows[0][0]["date_obj"]).days if post_rows else 0
    tot_span = (rows[-1]["date_obj"] - rows[0]["date_obj"]).days if rows else 0

    if hinge is not None:
        db = hinge["delta_beta"]
        acc_dir = "FASTER_POST_2025" if db > 1e-12 else ("SLOWER_POST_2025" if db < -1e-12 else "FLAT")
    else:
        db = None
        acc_dir = "INSUFFICIENT_SEGMENT_DATA"

    return {
        "stage": stage,
        "metric": metric_name,
        "spec": spec_id,
        "n_systems": n,
        "first_date": rows[0]["date"],
        "last_date": rows[-1]["date"],
        "total_span_days": tot_span,
        "overall_slope_log2_per_day": f"{ols['beta']:.6f}" if ols else "NA",
        "overall_slope_se": f"{ols['se_beta']:.6f}" if (ols and not math.isnan(ols["se_beta"])) else "NA",
        "overall_doubling_days": fmt_dbl(ols["doubling_days"]) if ols else "NA",
        "overall_r2": f"{ols['r2']:.4f}" if ols else "NA",
        "n_pre_2025": len(pre_rows),
        "pre_date_range": f"{pre_rows[0][0]['date']}..{pre_rows[-1][0]['date']}" if pre_rows else "NONE",
        "pre_span_days": pre_span,
        "n_post_2025": len(post_rows),
        "post_date_range": f"{post_rows[0][0]['date']}..{post_rows[-1][0]['date']}" if post_rows else "NONE",
        "post_span_days": post_span,
        "hinge_beta_pre": f"{hinge['beta_pre']:.6f}" if hinge else "NA",
        "hinge_doubling_pre_days": fmt_dbl(hinge["doubling_pre"]) if hinge else "NA",
        "hinge_beta_post": f"{hinge['beta_post']:.6f}" if hinge else "NA",
        "hinge_doubling_post_days": fmt_dbl(hinge["doubling_post"]) if hinge else "NA",
        "hinge_delta_beta": f"{db:+.6f}" if db is not None else "NA",
        "hinge_delta_beta_se": f"{hinge['se_delta_beta']:.6f}" if (hinge and not math.isnan(hinge["se_delta_beta"])) else "NA",
        "hinge_accel_direction": acc_dir,
        "hinge_r2": f"{hinge['r2_hinge']:.4f}" if hinge else "NA",
        "unjoined_doubling_pre_days": fmt_dbl(sep_pre["doubling_days"]) if sep_pre else "NA",
        "unjoined_doubling_post_days": fmt_dbl(sep_post["doubling_days"]) if sep_post else "NA",
        "unjoined_delta_beta": f"{sep_db:+.6f}" if sep_db is not None else "NA",
    }


def get_record_frontier(sub_agents, horizons_map):
    """Keep systems that set a strict new running record on their release date
    (taking the higher system on any same-date tie)."""
    by_date = defaultdict(list)
    for a in sub_agents:
        by_date[a["date"]].append(a)
    kept = []
    running_max = -1.0
    for d in sorted(by_date.keys()):
        best_a = max(by_date[d], key=lambda a: horizons_map[a["model"]])
        val = horizons_map[best_a["model"]]
        if val > running_max:
            kept.append(best_a)
            running_max = val
    return kept


def get_month_balanced_weights(sub_agents):
    cnt = Counter(a["month"] for a in sub_agents)
    n_months = len(cnt)
    # Normalize so sum(weights) == len(sub_agents) for comparable DOF scaling
    scale = len(sub_agents) / n_months
    return [scale / cnt[a["month"]] for a in sub_agents]


# =============================================================================
# Item-Level Weighted Logistic Fitter
# =============================================================================
def sigmoid(z: float) -> float:
    if z >= 35.0:
        return 1.0
    if z <= -35.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def fit_item_logistic(rows, weight_key="csv_weight"):
    n_it = len(rows)
    n_fam = len({r["family"] for r in rows})
    if n_it < 15 or n_fam < 5:
        return None
    xs = [r["log2_min"] for r in rows]
    ys = [r["actual"] for r in rows]
    ws = [r[weight_key] for r in rows]
    w_tot = sum(ws)
    w_score = sum(w * y for w, y in zip(ws, ys)) / w_tot
    eff_wins = sum(w * y for w, y in zip(ws, ys))
    eff_losses = sum(w * (1.0 - y) for w, y in zip(ws, ys))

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
            d = p - y
            pq = max(1e-12, p * (1.0 - p))
            g0 += w * d
            g1 += w * d * x
            h00 += w * pq
            h01 += w * pq * x
            h11 += w * pq * x * x
        if max(abs(g0), abs(g1)) < 1e-10:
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

    se_b1 = math.sqrt(h00 / det) if det > 1e-16 else float("inf")
    max_min = max(r["minutes"] for r in rows)
    min_min = min(r["minutes"] for r in rows)

    if b1 >= -1e-9:
        p50 = None
        p80 = None
    else:
        log2_p50 = -b0 / b1
        log2_p80 = (LN4 - b0) / b1
        p50 = 2.0 ** min(max(log2_p50, -30.0), 30.0)
        p80 = 2.0 ** min(max(log2_p80, -30.0), 30.0)

    flags = []
    if not converged:
        flags.append("NON_CONVERGED")
    if b1 >= -1e-9:
        flags.append("NON_NEGATIVE_SLOPE")
    if p50 is not None and p50 > max_min:
        flags.append("P50_ABOVE_MAX_TASK_DURATION")
    if p50 is not None and p50 < min_min:
        flags.append("P50_BELOW_MIN_TASK_DURATION")
    if se_b1 >= 0.30:
        flags.append("WARN_HIGH_SLOPE_SE")
    if min(eff_wins, eff_losses) < 5.0:
        flags.append("WARN_SPARSE_TAIL")

    return {
        "b0": b0,
        "b1": b1,
        "se_b1": se_b1,
        "score": w_score,
        "p50": p50,
        "p80": p80,
        "n_items": n_it,
        "n_fams": n_fam,
        "max_min": max_min,
        "eff_wins": eff_wins,
        "eff_losses": eff_losses,
        "status": "OK" if not flags else ";".join(flags),
    }


def attach_recomputed_weights(rows, global_fam_counts=None):
    """Attach 1/sqrt(N_fam) weights (either per-system evaluated family count or global)."""
    if global_fam_counts is None:
        fc = Counter(r["family"] for r in rows)
    else:
        fc = global_fam_counts
    out = []
    for r in rows:
        nr = dict(r)
        nr["recomp_weight"] = 1.0 / math.sqrt(fc[r["family"]])
        out.append(nr)
    return out


def write_csv(name: str, rows: list[dict]):
    path = ROOT / name
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {name:44s} ({len(rows):4d} rows)")


def main():
    agents, people, by_model, all_items = load_data()

    pub_p50_map = {a["model"]: a["pub_p50"] for a in agents}
    pub_p80_map = {a["model"]: a["pub_p80"] for a in agents}

    # =========================================================================
    # STEP 1: Published p50 & p80 Trend + 2025-01-01 Piecewise Hinge + LOSO
    # =========================================================================
    trend_rows = []
    loso_rows = []

    p50_frontier = get_record_frontier(agents, pub_p50_map)
    p80_frontier = get_record_frontier(agents, pub_p80_map)
    no_prev = [a for a in agents if not a["is_preview"]]
    from_2024 = [a for a in agents if a["date"] >= "2024-01-01"]
    last_date_str = max(a["date"] for a in agents)
    no_last_date = [a for a in agents if a["date"] != last_date_str]
    from_2024_no_prev = [a for a in agents if a["date"] >= "2024-01-01" and not a["is_preview"]]
    frontier_no_prev_p50 = get_record_frontier(no_prev, pub_p50_map)
    frontier_no_prev_p80 = get_record_frontier(no_prev, pub_p80_map)
    frontier_2024_p50 = [a for a in p50_frontier if a["date"] >= "2024-01-01"]
    frontier_2024_p80 = [a for a in p80_frontier if a["date"] >= "2024-01-01"]

    for metric_lbl, hmap, own_front, own_front_noprev, own_front_2024 in [
        ("published_p50", pub_p50_map, p50_frontier, frontier_no_prev_p50, frontier_2024_p50),
        ("published_p80", pub_p80_map, p80_frontier, frontier_no_prev_p80, frontier_2024_p80),
    ]:
        specs = [
            ("primary_all23_equal_wt", "primary" if metric_lbl == "published_p50" else "p80_control", agents, None),
            ("exclude_previews_21", "sensitivity", no_prev, None),
            ("record_frontier_own", "sensitivity", own_front, None),
            ("record_frontier_p50set", "sensitivity", p50_frontier, None),
            ("month_balanced_all23", "sensitivity", agents, get_month_balanced_weights(agents)),
            ("from_2024_onward_21", "sensitivity", from_2024, None),
            ("exclude_first_point_M01_22", "sensitivity", [a for a in agents if a["model"] != 1], None),
            ("exclude_last_date_22", "sensitivity", no_last_date, None),
            ("from_2024_exclude_previews_19", "sensitivity", from_2024_no_prev, None),
            ("record_frontier_exclude_previews", "sensitivity", own_front_noprev, None),
            ("record_frontier_from_2024", "sensitivity", own_front_2024, None),
        ]
        for sp_id, stg, sub_a, wts in specs:
            trend_rows.append(analyze_trend_spec(sp_id, stg, metric_lbl, sub_a, hmap, wts))

        # Leave-one-system-out across all 23 systems
        for drop_a in agents:
            sub_a = [a for a in agents if a["model"] != drop_a["model"]]
            res = analyze_trend_spec(f"drop_M{drop_a['model']:02d}", "loso", metric_lbl, sub_a, hmap, None)
            loso_rows.append({
                "metric": metric_lbl,
                "dropped_model": drop_a["model"],
                "dropped_name": drop_a["name"],
                "dropped_date": drop_a["date"],
                "is_preview": "YES" if drop_a["is_preview"] else "NO",
                "overall_doubling_days": res["overall_doubling_days"],
                "hinge_doubling_pre_days": res["hinge_doubling_pre_days"],
                "hinge_doubling_post_days": res["hinge_doubling_post_days"],
                "hinge_delta_beta": res["hinge_delta_beta"],
                "hinge_accel_direction": res["hinge_accel_direction"],
                "unjoined_delta_beta": res["unjoined_delta_beta"],
            })

    # =========================================================================
    # STEP 2A & 2B & 2D: Item-Level Replication, Drop 2-4h (7 items), Baseline-Only
    # =========================================================================
    global_full_fc = Counter(v["family"] for v in all_items.values())
    global_no24_fc = Counter(v["family"] for v in all_items.values() if not (120.0 <= v["minutes"] < 240.0))
    global_base_fc = Counter(v["family"] for v in all_items.values() if v["timing"] == "baseline")

    reconcile_rows = []
    variant_maps_p50 = defaultdict(dict)
    variant_maps_p80 = defaultdict(dict)

    for a in agents:
        mid = a["model"]
        mrows = sorted(by_model[mid], key=lambda r: r["item"])

        # Variant 1: Full pool with official CSV weight (3-decimal rounded 1/sqrt(N_fam_global))
        m_full_csv = fit_item_logistic(mrows, "csv_weight")
        # Variant 2: Full pool with exact unrounded global 1/sqrt(N_fam_228)
        mrows_g_exact = attach_recomputed_weights(mrows, global_full_fc)
        m_full_gexact = fit_item_logistic(mrows_g_exact, "recomp_weight")
        # Variant 3: Full pool with per-system evaluated 1/sqrt(N_fam_eval)
        mrows_e_exact = attach_recomputed_weights(mrows, None)
        m_full_eexact = fit_item_logistic(mrows_e_exact, "recomp_weight")

        # Variant 4: Drop 7 items in [120, 240)m — FIXED CSV task weights
        rows_no24 = [r for r in mrows if not (120.0 <= r["minutes"] < 240.0)]
        m_no24_fixed = fit_item_logistic(rows_no24, "csv_weight")
        # Variant 5: Drop 7 items in [120, 240)m — RECOMPUTED global family weights 1/sqrt(N_fam_remaining)
        rows_no24_recomp_g = attach_recomputed_weights(rows_no24, global_no24_fc)
        m_no24_recomp_g = fit_item_logistic(rows_no24_recomp_g, "recomp_weight")
        # Variant 6: Drop 7 items in [120, 240)m — RECOMPUTED per-system family weights
        rows_no24_recomp_e = attach_recomputed_weights(rows_no24, None)
        m_no24_recomp_e = fit_item_logistic(rows_no24_recomp_e, "recomp_weight")

        # Variant 7: Measured timing only (timing == "baseline") — FIXED CSV weights
        rows_base = [r for r in mrows if r["timing"] == "baseline"]
        m_base_fixed = fit_item_logistic(rows_base, "csv_weight")
        # Variant 8: Measured timing only (timing == "baseline") — RECOMPUTED baseline family weights
        rows_base_recomp = attach_recomputed_weights(rows_base, global_base_fc)
        m_base_recomp = fit_item_logistic(rows_base_recomp, "recomp_weight")

        for vkey, fit_obj in [
            ("rep_full_csv_wt", m_full_csv),
            ("rep_full_global_exact_wt", m_full_gexact),
            ("rep_full_eval_exact_wt", m_full_eexact),
            ("drop_2to4h_fixed_wt", m_no24_fixed),
            ("drop_2to4h_recomp_global_wt", m_no24_recomp_g),
            ("drop_2to4h_recomp_eval_wt", m_no24_recomp_e),
            ("baseline_only_fixed_wt", m_base_fixed),
            ("baseline_only_recomp_wt", m_base_recomp),
        ]:
            if fit_obj and fit_obj["p50"] is not None:
                variant_maps_p50[vkey][mid] = fit_obj["p50"]
                variant_maps_p80[vkey][mid] = fit_obj["p80"]

        pub50 = a["pub_p50"]
        rep50 = m_full_csv["p50"]
        no24_f50 = m_no24_fixed["p50"]
        no24_r50 = m_no24_recomp_g["p50"]
        base_f50 = m_base_fixed["p50"]
        base_r50 = m_base_recomp["p50"]

        reconcile_rows.append({
            "model": mid,
            "name": a["name"],
            "date": a["date"],
            "is_preview": "YES" if a["is_preview"] else "NO",
            "evaluated_items": len(mrows),
            "pub_slope": f"{a['pub_slope']:.3f}",
            "rep_slope": f"{m_full_csv['b1']:.6f}",
            "pub_intercept": f"{a['pub_intercept']:.3f}",
            "rep_intercept": f"{m_full_csv['b0']:.6f}",
            "pub_score": f"{a['pub_score']:.6f}",
            "rep_score_csv_wt": f"{m_full_csv['score']:.6f}",
            "rep_score_global_exact_wt": f"{m_full_gexact['score']:.6f}",
            "rep_score_eval_exact_wt": f"{m_full_eexact['score']:.6f}",
            "pub_p50_min": f"{pub50:.4f}",
            "rep_full_eexact_p50_min": f"{m_full_eexact['p50']:.4f}",
            "eexact_vs_pub_p50_rel_pct": f"{100.0 * (m_full_eexact['p50'] / pub50 - 1.0):+.3f}",
            "rep_full_csv_p50_min": f"{rep50:.4f}",
            "rep_vs_pub_p50_rel_pct": f"{100.0 * (rep50 / pub50 - 1.0):+.3f}",
            "rep_full_gexact_p50_min": f"{m_full_gexact['p50']:.4f}",
            "gexact_vs_pub_p50_rel_pct": f"{100.0 * (m_full_gexact['p50'] / pub50 - 1.0):+.3f}",
            "drop_2to4h_fixed_wt_p50_min": f"{no24_f50:.4f}",
            "drop_2to4h_fixed_vs_rep_rel_pct": f"{100.0 * (no24_f50 / rep50 - 1.0):+.3f}",
            "drop_2to4h_recomp_wt_p50_min": f"{no24_r50:.4f}",
            "drop_2to4h_recomp_vs_rep_rel_pct": f"{100.0 * (no24_r50 / rep50 - 1.0):+.3f}",
            "baseline_only_items": len(rows_base),
            "baseline_max_task_min": f"{m_base_fixed['max_min']:.1f}",
            "baseline_fixed_wt_p50_min": f"{base_f50:.4f}" if base_f50 is not None else "DEGENERATE",
            "baseline_fixed_vs_rep_rel_pct": f"{100.0 * (base_f50 / rep50 - 1.0):+.2f}" if base_f50 is not None else "NA",
            "baseline_fixed_status": m_base_fixed["status"],
            "baseline_recomp_wt_p50_min": f"{base_r50:.4f}" if base_r50 is not None else "DEGENERATE",
            "baseline_recomp_status": m_base_recomp["status"],
        })

    # Trend comparisons across item-level variants (All 23, Exclude Previews, Record Frontier, From 2024)
    subset_trend_rows = []
    for vkey in [
        "rep_full_csv_wt",
        "rep_full_global_exact_wt",
        "rep_full_eval_exact_wt",
        "drop_2to4h_fixed_wt",
        "drop_2to4h_recomp_global_wt",
        "drop_2to4h_recomp_eval_wt",
        "baseline_only_fixed_wt",
        "baseline_only_recomp_wt",
    ]:
        hmap50 = variant_maps_p50[vkey]
        if len(hmap50) == 23:
            subset_trend_rows.append(analyze_trend_spec(f"{vkey}__all23", "item_level_p50", "item_p50", agents, hmap50))
            subset_trend_rows.append(analyze_trend_spec(f"{vkey}__exclude_previews_21", "item_level_p50", "item_p50", no_prev, hmap50))
            subset_trend_rows.append(analyze_trend_spec(f"{vkey}__record_frontier_p50set", "item_level_p50", "item_p50", p50_frontier, hmap50))
            subset_trend_rows.append(analyze_trend_spec(f"{vkey}__from_2024_onward_21", "item_level_p50", "item_p50", from_2024, hmap50))

    # =========================================================================
    # STEP 2C: Leave-One-Task-Family-Out (LOFO) across ALL families in results.csv
    # =========================================================================
    all_families = sorted({v["family"] for v in all_items.values()})
    rep_base_trend = analyze_trend_spec("rep_full_csv_wt__all23", "ref", "item_p50", agents, variant_maps_p50["rep_full_csv_wt"])
    ref_dbl = float(rep_base_trend["overall_doubling_days"])
    ref_db = float(rep_base_trend["hinge_delta_beta"])

    lofo_rows = []
    for dfam in all_families:
        fam_items = [v for v in all_items.values() if v["family"] == dfam]
        h_fixed = {}
        h_recomp = {}
        max_rel_shift = 0.0
        max_shift_sys = ""
        max_signed_rel = 0.0
        for a in agents:
            mid = a["model"]
            sub_r = [r for r in by_model[mid] if r["family"] != dfam]
            fit_f = fit_item_logistic(sub_r, "csv_weight")
            fit_rc = fit_item_logistic(attach_recomputed_weights(sub_r, None), "recomp_weight")
            h_fixed[mid] = fit_f["p50"]
            h_recomp[mid] = fit_rc["p50"]
            rel = 100.0 * (fit_f["p50"] / variant_maps_p50["rep_full_csv_wt"][mid] - 1.0)
            if abs(rel) > max_rel_shift:
                max_rel_shift = abs(rel)
                max_signed_rel = rel
                max_shift_sys = f"M{mid:02d} {a['name']} ({rel:+.2f}%)"

        tr_f = analyze_trend_spec(f"drop_fam_{dfam}", "lofo", "item_p50", agents, h_fixed)
        tr_rc = analyze_trend_spec(f"drop_fam_{dfam}_rc", "lofo", "item_p50", agents, h_recomp)
        d_val = float(tr_f["overall_doubling_days"])
        db_val = float(tr_f["hinge_delta_beta"])
        lofo_rows.append({
            "dropped_family": dfam,
            "items_in_family": len(fam_items),
            "min_duration_min": f"{min(x['minutes'] for x in fam_items):.2f}",
            "max_duration_min": f"{max(x['minutes'] for x in fam_items):.2f}",
            "sources": "+".join(sorted({x["source"] for x in fam_items})),
            "overall_doubling_days_fixed_wt": f"{d_val:.2f}",
            "overall_doubling_days_recomp_wt": tr_rc["overall_doubling_days"],
            "doubling_shift_vs_full_days": f"{d_val - ref_dbl:+.2f}",
            "hinge_doubling_pre_days": tr_f["hinge_doubling_pre_days"],
            "hinge_doubling_post_days": tr_f["hinge_doubling_post_days"],
            "hinge_delta_beta": tr_f["hinge_delta_beta"],
            "delta_beta_shift": f"{db_val - ref_db:+.6f}",
            "hinge_accel_direction": tr_f["hinge_accel_direction"],
            "max_single_system_p50_shift": max_shift_sys,
            "max_single_system_signed_pct": f"{max_signed_rel:+.3f}",
        })

    # =========================================================================
    # STEP 2E: Synchronized Family-Cluster Bootstrap (B = 1000, seed = 20261222)
    # =========================================================================
    B = 1000
    rng = random.Random(20261222)
    # Pre-group each model's items by family for fast synchronized resampling
    model_fam_items = {}
    model_fam_items_no24 = {}
    for a in agents:
        mid = a["model"]
        fb_full = defaultdict(list)
        fb_no24 = defaultdict(list)
        for r in by_model[mid]:
            fb_full[r["family"]].append(r)
            if not (120.0 <= r["minutes"] < 240.0):
                fb_no24[r["family"]].append(r)
        model_fam_items[mid] = fb_full
        model_fam_items_no24[mid] = fb_no24

    boot_dbl_full = []
    boot_dbl_no24 = []
    boot_dbl_diff = []
    boot_db_full = []
    boot_db_no24 = []
    boot_pre_dbl = []
    boot_post_dbl = []
    boot_sys_p50 = defaultdict(list)
    boot_sys_no24_ratio = defaultdict(list)

    ts_all = [a["day_t"] for a in agents]
    us_all = [a["knot_u"] for a in agents]
    ws_eq = [1.0] * len(agents)

    n_fams_total = len(all_families)
    for _ in range(B):
        drawn_fams = [all_families[rng.randrange(n_fams_total)] for _ in range(n_fams_total)]
        fam_mult = Counter(drawn_fams)

        ys_full = []
        ys_no24 = []
        ok_draw = True
        for a in agents:
            mid = a["model"]
            rows_b = []
            rows_b_no24 = []
            fb_f = model_fam_items[mid]
            fb_n = model_fam_items_no24[mid]
            for fam_id, mult in fam_mult.items():
                if fam_id in fb_f:
                    for r in fb_f[fam_id]:
                        nr = dict(r)
                        nr["boot_wt"] = r["csv_weight"] * mult
                        rows_b.append(nr)
                if fam_id in fb_n:
                    for r in fb_n[fam_id]:
                        nr = dict(r)
                        nr["boot_wt"] = r["csv_weight"] * mult
                        rows_b_no24.append(nr)
            ff = fit_item_logistic(rows_b, "boot_wt")
            fn = fit_item_logistic(rows_b_no24, "boot_wt")
            if not ff or ff["p50"] is None or not fn or fn["p50"] is None:
                ok_draw = False
                break
            boot_sys_p50[mid].append(ff["p50"])
            boot_sys_no24_ratio[mid].append(100.0 * (fn["p50"] / ff["p50"] - 1.0))
            ys_full.append(math.log2(ff["p50"]))
            ys_no24.append(math.log2(fn["p50"]))

        if not ok_draw:
            continue
        ols_f = weighted_ols_line(ts_all, ys_full, ws_eq)
        ols_n = weighted_ols_line(ts_all, ys_no24, ws_eq)
        hng_f = weighted_hinge_2025(us_all, ys_full, ws_eq)
        hng_n = weighted_hinge_2025(us_all, ys_no24, ws_eq)
        if ols_f and ols_f["doubling_days"] and ols_n and ols_n["doubling_days"]:
            boot_dbl_full.append(ols_f["doubling_days"])
            boot_dbl_no24.append(ols_n["doubling_days"])
            boot_dbl_diff.append(ols_n["doubling_days"] - ols_f["doubling_days"])
        if hng_f and hng_n:
            boot_db_full.append(hng_f["delta_beta"])
            boot_db_no24.append(hng_n["delta_beta"])
            if hng_f["doubling_pre"]:
                boot_pre_dbl.append(hng_f["doubling_pre"])
            if hng_f["doubling_post"]:
                boot_post_dbl.append(hng_f["doubling_post"])

    def pctile(arr, q):
        s = sorted(arr)
        idx = q * (len(s) - 1)
        lo = int(math.floor(idx))
        hi = int(math.ceil(idx))
        return s[lo] + (idx - lo) * (s[hi] - s[lo])

    boot_summary_rows = [
        {
            "quantity": "overall_doubling_days_full_suite",
            "valid_draws": len(boot_dbl_full),
            "point_estimate": rep_base_trend["overall_doubling_days"],
            "boot_p025": f"{pctile(boot_dbl_full, 0.025):.2f}",
            "boot_p500": f"{pctile(boot_dbl_full, 0.500):.2f}",
            "boot_p975": f"{pctile(boot_dbl_full, 0.975):.2f}",
            "share_positive_pct": "100.0",
        },
        {
            "quantity": "overall_doubling_days_drop_2to4h_7items",
            "valid_draws": len(boot_dbl_no24),
            "point_estimate": [r["overall_doubling_days"] for r in subset_trend_rows if r["spec"] == "drop_2to4h_fixed_wt__all23"][0],
            "boot_p025": f"{pctile(boot_dbl_no24, 0.025):.2f}",
            "boot_p500": f"{pctile(boot_dbl_no24, 0.500):.2f}",
            "boot_p975": f"{pctile(boot_dbl_no24, 0.975):.2f}",
            "share_positive_pct": "100.0",
        },
        {
            "quantity": "paired_doubling_days_diff_drop2to4h_minus_full",
            "valid_draws": len(boot_dbl_diff),
            "point_estimate": f"{float([r['overall_doubling_days'] for r in subset_trend_rows if r['spec'] == 'drop_2to4h_fixed_wt__all23'][0]) - ref_dbl:+.2f}",
            "boot_p025": f"{pctile(boot_dbl_diff, 0.025):+.2f}",
            "boot_p500": f"{pctile(boot_dbl_diff, 0.500):+.2f}",
            "boot_p975": f"{pctile(boot_dbl_diff, 0.975):+.2f}",
            "share_positive_pct": f"{100.0 * sum(1 for x in boot_dbl_diff if x > 0) / len(boot_dbl_diff):.1f}",
        },
        {
            "quantity": "hinge_doubling_pre_2025_days_full",
            "valid_draws": len(boot_pre_dbl),
            "point_estimate": rep_base_trend["hinge_doubling_pre_days"],
            "boot_p025": f"{pctile(boot_pre_dbl, 0.025):.2f}",
            "boot_p500": f"{pctile(boot_pre_dbl, 0.500):.2f}",
            "boot_p975": f"{pctile(boot_pre_dbl, 0.975):.2f}",
            "share_positive_pct": f"{100.0 * len(boot_pre_dbl) / len(boot_db_full):.1f}",
        },
        {
            "quantity": "hinge_doubling_post_2025_days_full",
            "valid_draws": len(boot_post_dbl),
            "point_estimate": rep_base_trend["hinge_doubling_post_days"],
            "boot_p025": f"{pctile(boot_post_dbl, 0.025):.2f}",
            "boot_p500": f"{pctile(boot_post_dbl, 0.500):.2f}",
            "boot_p975": f"{pctile(boot_post_dbl, 0.975):.2f}",
            "share_positive_pct": f"{100.0 * len(boot_post_dbl) / len(boot_db_full):.1f}",
        },
        {
            "quantity": "hinge_delta_beta_post_minus_pre_full",
            "valid_draws": len(boot_db_full),
            "point_estimate": rep_base_trend["hinge_delta_beta"],
            "boot_p025": f"{pctile(boot_db_full, 0.025):+.6f}",
            "boot_p500": f"{pctile(boot_db_full, 0.500):+.6f}",
            "boot_p975": f"{pctile(boot_db_full, 0.975):+.6f}",
            "share_positive_pct": f"{100.0 * sum(1 for x in boot_db_full if x > 0) / len(boot_db_full):.1f}",
        },
        {
            "quantity": "hinge_delta_beta_post_minus_pre_drop_2to4h",
            "valid_draws": len(boot_db_no24),
            "point_estimate": [r["hinge_delta_beta"] for r in subset_trend_rows if r["spec"] == "drop_2to4h_fixed_wt__all23"][0],
            "boot_p025": f"{pctile(boot_db_no24, 0.025):+.6f}",
            "boot_p500": f"{pctile(boot_db_no24, 0.500):+.6f}",
            "boot_p975": f"{pctile(boot_db_no24, 0.975):+.6f}",
            "share_positive_pct": f"{100.0 * sum(1 for x in boot_db_no24 if x > 0) / len(boot_db_no24):.1f}",
        },
    ]

    boot_sys_rows = []
    for a in agents:
        mid = a["model"]
        arr = boot_sys_p50[mid]
        rat = boot_sys_no24_ratio[mid]
        boot_sys_rows.append({
            "model": mid,
            "name": a["name"],
            "date": a["date"],
            "rep_full_p50_min": f"{variant_maps_p50['rep_full_csv_wt'][mid]:.4f}",
            "boot_p50_p025_min": f"{pctile(arr, 0.025):.4f}",
            "boot_p50_p500_min": f"{pctile(arr, 0.500):.4f}",
            "boot_p50_p975_min": f"{pctile(arr, 0.975):.4f}",
            "drop2to4h_rel_shift_point_pct": f"{100.0 * (variant_maps_p50['drop_2to4h_fixed_wt'][mid] / variant_maps_p50['rep_full_csv_wt'][mid] - 1.0):+.3f}",
            "drop2to4h_rel_shift_p025_pct": f"{pctile(rat, 0.025):+.3f}",
            "drop2to4h_rel_shift_p975_pct": f"{pctile(rat, 0.975):+.3f}",
        })

    write_csv("horizonpace_published_trends.csv", trend_rows)
    write_csv("horizonpace_loso_systems.csv", loso_rows)
    write_csv("horizonpace_system_reconciliation.csv", reconcile_rows)
    write_csv("horizonpace_subset_trends.csv", subset_trend_rows)
    write_csv("horizonpace_lofo_families.csv", lofo_rows)
    write_csv("horizonpace_sync_bootstrap_summary.csv", boot_summary_rows)
    write_csv("horizonpace_sync_bootstrap_systems.csv", boot_sys_rows)

    print("\n=== STEP 1: PUBLISHED P50 & P80 TRENDS ===")
    for r in trend_rows:
        print(
            f"  {r['metric']:13s} | {r['spec']:34s} | N={r['n_systems']:2d} ({r['n_pre_2025']}/{r['n_post_2025']}) "
            f"| D_all={r['overall_doubling_days']:7s}d | D_pre={r['hinge_doubling_pre_days']:7s}d -> D_post={r['hinge_doubling_post_days']:7s}d "
            f"| dBeta={r['hinge_delta_beta']:10s} ({r['hinge_accel_direction']})"
        )

    print("\n=== STEP 2: ITEM-LEVEL SUBSET TRENDS (P50) ===")
    for r in subset_trend_rows:
        print(
            f"  {r['spec']:44s} | D_all={r['overall_doubling_days']:7s}d "
            f"| D_pre={r['hinge_doubling_pre_days']:7s}d -> D_post={r['hinge_doubling_post_days']:7s}d "
            f"| dBeta={r['hinge_delta_beta']:10s} ({r['hinge_accel_direction']})"
        )

    print("\n=== STEP 2E: SYNCHRONIZED FAMILY BOOTSTRAP (B=1000) ===")
    for r in boot_summary_rows:
        print(
            f"  {r['quantity']:48s} | pt={r['point_estimate']:10s} | 95% CI=[{r['boot_p025']}, {r['boot_p975']}] | pos%={r['share_positive_pct']}%"
        )


if __name__ == "__main__":
    main()
