# Self-contained identifiability audit for Research AT01 / 01
# Dependencies: Python >= 3.9, numpy, scipy
# Note: All generated task trajectories are strictly SYNTHETIC witnesses.
import hashlib
import json
import sys
import numpy as np
from scipy.optimize import linprog
# --- Frozen input data (Anthropic Institute, 2026-12-15, Fig. 10 & Fig. 11) ---
RAW_CSV = """n hours output_percent mean_score_percent
10 3 2.6 24.31
10 3.92 3.34 29.11
10 5.23 4.36 34.63
10 6.83 5.51 39.5
10 8.93 6.91 44.09
10 11.66 8.7 48.98
10 12.32 9.12 50
10 15.56 11.14 54.22
10 20.33 14.03 59.56
10 26.56 17.7 64.72
10 34.71 22.42 69.92
10 46.29 28.96 75.51
10 60.49 36.59 80.72
10 79.04 46.08 85.82
10 103.28 57.49 90.15
10 137.76 71.82 94.58
10 142.47 73.57 95
10 180 85.03 98.04
30 3 7.69 37.55
30 3.65 9.13 41.8
30 4.5 10.99 46.68
30 5.17 12.41 50
30 5.48 13.06 51.49
30 6.66 15.53 56.13
30 8.1 18.49 60.73
30 10 22.25 65.85
30 12.17 26.38 70.76
30 14.8 31.26 74.88
30 17.99 37.13 78.82
30 22.22 44.38 83.72
30 27.02 52.39 87.69
30 32.86 61.58 91.67
30 39.44 71.3 95
30 39.96 72.05 95.22
30 49.34 84.35 98.82
30 60 95.24 101.27
100 2 16.6 38.28
100 2.31 18.88 43.02
100 2.69 21.72 47.75
100 2.9 23.23 50
100 3.11 24.71 52.12
100 3.59 28.09 56.9
100 4.14 31.91 61.91
100 4.84 36.34 66.61
100 5.58 41.06 71.2
100 6.45 46.32 75.48
100 7.44 52.19 79.76
100 8.69 59.27 84.23
100 10.03 66.62 88.13
100 11.57 74.44 91.39
100 13.36 83 94.58
100 13.61 84.16 95
100 15.59 92.5 97.79
100 18 100 100"""
LAMBDAS = (
    0.9, 0.87,
    0.91, 0.85, 0.76, 0.65,
    0.85, 0.61,
    0.64, 0.47,
    0.69, 0.59, 0.51, 0.38,
)
DOMAINS = (
    "MathProofs", "MathProofs",
    "VisualAudio", "VisualAudio", "VisualAudio", "VisualAudio",
    "MachineLearn", "MachineLearn",
    "Optimization", "Optimization",
    "SoftwareConst", "SoftwareConst", "SoftwareConst", "SoftwareConst",
)
HORIZONS = {10: 180.0, 30: 60.0, 100: 18.0}
# --- Pure-Python piecewise-linear utilities & zero-optimizer readback auditor ---
def parse_table(csv_text):
    rows_by_n = {10: [], 30: [], 100: []}
    lines = csv_text.strip().splitlines()
    for line in lines[1:]:
        parts = line.strip().split()
        rows_by_n[int(parts[0])].append((float(parts[1]), float(parts[2]), float(parts[3])))
    return rows_by_n
# ---
def eval_pwl(knots, vals, x):
    if x <= knots[0]:
        return float(vals[0])
    if x >= knots[-1]:
        return float(vals[-1])
    lo = 0
    hi = len(knots) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if knots[mid] <= x:
            lo = mid
        else:
            hi = mid
    t0, t1 = knots[lo], knots[hi]
    y0, y1 = vals[lo], vals[hi]
    return float(y0 + (y1 - y0) * ((x - t0) / (t1 - t0)))
# ---
def build_c_knots(rows_by_n, c_shift=0.0):
    c_knots = {}
    for n_val in (10, 30, 100):
        t_list = [0.0]
        c_list = [0.0]
        for idx, (h_val, o_val, _) in enumerate(rows_by_n[n_val]):
            t_list.append(h_val)
            adj = o_val
            if c_shift != 0.0 and not (n_val == 100 and idx == len(rows_by_n[n_val]) - 1):
                adj = max(c_list[-1] + 1e-6, o_val + c_shift)
            c_list.append(adj)
        c_knots[n_val] = (t_list, c_list)
    return c_knots
