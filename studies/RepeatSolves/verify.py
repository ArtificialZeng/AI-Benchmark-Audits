import datetime
import hashlib
import itertools
import math
from collections import defaultdict
from pathlib import Path
try:
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False
EXPECTED_BYTES = 2192
EXPECTED_SHA256 = "456c54cf011c27a6b3713a32fbf889627d08d8c97bc62691c512e7a8d89cac01"
LEADER_ID = 6
OPEN_IDS = [0, 2, 7, 9]
OFFICIAL_RATES = {
    0: (55.0, 1.53, 73.0),
    1: (78.0, 0.58, 84.0),
    2: (48.7, 1.20, 73.0),
    3: (78.3, 2.33, 84.0),
    4: (72.7, 1.20, 81.0),
    5: (79.3, 0.88, 83.0),
    6: (82.7, 0.33, 87.0),
    7: (43.8, 1.17, 64.0),
    8: (68.3, 0.67, 82.0),
    9: (29.7, 2.40, 49.0),
}
def load_and_verify_input(filepath):
    raw = filepath.read_bytes()
    n_bytes = len(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if n_bytes != EXPECTED_BYTES or digest != EXPECTED_SHA256:
        raise ValueError(f"Input digest mismatch: bytes={n_bytes}, sha256={digest}")
    lines = raw.decode("ascii").split("\n")
    if lines[-1] != "" or any(l != l.strip() or "  " in l for l in lines[:-1]):
        raise ValueError("Input format violation: single-space ASCII with single trailing LF required")
    lines = lines[:-1]
    models = {}
    for idx in range(10):
        parts = lines[idx].split(" ", 2)
        models[int(parts[1])] = parts[2]
    bounds = [int(x) for x in lines[10].split(" ")[1:]]
    header = lines[11].split(" ")
    if len(header) != 23:
        raise ValueError("Unexpected header column count")
    rows = []
    for line in lines[12:]:
        parts = line.split(" ")
        rows.append((int(parts[0]), parts[1], int(parts[2]), [int(x) for x in parts[3:]]))
    return n_bytes, digest, models, bounds, rows
def h_count_range(s_val, p_val, tau):
    if tau == 1:
        return p_val, p_val
    if tau == 2:
        return (s_val - p_val + 1) // 2, min(s_val - p_val, p_val)
    if tau == 3:
        return max(0, s_val - 2 * p_val), (s_val - p_val) // 2
    raise ValueError("Invalid threshold tau")
def enumerate_valid_h_counts(n_tasks, s_val, p_val, tau):
    h_set = set()
    for n3 in range(0, p_val + 1):
        rem = s_val - p_val - 2 * n3
        if 0 <= rem <= p_val - n3:
            n2 = rem
            n1 = p_val - n2 - n3
            n0 = n_tasks - p_val
            if n0 >= 0 and n1 >= 0:
                if tau == 1:
                    h_set.add(n1 + n2 + n3)
                elif tau == 2:
                    h_set.add(n2 + n3)
                else:
                    h_set.add(n3)
    return sorted(h_set)
def build_model_vector(n_tasks, s_val, p_val, tau, target_h):
    if not (0 <= p_val <= n_tasks and p_val <= s_val <= 3 * p_val):
        raise ValueError("Infeasible model marginals")
    h_min, h_max = h_count_range(s_val, p_val, tau)
    if not (h_min <= target_h <= h_max):
        raise ValueError("Infeasible target high-success count")
    if tau == 1:
        n3 = max(0, s_val - 2 * p_val)
        n2 = (s_val - p_val) - 2 * n3
        n1 = p_val - n2 - n3
    elif tau == 2:
        n3 = (s_val - p_val) - target_h
        n2 = 2 * target_h - (s_val - p_val)
        n1 = p_val - target_h
    else:
        n3 = target_h
        n2 = (s_val - p_val) - 2 * n3
        n1 = p_val - n2 - n3
    n0 = n_tasks - p_val
    vec = [3] * n3 + [2] * n2 + [1] * n1 + [0] * n0
    if len(vec) != n_tasks or sum(vec) != s_val or sum(1 for v in vec if v > 0) != p_val:
        raise ValueError("Internal vector construction failure")
    if sum(1 for v in vec if v >= tau) != target_h:
        raise ValueError("Internal threshold count failure")
    return vec
def solve_group_closed_form(n_tasks, vals, leader, opponents, tau):
    p_l = vals[2 * leader + 1]
    f_l = n_tasks - p_l
    u_min = max(h_count_range(vals[2 * k], vals[2 * k + 1], tau)[0] for k in opponents)
    u_max = min(n_tasks, sum(h_count_range(vals[2 * k], vals[2 * k + 1], tau)[1] for k in opponents))
    return max(0, u_min - p_l), min(f_l, u_max)
def solve_group_exact_dp(n_tasks, vals, leader, opponents, tau):
    p_l = vals[2 * leader + 1]
    f_l = n_tasks - p_l
    states = {(0, 0)}
    for k in opponents:
        h_vals = enumerate_valid_h_counts(n_tasks, vals[2 * k], vals[2 * k + 1], tau)
        next_states = set()
        for a_cur, b_cur in states:
            cap_a0 = p_l - a_cur
            cap_b0 = f_l - b_cur
            for h_val in h_vals:
                x2_lo = max(0, h_val - a_cur - b_cur - cap_b0)
                x2_hi = min(cap_a0, h_val)
                for x2 in range(x2_lo, x2_hi + 1):
                    rem = h_val - x2
                    x4_lo = max(0, rem - a_cur - b_cur)
                    x4_hi = min(cap_b0, rem)
                    for x4 in range(x4_lo, x4_hi + 1):
                        next_states.add((a_cur + x2, b_cur + x4))
        states = next_states
    b_vals = [b for _, b in states]
    return min(b_vals), max(b_vals)
def solve_group_bruteforce_small(n_tasks, vals, leader, opponents, tau):
    if n_tasks > 4:
        return None
    def all_tuples(s_val, p_val):
        out = []
        for tup in itertools.product((0, 1, 2, 3), repeat=n_tasks):
            if sum(tup) == s_val and sum(1 for v in tup if v > 0) == p_val:
                out.append(tup)
        return out
    l_tup = all_tuples(vals[2 * leader], vals[2 * leader + 1])[0]
    opp_masks = []
    for k in opponents:
        masks = set()
        for tup in all_tuples(vals[2 * k], vals[2 * k + 1]):
            masks.add(tuple(1 if v >= tau else 0 for v in tup))
        opp_masks.append(sorted(masks))
    mn, mx = n_tasks + 1, -1
    for combo in itertools.product(*opp_masks):
        cnt = 0
        for t in range(n_tasks):
            if l_tup[t] == 0 and any(combo[j][t] == 1 for j in range(len(opponents))):
                cnt += 1
        if cnt < mn:
            mn = cnt
        if cnt > mx:
            mx = cnt
    return mn, mx
def solve_group_milp_scipy(n_tasks, vals, leader, opponents, tau):
    if not HAS_SCIPY:
        return None
    rel = [leader] + list(opponents)
    m_cnt = len(rel)
    num_x = n_tasks * m_cnt * 3
    num_vars = num_x + n_tasks
    a_rows, b_lo, b_hi = [], [], []
    def x_id(t_i, m_i, v_i):
        return (t_i * m_cnt + m_i) * 3 + (v_i - 1)
    def z_id(t_i):
        return num_x + t_i
    for t_i in range(n_tasks):
        for m_i in range(m_cnt):
            row = np.zeros(num_vars)
            for v_i in (1, 2, 3):
                row[x_id(t_i, m_i, v_i)] = 1.0
            a_rows.append(row)
            b_lo.append(-np.inf)
            b_hi.append(1.0)
    for m_i, m_code in enumerate(rel):
        row_s = np.zeros(num_vars)
        row_p = np.zeros(num_vars)
        for t_i in range(n_tasks):
            for v_i in (1, 2, 3):
                row_s[x_id(t_i, m_i, v_i)] = float(v_i)
                row_p[x_id(t_i, m_i, v_i)] = 1.0
        a_rows.append(row_s)
        b_lo.append(vals[2 * m_code])
        b_hi.append(vals[2 * m_code])
        a_rows.append(row_p)
        b_lo.append(vals[2 * m_code + 1])
        b_hi.append(vals[2 * m_code + 1])
    for t_i in range(n_tasks):
        r1 = np.zeros(num_vars)
        r1[z_id(t_i)] = 1.0
        for v_i in (1, 2, 3):
            r1[x_id(t_i, 0, v_i)] = 1.0
        a_rows.append(r1)
        b_lo.append(-np.inf)
        b_hi.append(1.0)
        r2 = np.zeros(num_vars)
        r2[z_id(t_i)] = 1.0
        for o_i in range(1, m_cnt):
            for v_i in range(tau, 4):
                r2[x_id(t_i, o_i, v_i)] = -1.0
        a_rows.append(r2)
        b_lo.append(-np.inf)
        b_hi.append(0.0)
        for o_i in range(1, m_cnt):
            r3 = np.zeros(num_vars)
            r3[z_id(t_i)] = -1.0
            for v_i in (1, 2, 3):
                r3[x_id(t_i, 0, v_i)] = -1.0
            for v_i in range(tau, 4):
                r3[x_id(t_i, o_i, v_i)] = 1.0
            a_rows.append(r3)
            b_lo.append(-np.inf)
            b_hi.append(0.0)
    cons = LinearConstraint(np.array(a_rows), b_lo, b_hi)
    bnds = Bounds(np.zeros(num_vars), np.ones(num_vars))
    integ = np.ones(num_vars)
    c_min = np.zeros(num_vars)
    c_min[num_x:] = 1.0
    c_max = np.zeros(num_vars)
    c_max[num_x:] = -1.0
    res_lo = milp(c=c_min, integrality=integ, bounds=bnds, constraints=cons)
    res_hi = milp(c=c_max, integrality=integ, bounds=bnds, constraints=cons)
    return int(round(res_lo.fun)), int(round(-res_hi.fun))
def construct_extremal_group_10models(n_tasks, vals, leader, opponents, tau, mode):
    cols = {}
    s_l, p_l = vals[2 * leader], vals[2 * leader + 1]
    cols[leader] = build_model_vector(n_tasks, s_l, p_l, tau, h_count_range(s_l, p_l, tau)[0])
    if mode == "min":
        for k in opponents:
            s_k, p_k = vals[2 * k], vals[2 * k + 1]
            cols[k] = build_model_vector(n_tasks, s_k, p_k, tau, h_count_range(s_k, p_k, tau)[0])
    elif mode == "max":
        cursor = p_l
        f_l = n_tasks - p_l
        for k in opponents:
            s_k, p_k = vals[2 * k], vals[2 * k + 1]
            h_hi = h_count_range(s_k, p_k, tau)[1]
            vec_k = build_model_vector(n_tasks, s_k, p_k, tau, h_hi)
            high_part = vec_k[:h_hi]
            low_part = vec_k[h_hi:]
            assigned = [None] * n_tasks
            for j, val in enumerate(high_part):
                if f_l > 0 and j < f_l:
                    slot = p_l + ((cursor - p_l + j) % f_l)
                else:
                    slot = j - f_l if f_l > 0 else j
                assigned[slot] = val
            if f_l > 0:
                cursor = p_l + ((cursor - p_l + min(h_hi, f_l)) % f_l)
            low_iter = iter(low_part)
            for slot in range(n_tasks):
                if assigned[slot] is None:
                    assigned[slot] = next(low_iter)
            cols[k] = assigned
    else:
        raise ValueError("mode must be min or max")
    for m in range(10):
        if m not in cols:
            s_m, p_m = vals[2 * m], vals[2 * m + 1]
            cols[m] = build_model_vector(n_tasks, s_m, p_m, tau, h_count_range(s_m, p_m, tau)[0])
    return [[cols[m][t] for m in range(10)] for t in range(n_tasks)]
def verify_10model_table(groups, tables_by_group, leader, opponents, tau):
    total_tasks = 0
    total_comp = 0
    checked_marginals = 0
    for (key, n_tasks, vals), table in zip(groups, tables_by_group):
        if len(table) != n_tasks:
            raise ValueError(f"Row count mismatch in group {key}")
        total_tasks += n_tasks
        for m in range(10):
            s_calc = sum(table[t][m] for t in range(n_tasks))
            p_calc = sum(1 for t in range(n_tasks) if table[t][m] >= 1)
            if any(table[t][m] not in (0, 1, 2, 3) for t in range(n_tasks)):
                raise ValueError(f"Invalid count entry in group {key}, model {m}")
            if s_calc != vals[2 * m] or p_calc != vals[2 * m + 1]:
                raise ValueError(f"Marginal mismatch in group {key}, model {m}")
            checked_marginals += 2
        for t in range(n_tasks):
            if table[t][leader] == 0 and max(table[t][k] for k in opponents) >= tau:
                total_comp += 1
    return total_tasks, checked_marginals, total_comp
def aggregate_rows(rows, granularity):
    agg = defaultdict(lambda: [0, [0] * 20])
    for w_idx, lang, n_tasks, vals in rows:
        if granularity == "global":
            key = ("ALL",)
        elif granularity == "lang":
            key = (lang,)
        elif granularity == "time":
            key = (w_idx,)
        elif granularity == "cross":
            key = (w_idx, lang)
        else:
            raise ValueError("Unknown granularity")
        agg[key][0] += n_tasks
        for j in range(20):
            agg[key][1][j] += vals[j]
    return [(k, agg[k][0], agg[k][1]) for k in sorted(agg.keys())]
def evaluate_granularity(rows, granularity, leader, opponents, tau, check_milp=False):
    groups = aggregate_rows(rows, granularity)
    cf_min, cf_max = 0, 0
    tables_min = []
    tables_max = []
    for key, n_tasks, vals in groups:
        mn1, mx1 = solve_group_closed_form(n_tasks, vals, leader, opponents, tau)
        mn2, mx2 = solve_group_exact_dp(n_tasks, vals, leader, opponents, tau)
        if (mn1, mx1) != (mn2, mx2):
            raise ValueError(f"CF vs ExactDP mismatch on {key}: {(mn1, mx1)} vs {(mn2, mx2)}")
        bf = solve_group_bruteforce_small(n_tasks, vals, leader, opponents, tau)
        if bf is not None and bf != (mn1, mx1):
            raise ValueError(f"Bruteforce mismatch on {key}: {bf} vs {(mn1, mx1)}")
        if check_milp:
            mp = solve_group_milp_scipy(n_tasks, vals, leader, opponents, tau)
            if mp is not None and mp != (mn1, mx1):
                raise ValueError(f"MILP mismatch on {key}: {mp} vs {(mn1, mx1)}")
        cf_min += mn1
        cf_max += mx1
        tables_min.append(construct_extremal_group_10models(n_tasks, vals, leader, opponents, tau, "min"))
        tables_max.append(construct_extremal_group_10models(n_tasks, vals, leader, opponents, tau, "max"))
    t_min_n, m_min_cnt, comp_min = verify_10model_table(groups, tables_min, leader, opponents, tau)
    t_max_n, m_max_cnt, comp_max = verify_10model_table(groups, tables_max, leader, opponents, tau)
    if comp_min != cf_min or comp_max != cf_max or t_min_n != 100 or t_max_n != 100:
        raise ValueError("Constructed witness table failed sharp bound check")
    return cf_min, cf_max, m_min_cnt, groups, tables_min, tables_max
def main():
    in_path = Path(__file__).resolve().parent / "SW01.txt"
    n_bytes, digest, models, bounds, rows = load_and_verify_input(in_path)
    print("=== 1. INPUT DIGEST AND PARTITION AUDIT ===")
    print(f"File: SW01.txt | Bytes: {n_bytes} | SHA256: {digest} | Verified: PASS")
    print(f"Non-empty groups: {len(rows)} / 40 | Total tasks sum(n): {sum(r[2] for r in rows)} | SciPy MILP active: {HAS_SCIPY}")
    lang_totals = defaultdict(int)
    win_totals = defaultdict(int)
    for w_idx, lang, n_tasks, _ in rows:
        lang_totals[lang] += n_tasks
        win_totals[w_idx] += n_tasks
    print("Language partition:", ", ".join(f"{k}={v}" for k, v in sorted(lang_totals.items())))
    for w_idx in range(len(bounds) - 1):
        t0 = datetime.datetime.fromtimestamp(bounds[w_idx] / 1000, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
        t1 = datetime.datetime.fromtimestamp(bounds[w_idx + 1] / 1000, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
        print(f"  Window {w_idx}: {bounds[w_idx]}..{bounds[w_idx + 1]} UTC {t0} to {t1} (n={win_totals[w_idx]})")
    print("=== 2. GLOBAL RATE RECONSTRUCTION AND METRIC FORENSICS ===")
    ranked = []
    for m in range(10):
        tot_s = sum(r[3][2 * m] for r in rows)
        tot_p = sum(r[3][2 * m + 1] for r in rows)
        feas = all(0 <= r[3][2 * m + 1] <= r[2] and r[3][2 * m + 1] <= r[3][2 * m] <= 3 * r[3][2 * m + 1] for r in rows)
        ranked.append((tot_s, tot_p, m, feas))
    for rank_i, (tot_s, tot_p, m, feas) in enumerate(sorted(ranked, reverse=True), 1):
        role = "LEADER" if m == LEADER_ID else ("OPEN" if m in OPEN_IDS else "CLOSED")
        rec_r = round(tot_s / 3.0, 1)
        off_r, off_sem, off_p = OFFICIAL_RATES[m]
        match_flag = "EXACT" if (rec_r == off_r and float(tot_p) == off_p) else f"DIFF_R({rec_r}vs{off_r})"
        print(f"  Rank {rank_i:2d} | ID {m} ({role:6s}) {models[m]:26s} | S={tot_s:3d}/300 ({tot_s/3.0:5.2f}%->{rec_r:4.1f}%) | P={tot_p:2d}/100 ({tot_p:4.1f}%) | Feas={feas} | Web={match_flag}")
    r1, r2, r3 = 100.0 * 43 / 99.0, 42.0, 46.0
    mean_7 = (r1 + r2 + r3) / 3.0
    sem_7 = math.sqrt(((r1 - mean_7) ** 2 + (r2 - mean_7) ** 2 + (r3 - mean_7) ** 2) / 2.0) / math.sqrt(3.0)
    print(f"  Forensic check ID 7: denoms=(99,100,100), s=(43,42,46), sum=131 -> mean={mean_7:.4f}% (43.8%), sem={sem_7:.4f}% (1.17%)")
    print("=== 3. MAIN QUESTION SHARP BOUNDS AND GRANULARITY SENSITIVITY (TAU=2) ===")
    cross_res = None
    for gran in ("global", "lang", "time", "cross"):
        mn, mx, m_cnt, grps, t_min, t_max = evaluate_granularity(rows, gran, LEADER_ID, OPEN_IDS, 2, check_milp=True)
        print(f"  Granularity={gran:6s} ({len(grps):2d} groups) | Sharp Bounds: min={mn:2d}, max={mx:2d} | Verified marginals: {m_cnt}")
        if gran == "cross":
            cross_res = (mn, mx, m_cnt, grps, t_min, t_max)
    mn, mx, m_cnt, grps, t_min, t_max = cross_res
    print("=== 4. ACTIVE 33-GROUP BREAKDOWN (WHERE LEADER ZEROS > 0) ===")
    for key, n_tasks, vals in grps:
        p_l = vals[2 * LEADER_ID + 1]
        if p_l < n_tasks:
            g_mn, g_mx = solve_group_closed_form(n_tasks, vals, LEADER_ID, OPEN_IDS, 2)
            print(f"  Group ({key[0]}, {key[1]:10s}, n={n_tasks}): leader_zeros={n_tasks - p_l}, bounds={g_mn}..{g_mx}")
    small_ge2 = sum(solve_group_closed_form(n, v, LEADER_ID, OPEN_IDS, 2)[0] for _, _, n, v in rows if n >= 2)
    small_ge4 = sum(solve_group_closed_form(n, v, LEADER_ID, OPEN_IDS, 2)[0] for _, _, n, v in rows if n >= 4)
    no_id7_mn, no_id7_mx, _, _, _, _ = evaluate_granularity(rows, "cross", LEADER_ID, [0, 2, 9], 2, check_milp=True)
    pert_open4 = set()
    pert_id7 = set()
    for g_i, (w_i, lg, n_t, v_orig) in enumerate(rows):
        for delta in (-1, 1):
            cand_s = v_orig[14] + delta
            if v_orig[15] <= cand_s <= 3 * v_orig[15]:
                mod_rows = list(rows)
                mod_v = list(v_orig)
                mod_v[14] = cand_s
                mod_rows[g_i] = (w_i, lg, n_t, mod_v)
                pert_open4.add(evaluate_granularity(mod_rows, "cross", LEADER_ID, OPEN_IDS, 2)[:2])
                pert_id7.add(evaluate_granularity(mod_rows, "cross", LEADER_ID, [7], 2)[:2])
    pooled_comp_min = sum(1 for g_tab in t_min for slot in g_tab if slot[LEADER_ID] == 0 and sum(slot[k] for k in OPEN_IDS) >= 2)
    print(f"  Small-group ablation on min=3: keeping n>=2 gives min={small_ge2}; keeping n>=4 gives min={small_ge4}")
    print(f"  Invariance removing ID 7 (Open={{0,2,9}}, tau=2): min={no_id7_mn}, max={no_id7_mx}")
    print(f"  ID 7 single-cell m7_s+-1 perturbation range: Open4={sorted(pert_open4)}, ID7_alone={sorted(pert_id7)}")
    print(f"  No-cross-model-pooling check on TABLE_MIN: single-model count={mn} vs pooled-sum>=2 count={pooled_comp_min}")
    print("=== 5. INDIVIDUAL OPEN MODELS, THRESHOLDS (TAU=1,2,3), AND TOP-2 CLOSED OPPONENTS ===")
    for m in OPEN_IDS:
        b_list = [evaluate_granularity(rows, g, LEADER_ID, [m], 2, check_milp=True)[:2] for g in ("global", "lang", "time", "cross")]
        b_taus = [evaluate_granularity(rows, "cross", LEADER_ID, [m], t, check_milp=True)[:2] for t in (1, 2, 3)]
        print(f"  Open ID {m} ({models[m]:26s}) | tau=2 gran (G/L/T/C): {b_list[0]} / {b_list[1]} / {b_list[2]} / {b_list[3]} | 33g tau=1,2,3: {b_taus[0]}, {b_taus[1]}, {b_taus[2]}")
    for tau in (1, 2, 3):
        b_list = [evaluate_granularity(rows, g, LEADER_ID, OPEN_IDS, tau, check_milp=True)[:2] for g in ("global", "lang", "time", "cross")]
        print(f"  All 4 Open {{0,2,7,9}} tau={tau} | gran (G/L/T/C): {b_list[0]} / {b_list[1]} / {b_list[2]} / {b_list[3]}")
    for label, opps in (("Top2Closed_Rate {5,3}", [5, 3]), ("Top2Closed_Pass3 {3,1}", [3, 1]), ("Top2Closed_CrossLab {5,1}", [5, 1])):
        b_taus = [evaluate_granularity(rows, "cross", LEADER_ID, opps, t, check_milp=True)[:2] for t in (1, 2, 3)]
        b_gran = [evaluate_granularity(rows, g, LEADER_ID, opps, 2, check_milp=True)[:2] for g in ("global", "lang", "time", "cross")]
        print(f"  {label:25s} | tau=2 gran (G/L/T/C): {b_gran[0]} / {b_gran[1]} / {b_gran[2]} / {b_gran[3]} | 33g tau=1,2,3: {b_taus[0]}, {b_taus[1]}, {b_taus[2]}")
    print("=== 6. ANONYMOUS 10-MODEL EXTREMAL WITNESS TABLES (SLOTS AS d0..d9 IN 0..3) ===")
    print("--- WITNESS TABLE_MIN (33 groups, 100 anonymous slots, achieves global MIN = 3) ---")
    for (key, n_tasks, _), g_tab in zip(grps, t_min):
        slots_str = " ".join("".join(str(x) for x in slot) for slot in g_tab)
        print(f"  G({key[0]},{key[1]}): {slots_str}")
    print("--- WITNESS TABLE_MAX (33 groups, 100 anonymous slots, achieves global MAX = 12) ---")
    for (key, n_tasks, _), g_tab in zip(grps, t_max):
        slots_str = " ".join("".join(str(x) for x in slot) for slot in g_tab)
        print(f"  G({key[0]},{key[1]}): {slots_str}")
if __name__ == "__main__":
    main()