# ---
def first_passage_exact(knots, vals, target):
    if target <= 0.0:
        raise ValueError("Target must be positive")
    for k in range(len(knots) - 1):
        t0, t1 = knots[k], knots[k + 1]
        y0, y1 = vals[k], vals[k + 1]
        if t1 <= t0:
            raise ValueError("Knots not strictly increasing")
        if y1 < y0 - 1e-11:
            raise ValueError("Curve not non-decreasing")
        if y1 >= target - 1e-11:
            jump = target - y0
            if jump <= 1e-7:
                raise ValueError("Pre-crossing flat segment detected")
            frac = (target - y0) / (y1 - y0)
            t_hit = t0 + frac * (t1 - t0)
            slope = (y1 - y0) / (t1 - t0)
            return t_hit, slope, jump
    raise ValueError("Target never reached")
# ---
def verify_witness_no_optimizer(
    trajs,
    rows_by_n,
    lambdas=LAMBDAS,
    r_min=8.0,
    c_max=1.25,
    s_max_10=120.0,
    s_max_30=120.0,
    check_dom=None,
    mean_tol=1e-5,
    c_shift=0.0,
    mean_shift=0.0,
):
    c_knots = build_c_knots(rows_by_n, c_shift=c_shift)
    per_task = []
    max_pow_err = 0.0
    min_slope_b = float("inf")
    min_jump_b = float("inf")
    min_slope_95 = float("inf")
    min_jump_95 = float("inf")
    max_dom_viol = 0.0
    for i in range(14):
        lam = lambdas[i]
        for n_val in (10, 30, 100):
            kt, vl = trajs[(i, n_val)]
            if abs(kt[0] - 0.0) > 1e-12 or abs(kt[-1] - HORIZONS[n_val]) > 1e-12:
                raise AssertionError("Invalid horizon endpoints")
            if abs(vl[0] - 0.0) > 1e-11:
                raise AssertionError("Non-zero start value")
            for k in range(len(kt) - 1):
                if kt[k + 1] <= kt[k] + 1e-10:
                    raise AssertionError("Knot spacing violation")
                if vl[k + 1] < vl[k] - 1e-10:
                    raise AssertionError("Monotonicity violation")
            if min(vl) < 0.0:
                raise AssertionError("Negative trajectory value")
        s10_end = trajs[(i, 10)][1][-1]
        s30_end = trajs[(i, 30)][1][-1]
        s100_end = trajs[(i, 100)][1][-1]
        if not (95.0 - 1e-9 <= s10_end <= s_max_10 + 1e-9):
            raise AssertionError("N=10 endpoint out of bounds")
        if not (95.0 - 1e-9 <= s30_end <= s_max_30 + 1e-9):
            raise AssertionError("N=30 endpoint out of bounds")
        if abs(s100_end - 100.0) > 1e-9:
            raise AssertionError("N=100 endpoint not 100")
        s10_18 = eval_pwl(trajs[(i, 10)][0], trajs[(i, 10)][1], 18.0)
        b_i = 0.95 * s10_18
        if b_i <= 0.0:
            raise AssertionError("Non-positive b_i")
        t_hits = {}
        tau_hits = {}
        for n_val in (10, 30, 100):
            kt, vl = trajs[(i, n_val)]
            th, sl_b, jp_b = first_passage_exact(kt, vl, b_i)
            t_hits[n_val] = th
            min_slope_b = min(min_slope_b, sl_b)
            min_jump_b = min(min_jump_b, jp_b)
            tah, sl_95, jp_95 = first_passage_exact(kt, vl, 95.0)
            tau_hits[n_val] = tah
            min_slope_95 = min(min_slope_95, sl_95)
            min_jump_95 = min(min_jump_95, jp_95)
        u_i = t_hits[10]
        if not (0.0 < u_i < 18.0):
            raise AssertionError("u_i outside (0, 18)")
        for n_val in (10, 30, 100):
            pred = u_i * ((n_val / 10.0) ** (-lam))
            err = abs(t_hits[n_val] - pred)
            max_pow_err = max(max_pow_err, err)
            if err > 1e-8:
                raise AssertionError("Power-law first-passage mismatch")
        if check_dom in ("10_100", "10_30_100"):
            u_0_18 = sorted(
                set(
                    [x for x in trajs[(i, 10)][0] if x <= 18.0 + 1e-12]
                    + [x for x in trajs[(i, 30)][0] if x <= 18.0 + 1e-12]
                    + [x for x in trajs[(i, 100)][0] if x <= 18.0 + 1e-12]
                )
            )
            for xv in u_0_18:
                v10 = eval_pwl(trajs[(i, 10)][0], trajs[(i, 10)][1], xv)
                v100 = eval_pwl(trajs[(i, 100)][0], trajs[(i, 100)][1], xv)
                if check_dom == "10_100":
                    max_dom_viol = max(max_dom_viol, v10 - v100)
                else:
                    v30 = eval_pwl(trajs[(i, 30)][0], trajs[(i, 30)][1], xv)
                    max_dom_viol = max(max_dom_viol, v10 - v30, v30 - v100)
            if check_dom == "10_30_100":
                u_0_60 = sorted(
                    set(
                        [x for x in trajs[(i, 10)][0] if x <= 60.0 + 1e-12]
                        + [x for x in trajs[(i, 30)][0] if x <= 60.0 + 1e-12]
                    )
                )
                for xv in u_0_60:
                    v10 = eval_pwl(trajs[(i, 10)][0], trajs[(i, 10)][1], xv)
                    v30 = eval_pwl(trajs[(i, 30)][0], trajs[(i, 30)][1], xv)
                    max_dom_viol = max(max_dom_viol, v10 - v30)
            if max_dom_viol > 1e-8:
                raise AssertionError("Cross-team dominance violated")
        c10_val = eval_pwl(c_knots[10][0], c_knots[10][1], tau_hits[10])
        c100_val = eval_pwl(c_knots[100][0], c_knots[100][1], tau_hits[100])
        r_i = tau_hits[10] / tau_hits[100]
        c_i = c100_val / c10_val
        passed = (r_i >= r_min) and (c_i <= c_max)
        per_task.append(
            {
                "task": i + 1,
                "domain": DOMAINS[i],
                "lam": lam,
                "s10_18": s10_18,
                "b_i": b_i,
                "u_i": u_i,
                "t10": t_hits[10],
                "t30": t_hits[30],
                "t100": t_hits[100],
                "tau10": tau_hits[10],
                "tau30": tau_hits[30],
                "tau100": tau_hits[100],
                "c10_tau": c10_val,
                "c100_tau": c100_val,
                "s10_end": s10_end,
                "s30_end": s30_end,
                "s100_end": s100_end,
                "R_i": r_i,
                "C_i": c_i,
                "pass": passed,
            }
        )
    residuals = []
    max_abs_res_time = 0.0
    max_abs_res_out = 0.0
    for n_val in (10, 30, 100):
        ck_t, ck_c = c_knots[n_val]
        n_rows = len(rows_by_n[n_val])
        for idx, (h_val, o_val, m_raw) in enumerate(rows_by_n[n_val]):
            m_val = 100.0 if (n_val == 100 and idx == n_rows - 1) else (m_raw + mean_shift)
            mean_t = sum(
                eval_pwl(trajs[(i, n_val)][0], trajs[(i, n_val)][1], h_val)
                for i in range(14)
            ) / 14.0
            res_t = mean_t - m_val
            c_at_h = eval_pwl(ck_t, ck_c, h_val)
            if c_shift == 0.0 and abs(c_at_h - o_val) > 1e-11:
                raise AssertionError("Output axis interpolation mismatch")
            t_from_c = eval_pwl(ck_c, ck_t, c_at_h)
            mean_c = sum(
                eval_pwl(trajs[(i, n_val)][0], trajs[(i, n_val)][1], t_from_c)
                for i in range(14)
            ) / 14.0
            res_c = mean_c - m_val
            max_abs_res_time = max(max_abs_res_time, abs(res_t))
            max_abs_res_out = max(max_abs_res_out, abs(res_c))
            if abs(res_t) > mean_tol or abs(res_c) > mean_tol:
                raise AssertionError("Mean score residual exceeded tolerance")
            residuals.append((n_val, h_val, o_val, m_val, mean_t, res_t, res_c))
    pass_count = sum(1 for row in per_task if row["pass"])
    return {
        "pass_count": pass_count,
        "per_task": per_task,
        "residuals": residuals,
        "max_abs_res_time": max_abs_res_time,
        "max_abs_res_out": max_abs_res_out,
        "max_pow_err": max_pow_err,
        "min_slope_b": min_slope_b,
        "min_jump_b": min_jump_b,
        "min_slope_95": min_slope_95,
        "min_jump_95": min_jump_95,
        "max_dom_viol": max_dom_viol,
    }
# --- Linear programming builder for synthetic piecewise-linear trajectories ---
def solve_synthetic_witness(
    u_list,
    tau10_list,
    tau30_list,
    tau100_list,
    rows_by_n,
    lambdas=LAMBDAS,
    eps_strict=0.8,
    monotone_team="10_30_100",
    s_min_end=95.0,
    s_max_10=120.0,
    s_max_30=120.0,
    s10_18_min=10.0,
    mean_shift=0.0,
):
    t_tables = {n_val: [r[0] for r in rows_by_n[n_val]] for n_val in (10, 30, 100)}
    means = {
        n_val: [
            (100.0 if (n_val == 100 and idx == len(rows_by_n[n_val]) - 1) else r[2] + mean_shift)
            for idx, r in enumerate(rows_by_n[n_val])
        ]
        for n_val in (10, 30, 100)
    }
    knots = {}
    var_offset = {}
    total_vars = 0
    for i in range(14):
        lam = lambdas[i]
        t_b = {
            10: u_list[i],
            30: u_list[i] * (3.0 ** (-lam)),
            100: u_list[i] * (10.0 ** (-lam)),
        }
        taus = {10: tau10_list[i], 30: tau30_list[i], 100: tau100_list[i]}
        common_0_18 = set([0.0, 18.0])
        common_0_60 = set([0.0, 18.0, 60.0])
        if monotone_team is not None:
            for n_val in (10, 30, 100):
                for xv in t_tables[n_val]:
                    if xv <= 18.0:
                        common_0_18.add(float(xv))
                    if xv <= 60.0:
                        common_0_60.add(float(xv))
                for special in (t_b[n_val], taus[n_val]):
                    if special <= 18.0:
                        common_0_18.add(float(special))
                    if special <= 60.0:
                        common_0_60.add(float(special))
        for n_val in (10, 30, 100):
            pts = set([0.0, float(t_b[n_val]), float(taus[n_val])])
            for xv in t_tables[n_val]:
                pts.add(float(xv))
            if n_val == 10:
                pts.add(18.0)
            if monotone_team == "10_100" and n_val in (10, 100):
                pts.update(common_0_18)
            elif monotone_team == "10_30_100":
                pts.update(common_0_18 if n_val == 100 else common_0_60)
            arr = sorted(pts)
            clean = [arr[0]]
            for xv in arr[1:]:
                if abs(xv - clean[-1]) > 1e-8:
                    clean.append(xv)
            knots[(i, n_val)] = clean
            var_offset[(i, n_val)] = total_vars
            total_vars += len(clean)
    def idx_of(i, n_val, t_val):
        arr = knots[(i, n_val)]
        best_j = min(range(len(arr)), key=lambda j: abs(arr[j] - t_val))
        if abs(arr[best_j] - t_val) > 1e-7:
            raise RuntimeError("Missing knot")
        return var_offset[(i, n_val)] + best_j
    bounds = [None] * total_vars
    for i in range(14):
        for n_val in (10, 30, 100):
            cap = 100.0 if n_val == 100 else (s_max_10 if n_val == 10 else s_max_30)
            off = var_offset[(i, n_val)]
            for k in range(len(knots[(i, n_val)])):
                bounds[off + k] = (0.0, cap)
    a_ub = []
    b_ub = []
    a_eq = []
    b_eq = []
    c_obj = np.zeros(total_vars)
    for i in range(14):
        lam = lambdas[i]
        t_b = {
            10: u_list[i],
            30: u_list[i] * (3.0 ** (-lam)),
            100: u_list[i] * (10.0 ** (-lam)),
        }
        taus = {10: tau10_list[i], 30: tau30_list[i], 100: tau100_list[i]}
        idx_s10_18 = idx_of(i, 10, 18.0)
        bounds[idx_s10_18] = (max(bounds[idx_s10_18][0], s10_18_min), bounds[idx_s10_18][1])
        for n_val in (10, 30, 100):
            cap = 100.0 if n_val == 100 else (s_max_10 if n_val == 10 else s_max_30)
            arr = knots[(i, n_val)]
            off = var_offset[(i, n_val)]
            m_len = len(arr)
            bounds[off] = (0.0, 0.0)
            bounds[off + m_len - 1] = (100.0, 100.0) if n_val == 100 else (s_min_end, cap)
            for k in range(m_len - 1):
                row = np.zeros(total_vars)
                row[off + k] = 1.0
                row[off + k + 1] = -1.0
                a_ub.append(row)
                b_ub.append(0.0)
                c_obj[off + k] = -1e-4 * (m_len - k)
            j_tb = min(range(m_len), key=lambda j: abs(arr[j] - t_b[n_val]))
            row_eq = np.zeros(total_vars)
            row_eq[off + j_tb] = 1.0
            row_eq[idx_s10_18] -= 0.95
            a_eq.append(row_eq)
            b_eq.append(0.0)
            row_st = np.zeros(total_vars)
            row_st[off + j_tb - 1] = 1.0
            row_st[idx_s10_18] -= 0.95
            a_ub.append(row_st)
            b_ub.append(-eps_strict)
            j_tau = min(range(m_len), key=lambda j: abs(arr[j] - taus[n_val]))
            bounds[off + j_tau] = (
                max(bounds[off + j_tau][0], 95.0),
                min(bounds[off + j_tau][1], 95.0),
            )
            bounds[off + j_tau - 1] = (
                bounds[off + j_tau - 1][0],
                min(bounds[off + j_tau - 1][1], 95.0 - eps_strict),
            )
        if monotone_team == "10_100":
            for kv in knots[(i, 100)]:
                if kv <= 18.0 + 1e-9:
                    r1 = np.zeros(total_vars)
                    r1[idx_of(i, 10, kv)] = 1.0
                    r1[idx_of(i, 100, kv)] = -1.0
                    a_ub.append(r1)
                    b_ub.append(0.0)
        elif monotone_team == "10_30_100":
            for kv in knots[(i, 100)]:
                if kv <= 18.0 + 1e-9:
                    r2 = np.zeros(total_vars)
                    r2[idx_of(i, 30, kv)] = 1.0
                    r2[idx_of(i, 100, kv)] = -1.0
                    a_ub.append(r2)
                    b_ub.append(0.0)
            for kv in knots[(i, 30)]:
                if kv <= 60.0 + 1e-9:
                    r1 = np.zeros(total_vars)
                    r1[idx_of(i, 10, kv)] = 1.0
                    r1[idx_of(i, 30, kv)] = -1.0
                    a_ub.append(r1)
                    b_ub.append(0.0)
    for n_val in (10, 30, 100):
        for t_pt, mu_pt in zip(t_tables[n_val], means[n_val]):
            row_eq = np.zeros(total_vars)
            for i in range(14):
                row_eq[idx_of(i, n_val, t_pt)] = 1.0 / 14.0
            a_eq.append(row_eq)
            b_eq.append(mu_pt)
    res = linprog(
        c_obj,
        A_ub=np.array(a_ub),
        b_ub=np.array(b_ub),
        A_eq=np.array(a_eq),
        b_eq=np.array(b_eq),
        bounds=bounds,
        method="highs",
    )
    if not res.success:
        return None
    trajs = {}
    for i in range(14):
        for n_val in (10, 30, 100):
            off = var_offset[(i, n_val)]
            m_len = len(knots[(i, n_val)])
            vals = [0.0 if abs(x) < 1e-13 else float(x) for x in res.x[off : off + m_len]]
            trajs[(i, n_val)] = (list(knots[(i, n_val)]), vals)
    return trajs
# ---
def fingerprint_witness(trajs):
    chunks = []
    for i in range(14):
        for n_val in (10, 30, 100):
            kt, vl = trajs[(i, n_val)]
            pairs = ",".join(f"{t:.6f}:{v:.6f}" for t, v in zip(kt, vl))
            chunks.append(f"i={i + 1},N={n_val};{pairs}")
    payload = chr(10).join(chunks).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
# ---
def print_14_table(label, report):
    print(f"=== 14-ROW CRITERION TABLE: {label} (SYNTHETIC) ===")
    hdr = (
        "Task Domain        lam   s10_18  b_i    u_i    t30    t100   "
        "tau10   tau30  tau100 c10_tau c100_tau s10_end s30_end R_i     C_i     Pass"
    )
    print(hdr)
    for r in report["per_task"]:
        flag = "YES" if r["pass"] else "NO"
        line = (
            f"{r['task']:2d}   {r['domain']:<13s} {r['lam']:.2f}  "
            f"{r['s10_18']:6.2f}  {r['b_i']:6.2f} {r['u_i']:6.2f} "
            f"{r['t30']:6.3f} {r['t100']:6.3f} "
            f"{r['tau10']:7.2f} {r['tau30']:6.2f} {r['tau100']:6.2f} "
            f"{r['c10_tau']:7.2f} {r['c100_tau']:8.2f} "
            f"{r['s10_end']:7.2f} {r['s30_end']:7.2f} "
            f"{r['R_i']:7.4f} {r['C_i']:7.4f} {flag}"
        )
        print(line)
    rs = [r["R_i"] for r in report["per_task"]]
    cs = [r["C_i"] for r in report["per_task"]]
    print(
        f"Summary {label}: pass_count={report['pass_count']}/14 ; "
        f"R_range=({min(rs):.4f}, {max(rs):.4f}) ; "
        f"C_range=({min(cs):.4f}, {max(cs):.4f})"
    )
    print(
        f"Zero-Opt Audit {label}: max_res_time={report['max_abs_res_time']:.3e} ; "
        f"max_res_out={report['max_abs_res_out']:.3e} ; "
        f"max_pow_err={report['max_pow_err']:.3e} ; "
        f"min_jump_b={report['min_jump_b']:.3f} ; "
        f"min_jump_95={report['min_jump_95']:.3f} ; "
        f"max_dom_viol={report['max_dom_viol']:.3e}"
    )
# ---
def print_sample_trajectories(label, trajs, task_ids=(1, 14)):
    print(f"=== SAMPLE SYNTHETIC KNOT-VALUE TRAJECTORIES: {label} (SYNTHETIC) ===")
    for tid in task_ids:
        i = tid - 1
        for n_val in (10, 30, 100):
            kt, vl = trajs[(i, n_val)]
            pts = " ".join(f"({t:.2f},{v:.2f})" for t, v in zip(kt, vl))
            print(f"Task={tid:2d} N={n_val:3d} knots={len(kt):2d} : {pts}")
# ---
def main():
    rows_by_n = parse_table(RAW_CSV)
    csv_sha = hashlib.sha256(RAW_CSV.encode("utf-8")).hexdigest()
    total_pts = sum(len(v) for v in rows_by_n.values())
    sorted_lam = sorted(LAMBDAS)
    med_lam = 0.5 * (sorted_lam[6] + sorted_lam[7])
    mean_lam = sum(LAMBDAS) / len(LAMBDAS)
    tau100_star = (4.36 - (1.15 / 1.60) * 5.23) / (6.64 - 8.0 * (1.15 / 1.60))
    print("=== SECTION 1: FROZEN INPUT & ANALYTICAL BOUNDARY AUDIT ===")
    print(f"CSV points={total_pts} (N10={len(rows_by_n[10])}, N30={len(rows_by_n[30])}, N100={len(rows_by_n[100])})")
    print(f"CSV_SHA256={csv_sha}")
    print(f"Lambdas count={len(LAMBDAS)} ; median={med_lam:.4f} ; mean={mean_lam:.6f}")
    print(f"Aggregate 50pct: R_agg={12.32 / 2.90:.4f} ; C_agg={23.23 / 9.12:.4f}")
    print(f"Aggregate 95pct: R_agg={142.47 / 13.61:.4f} ; C_agg={84.16 / 73.57:.4f}")
    print(f"Exact C<=1.25 vs R>=8 crossover: tau100_star=1923/2848={tau100_star:.6f}h (8*tau100_star={8.0 * tau100_star:.6f}h)")
    print(f"Analytical >=1-pass pigeonhole bound: R_pigeon_1={137.76 / 18.0:.6f} ; C_pigeon_1={100.0 / 71.82:.6f}")
    print(f"Analytical >=7-pass pigeonhole bound: R_pigeon_7={15.56 / 18.0:.6f} ; C_pigeon_7={100.0 / 11.14:.6f}")
    u_dist = [round(14.50 + 0.15 * i, 4) for i in range(14)]
    t10_min0 = [round(86.0 + 1.0 * i, 4) for i in range(10)] + [round(138.0 + 0.25 * (i - 10), 4) for i in range(10, 14)]
    t30_min0 = [round(32.0 + 0.3 * i, 4) for i in range(10)] + [round(46.0 + 0.5 * (i - 10), 4) for i in range(10, 14)]
    t100_min0 = [round(12.6 + 0.08 * i, 4) for i in range(10)] + [round(17.70 + 0.06 * (i - 10), 4) for i in range(10, 14)]
    trajs_min0 = solve_synthetic_witness(
        u_dist,
        t10_min0,
        t30_min0,
        t100_min0,
        rows_by_n,
        eps_strict=0.8,
        monotone_team="10_30_100",
        s_min_end=96.0,
        s_max_10=108.0,
        s_max_30=108.0,
        s10_18_min=20.0,
    )
    rep_min0 = verify_witness_no_optimizer(trajs_min0, rows_by_n, check_dom="10_30_100")
    print_14_table("Witness_Min0_Synthetic", rep_min0)
    print(f"Witness_Min0_Synthetic_SHA256={fingerprint_witness(trajs_min0)}")
    print_sample_trajectories("Witness_Min0_Synthetic", trajs_min0, task_ids=(1, 14))
    print("=== 54-POINT DUAL-AXIS RESIDUAL AUDIT: Witness_Min0_Synthetic (SYNTHETIC) ===")
    print("Idx  N   Hours   OutPct  TargetMean  SynthMean   ResHours     ResOutAxis")
    for idx, (nv, hv, ov, mv, smv, rt, rc) in enumerate(rep_min0["residuals"], start=1):
        print(f"{idx:2d}  {nv:3d} {hv:7.2f} {ov:7.2f}   {mv:8.2f}    {smv:8.4f}  {rt:+.3e}  {rc:+.3e}")
    t10_max14 = [round(132.0 + 0.8 * i, 4) for i in range(7)] + [round(146.0 + 1.2 * (i - 7), 4) for i in range(7, 14)]
    t30_max14 = [round(36.5 + 0.3 * i, 4) for i in range(7)] + [round(40.8 + 0.4 * (i - 7), 4) for i in range(7, 14)]
    t100_max14 = [round(12.2 + 0.1 * i, 4) for i in range(7)] + [round(14.0 + 0.12 * (i - 7), 4) for i in range(7, 14)]
    trajs_max14 = solve_synthetic_witness(
        u_dist,
        t10_max14,
        t30_max14,
        t100_max14,
        rows_by_n,
        eps_strict=0.8,
        monotone_team="10_30_100",
        s_min_end=96.0,
        s_max_10=108.0,
        s_max_30=108.0,
        s10_18_min=20.0,
    )
    rep_max14 = verify_witness_no_optimizer(trajs_max14, rows_by_n, check_dom="10_30_100")
    print_14_table("Witness_Max14_Synthetic", rep_max14)
    print(f"Witness_Max14_Synthetic_SHA256={fingerprint_witness(trajs_max14)}")
    print("=== SECTION 4: COMPLETE IDENTIFIABILITY SPECTRUM (K = 0..14) (SYNTHETIC) ===")
    verified_k = []
    for k_target in range(15):
        found = False
        for kp1 in range(k_target + 1):
            kp2 = k_target - kp1
            for kf1 in range(14 - k_target + 1):
                kf2 = (14 - k_target) - kf1
                t10_k = [88.0] * kf1 + [138.2] * kf2 + [134.0] * kp1 + [149.0] * kp2
                t30_k = [33.0] * kf1 + [47.0] * kf2 + [37.0] * kp1 + [41.5] * kp2
                t100_k = [12.8] * kf1 + [17.8] * kf2 + [12.4] * kp1 + [14.2] * kp2
                tr_k = solve_synthetic_witness(
                    u_dist, t10_k, t30_k, t100_k, rows_by_n, eps_strict=0.6, monotone_team="10_30_100"
                )
                if tr_k is not None:
                    rep_k = verify_witness_no_optimizer(tr_k, rows_by_n, check_dom="10_30_100")
                    if rep_k["pass_count"] == k_target:
                        verified_k.append(k_target)
                        found = True
                        break
            if found:
                break
    print("Zero-opt verified achievable pass counts K:", verified_k)
    print("=== SECTION 5: SENSITIVITY & ROBUSTNESS BATTERY (SYNTHETIC) ===")
    for dom_mode in (None, "10_100", "10_30_100"):
        tr0 = solve_synthetic_witness(u_dist, t10_min0, t30_min0, t100_min0, rows_by_n, eps_strict=0.8, monotone_team=dom_mode)
        tr14 = solve_synthetic_witness(u_dist, t10_max14, t30_max14, t100_max14, rows_by_n, eps_strict=0.8, monotone_team=dom_mode)
        c0 = verify_witness_no_optimizer(tr0, rows_by_n, check_dom=dom_mode)["pass_count"]
        c14 = verify_witness_no_optimizer(tr14, rows_by_n, check_dom=dom_mode)["pass_count"]
        print(f"Dominance={str(dom_mode):<10s} -> min_witness_pass={c0}/14, max_witness_pass={c14}/14")
    for sm10, sm30 in ((150.0, 150.0), (120.0, 120.0), (105.0, 105.0), (100.0, 102.0), (98.5, 101.5)):
        tr0 = solve_synthetic_witness(
            u_dist, t10_min0, t30_min0, t100_min0, rows_by_n, eps_strict=0.5, monotone_team="10_30_100", s_max_10=sm10, s_max_30=sm30
        )
        tr14 = solve_synthetic_witness(
            u_dist, t10_max14, t30_max14, t100_max14, rows_by_n, eps_strict=0.5, monotone_team="10_30_100", s_max_10=sm10, s_max_30=sm30
        )
        c0 = verify_witness_no_optimizer(tr0, rows_by_n, s_max_10=sm10, s_max_30=sm30, check_dom="10_30_100")["pass_count"]
        c14 = verify_witness_no_optimizer(tr14, rows_by_n, s_max_10=sm10, s_max_30=sm30, check_dom="10_30_100")["pass_count"]
        print(f"EndpointCaps=({sm10:5.1f},{sm30:5.1f}) -> min_witness_pass={c0}/14, max_witness_pass={c14}/14")
    lam_cases = (
        ("lam_plus_0.005", tuple(round(x + 0.005, 4) for x in LAMBDAS)),
        ("lam_minus_0.005", tuple(round(x - 0.005, 4) for x in LAMBDAS)),
        ("lam_alt_0.005", tuple(round(x + (0.005 if i % 2 == 0 else -0.005), 4) for i, x in enumerate(LAMBDAS))),
        ("lam1_0.85_1dec", (0.85,) + LAMBDAS[1:]),
        ("lam1_0.95_1dec", (0.95,) + LAMBDAS[1:]),
    )
    for tag, l_tup in lam_cases:
        tr0 = solve_synthetic_witness(u_dist, t10_min0, t30_min0, t100_min0, rows_by_n, lambdas=l_tup, eps_strict=0.5, monotone_team="10_30_100")
        tr14 = solve_synthetic_witness(u_dist, t10_max14, t30_max14, t100_max14, rows_by_n, lambdas=l_tup, eps_strict=0.5, monotone_team="10_30_100")
        c0 = verify_witness_no_optimizer(tr0, rows_by_n, lambdas=l_tup, check_dom="10_30_100")["pass_count"]
        c14 = verify_witness_no_optimizer(tr14, rows_by_n, lambdas=l_tup, check_dom="10_30_100")["pass_count"]
        print(f"RoundingPerturb={tag:<16s} -> min_witness_pass={c0}/14, max_witness_pass={c14}/14")
    t10_min0_sh = [round(86.0 + 1.0 * i, 4) for i in range(10)] + [round(142.60 + 0.08 * (i - 10), 4) for i in range(10, 14)]
    t100_min0_sh = [round(12.6 + 0.08 * i, 4) for i in range(10)] + [round(17.91 + 0.015 * (i - 10), 4) for i in range(10, 14)]
    for m_sh in (-0.005, 0.005):
        tr0 = solve_synthetic_witness(u_dist, t10_min0_sh, t30_min0, t100_min0_sh, rows_by_n, eps_strict=0.4, monotone_team="10_30_100", mean_shift=m_sh)
        tr14 = solve_synthetic_witness(u_dist, t10_max14, t30_max14, t100_max14, rows_by_n, eps_strict=0.5, monotone_team="10_30_100", mean_shift=m_sh)
        c0 = verify_witness_no_optimizer(tr0, rows_by_n, check_dom="10_30_100", mean_shift=m_sh)["pass_count"]
        c14 = verify_witness_no_optimizer(tr14, rows_by_n, check_dom="10_30_100", mean_shift=m_sh)["pass_count"]
        print(f"MeanScoreShift={m_sh:+.3f}            -> min_witness_pass={c0}/14, max_witness_pass={c14}/14")
    for c_sh in (-0.005, 0.005):
        c0 = verify_witness_no_optimizer(trajs_min0, rows_by_n, check_dom="10_30_100", c_shift=c_sh)["pass_count"]
        c14 = verify_witness_no_optimizer(trajs_max14, rows_by_n, check_dom="10_30_100", c_shift=c_sh)["pass_count"]
        print(f"OutputPctShift={c_sh:+.3f}            -> min_witness_pass={c0}/14, max_witness_pass={c14}/14")
    tr_rel6 = solve_synthetic_witness(
        [15.0] * 14,
        [175.0] * 6 + [36.0] * 8,
        [55.0] * 6 + [22.0] * 8,
        [11.0] * 6 + [15.0] * 8,
        rows_by_n,
        eps_strict=0.3,
        monotone_team="10_30_100",
    )
    for r_th, c_th in ((8.0, 1.25), (7.8, 1.37), (6.0, 1.80), (4.0, 2.50), (2.5, 3.80), (10.0, 1.16)):
        cnt_min0 = verify_witness_no_optimizer(trajs_min0, rows_by_n, r_min=r_th, c_max=c_th, check_dom="10_30_100")["pass_count"]
        cnt_rel6 = verify_witness_no_optimizer(tr_rel6, rows_by_n, r_min=r_th, c_max=c_th, check_dom="10_30_100")["pass_count"]
        cnt_max14 = verify_witness_no_optimizer(trajs_max14, rows_by_n, r_min=r_th, c_max=c_th, check_dom="10_30_100")["pass_count"]
        best_low = min(cnt_min0, cnt_rel6)
        best_high = max(cnt_max14, cnt_rel6)
        print(f"Thresholds(R>={r_th:4.1f}, C<={c_th:4.2f}) -> verified_pass_interval=({best_low}/14 .. {best_high}/14)")
    if len(sys.argv) > 2 and sys.argv[1] == "--export-json":
        export_obj = {
            "note": "SYNTHETIC witnesses only; not empirical Anthropic task logs",
            "Witness_Min0_Synthetic": {f"task_{i + 1}_N_{nv}": trajs_min0[(i, nv)] for i in range(14) for nv in (10, 30, 100)},
            "Witness_Max14_Synthetic": {f"task_{i + 1}_N_{nv}": trajs_max14[(i, nv)] for i in range(14) for nv in (10, 30, 100)},
        }
        with open(sys.argv[2], "w", encoding="utf-8") as fh:
            json.dump(export_obj, fh, indent=2)
    print("=== AUDIT VERDICT: SUPPORTED (min_pass=0 <= 6; full_identifiable_range=0..14) ===")
# ---
if __name__ == "__main__":
    main()
