#!/usr/bin/env python3
"""
AT02 Statistical Disclosure Sufficiency Audit (Offline Pure-Python Verifier).
NOTICE: ALL RECONSTRUCTED TRAJECTORIES ARE SYNTHETIC AUDIT WITNESSES.
They demonstrate non-identifiability under aggregate + small-team disclosures
and CANNOT be used to infer which tasks passed in the original experiment.
Dependencies: Python 3 standard library only (base64, sys, zlib). Zero optimizer.
"""
import base64
import sys
import zlib

PUBLIC_LAMBDAS = [
    0.90, 0.87, 0.91, 0.85, 0.76, 0.65, 0.85,
    0.61, 0.64, 0.47, 0.69, 0.59, 0.51, 0.38,
]

PUBLIC_CSV_ROWS = [
    (10, 3.0, 2.6, 24.31), (10, 3.92, 3.34, 29.11), (10, 5.23, 4.36, 34.63),
    (10, 6.83, 5.51, 39.5), (10, 8.93, 6.91, 44.09), (10, 11.66, 8.7, 48.98),
    (10, 12.32, 9.12, 50.0), (10, 15.56, 11.14, 54.22), (10, 20.33, 14.03, 59.56),
    (10, 26.56, 17.7, 64.72), (10, 34.71, 22.42, 69.92), (10, 46.29, 28.96, 75.51),
    (10, 60.49, 36.59, 80.72), (10, 79.04, 46.08, 85.82), (10, 103.28, 57.49, 90.15),
    (10, 137.76, 71.82, 94.58), (10, 142.47, 73.57, 95.0), (10, 180.0, 85.03, 98.04),
    (30, 3.0, 7.69, 37.55), (30, 3.65, 9.13, 41.8), (30, 4.5, 10.99, 46.68),
    (30, 5.17, 12.41, 50.0), (30, 5.48, 13.06, 51.49), (30, 6.66, 15.53, 56.13),
    (30, 8.1, 18.49, 60.73), (30, 10.0, 22.25, 65.85), (30, 12.17, 26.38, 70.76),
    (30, 14.8, 31.26, 74.88), (30, 17.99, 37.13, 78.82), (30, 22.22, 44.38, 83.72),
    (30, 27.02, 52.39, 87.69), (30, 32.86, 61.58, 91.67), (30, 39.44, 71.3, 95.0),
    (30, 39.96, 72.05, 95.22), (30, 49.34, 84.35, 98.82), (30, 60.0, 95.24, 101.27),
    (100, 2.0, 16.6, 38.28), (100, 2.31, 18.88, 43.02), (100, 2.69, 21.72, 47.75),
    (100, 2.9, 23.23, 50.0), (100, 3.11, 24.71, 52.12), (100, 3.59, 28.09, 56.9),
    (100, 4.14, 31.91, 61.91), (100, 4.84, 36.34, 66.61), (100, 5.58, 41.06, 71.2),
    (100, 6.45, 46.32, 75.48), (100, 7.44, 52.19, 79.76), (100, 8.69, 59.27, 84.23),
    (100, 10.03, 66.62, 88.13), (100, 11.57, 74.44, 91.39), (100, 13.36, 83.0, 94.58),
    (100, 13.61, 84.16, 95.0), (100, 15.59, 92.5, 97.79), (100, 18.0, 100.0, 100.0),
]

SYNTH_U = [15.43, 15.52, 15.3, 15.69, 15.98, 16.47, 15.94, 16.43, 16.51, 17.05, 16.08, 16.69, 16.61, 17.0]
SYNTH_TAU10 = [70.76, 77.55, 63.99, 84.31, 97.84, 111.37, 91.08, 124.93, 118.16, 145.23, 104.61, 131.7, 138.46, 151.99]
SYNTH_TAU30 = [23.88, 26.27, 21.5, 28.65, 33.42, 38.19, 31.04, 42.96, 40.58, 50.12, 35.81, 45.35, 47.73, 52.5]
SYNTH_TAU100_A = [9.29, 10.13, 8.45, 10.99, 12.68, 14.37, 11.83, 16.04, 15.22, 16.57, 13.53, 16.91, 15.87, 17.43]
SYNTH_TAU100_B = [6.61, 7.38, 5.88, 8.02, 9.58, 11.06, 8.83, 12.53, 11.79, 14.91, 10.35, 13.32, 14.17, 15.73]
SYNTH_PAIRS = [(2, 5), (0, 8), (1, 7), (3, 11), (6, 12), (4, 9), (10, 13)]

SYNTH_WITNESS_ZLIB_B64 = (
    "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"
    "qFkWuwjJ8lXhkqwfoCzqHkeVBdyGyFz1NWbp0GYlCZDnUpIE1UiuXx0ogqTeFR544A2mSQfu0Dz0rPr6YX8eZ1F7m38z"
    "v7WYHemF8UXe3AdsUePngK30S1VAuuwLTRQe7Ffkd7hoWG4oolPPtFXq1TMdwmPGAAmadDyVSdMcWldrpq+GyzRH7mzk"
    "BjVWeoPxj0qGeov4RGAN5jSH8V7JAYKyXIk25UnJWurEVACJGVAngJ2iOaEVksWCiyBVzdEbNjZSi1J8HEOoz3QIJOGv"
    "Vx6O4S7ogOC5xSkpaxXPKirbNEcp/o+1xh8ilNCri/kLCDFm5dtU9G9gesRoFMsGcYyKk0XJGA1L3VMUG+Gic9BtNJMK"
    "c4K1M5hY4zPWI4zoyj6zu0097yD2iLz97GO7uOwkRZWKy882culTmXx6nqcOtnOeJ1rxnued9zxP6u7ced60IXKI5zn5"
    "seIJ7yBAg0FThRO6PqvfIGgm+vU9mONh33O5nBLV7c2DUODj4yBYc3q5YyghKgrM2E7Hu8M81KmqFqOldQejzOPCfjX9"
    "lC4I+1iCZaxZc2hdEXN3aF0kTahsNSvYop3W8y4XLQtYs3Ul0j+W3qod3xO5LV4uy4KmkGlfaSwuXqF07YqSbZLUZKek"
    "ThYm2cK9pch4ohP0u6oZ/e5yrClEq9QPJ1kDZBcCwZLpyrFpgYGjZ8Jj/QdkTu3piazbXSIGzydpOrMS6gyjr09eFNh+"
    "/bC3muytftjbLZgz2vcczDN8j5G2pxrep5G5Oo4e12xXxxFczfMLkCf7Jx9xuMiVnhP+g8u7ubbgruaZn6FOy5xtn6FO"
    "W2ZbnjpToQvm98ghqZfK+c9pwbjnKHOwOyMJqOtnenPnLPs9Z+kckp+dLLgTk/OemLCv9MTEqq3skvWYmUhzUB7j3bIP"
    "BeO324kYmpZx6TeBiyqtzo1VIyUauNODoNwehTkq0b+r3dAMpqg8un15PN7IiUn7TEya+0EQni5pRRS0j9t19R8hEfkO"
    "aCqFGnJLNFgZG+WImbKxqB/N3UPCw2j4YZmfdLOrakilyVmLSKtbjhLCaloBBpzFsxbDHIAyVWGSqYcHNpZeXrgUEVjv"
    "mBuLyAM9CpYe3ePsgDzK520mPBCliXTnt3IAzSZUhlD/aA1BXxIeUyYMoqfu3iZvNDlUoognHTd0D0W2O4nnHF4qvccc"
    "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"
)
def eval_pwl(t_knots, y_knots, t_val):
    if t_val <= t_knots[0]:
        return y_knots[0]
    if t_val >= t_knots[-1]:
        return y_knots[-1]
    lo = 0
    hi = len(t_knots) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if t_knots[mid] <= t_val:
            lo = mid
        else:
            hi = mid
    dt = t_knots[hi] - t_knots[lo]
    if dt <= 0.0:
        return y_knots[lo]
    return y_knots[lo] + ((t_val - t_knots[lo]) / dt) * (y_knots[hi] - y_knots[lo])


def invert_strict_pwl(x_knots, y_knots, y_target):
    for k in range(len(y_knots) - 1):
        y0 = y_knots[k]
        y1 = y_knots[k + 1]
        if y0 <= y_target <= y1:
            dy = y1 - y0
            if dy == 0.0:
                return x_knots[k]
            return x_knots[k] + (y_target - y0) * (x_knots[k + 1] - x_knots[k]) / dy
    raise ValueError("Target outside range")


def first_arrival_and_exceed(t_knots, y_knots, threshold):
    t_ge = None
    for k in range(len(y_knots) - 1):
        y0 = y_knots[k]
        y1 = y_knots[k + 1]
        if y0 >= threshold:
            t_ge = t_knots[k]
            break
        if y1 >= threshold and y1 > y0:
            t_ge = t_knots[k] + (threshold - y0) * (t_knots[k + 1] - t_knots[k]) / (y1 - y0)
            break
    t_gt = None
    for k in range(len(y_knots) - 1):
        y0 = y_knots[k]
        y1 = y_knots[k + 1]
        if y0 > threshold:
            t_gt = t_knots[k]
            break
        if y1 > threshold:
            if y0 < threshold:
                t_gt = t_knots[k] + (threshold - y0) * (t_knots[k + 1] - t_knots[k]) / (y1 - y0)
            else:
                t_gt = t_knots[k]
            break
    return t_ge, t_gt


def build_public_tables(public_rows):
    by_n = {10: [], 30: [], 100: []}
    for n_val, h_val, c_val, m_val in public_rows:
        by_n[n_val].append((float(h_val), float(c_val), float(m_val)))
    tables = {}
    for n_val in (10, 30, 100):
        rows = by_n[n_val]
        tables[n_val] = (
            [0.0] + [r[0] for r in rows],
            [0.0] + [r[1] for r in rows],
            [0.0] + [r[2] for r in rows],
        )
    return tables


def find_grid_index(grid_list, target):
    best_i = 0
    best_d = abs(grid_list[0] - target)
    for idx, val in enumerate(grid_list):
        d = abs(val - target)
        if d < best_d:
            best_d = d
            best_i = idx
    if best_d > 1e-9:
        raise RuntimeError("Grid point missing")
    return best_i


def decode_sparse_to_grid(spec_str, grid_list):
    ks = []
    vs = []
    for item in spec_str.split(","):
        k_s, v_s = item.split(":")
        ks.append(int(k_s))
        vs.append(float(v_s))
    out = [0.0] * len(grid_list)
    seg = 0
    for idx in range(len(grid_list)):
        while seg + 1 < len(ks) - 1 and idx > ks[seg + 1]:
            seg += 1
        k0 = ks[seg]
        k1 = ks[seg + 1]
        if idx == k0:
            out[idx] = vs[seg]
        elif idx == k1:
            out[idx] = vs[seg + 1]
        else:
            w = (grid_list[idx] - grid_list[k0]) / (grid_list[k1] - grid_list[k0])
            out[idx] = vs[seg] + w * (vs[seg + 1] - vs[seg])
    return out


def unpack_witness_lines():
    raw_bytes = zlib.decompress(base64.b64decode(SYNTH_WITNESS_ZLIB_B64.encode("ascii")))
    lines = raw_bytes.decode("ascii").split("\n")
    if len(lines) != 56:
        raise RuntimeError("Expected 56 sparse synthetic witness lines")
    return lines


def reconstruct_synthetic_dataset():
    w_lines = unpack_witness_lines()
    enc_10 = w_lines[0:14]
    enc_30 = w_lines[14:28]
    enc_100_0 = w_lines[28:42]
    enc_100_p1 = w_lines[42:49]
    enc_100_p2 = w_lines[49:56]
    tables = build_public_tables(PUBLIC_CSV_ROWS)
    t10_obs, _, m10_obs = tables[10]
    t30_obs, _, m30_obs = tables[30]
    t100_obs, _, m100_obs = tables[100]
    tb10 = [SYNTH_U[i] for i in range(14)]
    tb30 = [SYNTH_U[i] * (3.0 ** (-PUBLIC_LAMBDAS[i])) for i in range(14)]
    tb100 = [SYNTH_U[i] * (10.0 ** (-PUBLIC_LAMBDAS[i])) for i in range(14)]
    raw_times = [0.0, 18.0, 60.0, 180.0]
    for seq in (t10_obs, t30_obs, t100_obs, tb10, tb30, tb100, SYNTH_TAU10, SYNTH_TAU30, SYNTH_TAU100_A, SYNTH_TAU100_B):
        raw_times.extend(seq)
    raw_times.sort()
    master = [raw_times[0]]
    for tv in raw_times[1:]:
        if tv - master[-1] > 1e-11:
            master.append(tv)
    g10 = [tv for tv in master if tv <= 180.0 + 1e-9]
    g30 = [tv for tv in master if tv <= 60.0 + 1e-9]
    g100 = [tv for tv in master if tv <= 18.0 + 1e-9]
    k10 = len(g10)
    k30 = len(g30)
    k100 = len(g100)
    idx18 = find_grid_index(g10, 18.0)
    s10 = [decode_sparse_to_grid(enc_10[i], g10) for i in range(14)]
    s30 = [decode_sparse_to_grid(enc_30[i], g30) for i in range(14)]
    s100_0 = [decode_sparse_to_grid(enc_100_0[i], g100) for i in range(14)]
    tgt18 = 14.0 * eval_pwl(t10_obs, m10_obs, 18.0)
    adj18 = (tgt18 - sum(s10[i][idx18] for i in range(14))) / 14.0
    for i in range(14):
        s10[i][idx18] += adj18
    b_vals = [0.95 * s10[i][idx18] for i in range(14)]
    lock10 = [set([0, idx18]) for _ in range(14)]
    lock30 = [set([0]) for _ in range(14)]
    lock100 = [set([0, k100 - 1]) for _ in range(14)]
    for i in range(14):
        kb10 = find_grid_index(g10, tb10[i])
        kt10 = find_grid_index(g10, SYNTH_TAU10[i])
        s10[i][kb10] = b_vals[i]
        s10[i][kt10] = 95.0
        lock10[i].update((kb10, kt10))
        kb30 = find_grid_index(g30, tb30[i])
        kt30 = find_grid_index(g30, SYNTH_TAU30[i])
        s30[i][kb30] = b_vals[i]
        s30[i][kt30] = 95.0
        lock30[i].update((kb30, kt30))
        kb100 = find_grid_index(g100, tb100[i])
        kt100a = find_grid_index(g100, SYNTH_TAU100_A[i])
        s100_0[i][kb100] = b_vals[i]
        s100_0[i][kt100a] = 95.0
        s100_0[i][k100 - 1] = 100.0
        lock100[i].update((kb100, kt100a))
    for k in range(1, k10):
        if k != idx18:
            tgt = 14.0 * eval_pwl(t10_obs, m10_obs, g10[k])
            free = [i for i in range(14) if k not in lock10[i]]
            delta = (tgt - sum(s10[i][k] for i in range(14))) / len(free)
            for i in free:
                s10[i][k] += delta
    for k in range(1, k30):
        tgt = 14.0 * eval_pwl(t30_obs, m30_obs, g30[k])
        free = [i for i in range(14) if k not in lock30[i]]
        delta = (tgt - sum(s30[i][k] for i in range(14))) / len(free)
        for i in free:
            s30[i][k] += delta
    for k in range(1, k100 - 1):
        tgt = 14.0 * eval_pwl(t100_obs, m100_obs, g100[k])
        free = [i for i in range(14) if k not in lock100[i] and s100_0[i][k] < 99.99]
        delta = (tgt - sum(s100_0[i][k] for i in range(14))) / len(free)
        for i in free:
            s100_0[i][k] += delta
    s100_1 = [[0.0] * k100 for _ in range(14)]
    s100_2 = [[0.0] * k100 for _ in range(14)]
    for r, (p, q) in enumerate(SYNTH_PAIRS):
        pair_sum = [s100_0[p][k] + s100_0[q][k] for k in range(k100)]
        p1 = decode_sparse_to_grid(enc_100_p1[r], g100)
        p2 = decode_sparse_to_grid(enc_100_p2[r], g100)
        kb_p = find_grid_index(g100, tb100[p])
        kb_q = find_grid_index(g100, tb100[q])
        ktb_p = find_grid_index(g100, SYNTH_TAU100_B[p])
        ktb_q = find_grid_index(g100, SYNTH_TAU100_B[q])
        kta_q = find_grid_index(g100, SYNTH_TAU100_A[q])
        p1[0] = 0.0
        p1[k100 - 1] = 100.0
        p1[kb_p] = b_vals[p]
        p1[ktb_p] = 95.0
        p1[kb_q] = pair_sum[kb_q] - b_vals[q]
        p1[kta_q] = pair_sum[kta_q] - 95.0
        p2[0] = 0.0
        p2[k100 - 1] = 100.0
        p2[kb_p] = b_vals[p]
        p2[ktb_p] = 95.0
        p2[kb_q] = pair_sum[kb_q] - b_vals[q]
        p2[ktb_q] = pair_sum[ktb_q] - 95.0
        s100_1[p] = p1
        s100_1[q] = [pair_sum[k] - p1[k] for k in range(k100)]
        s100_2[p] = p2
        s100_2[q] = [pair_sum[k] - p2[k] for k in range(k100)]
    return {"g10": g10, "g30": g30, "g100": g100, "s10": s10, "s30": s30, "s100_states": [s100_0, s100_1, s100_2]}


def make_world_from_pair_states(dataset, pair_state_tuple):
    g10 = dataset["g10"]
    g30 = dataset["g30"]
    g100 = dataset["g100"]
    curves10 = [(list(g10), list(dataset["s10"][i])) for i in range(14)]
    curves30 = [(list(g30), list(dataset["s30"][i])) for i in range(14)]
    curves100 = [None] * 14
    for r, (p, q) in enumerate(SYNTH_PAIRS):
        st = pair_state_tuple[r]
        curves100[p] = (list(g100), list(dataset["s100_states"][st][p]))
        curves100[q] = (list(g100), list(dataset["s100_states"][st][q]))
    return {10: curves10, 30: curves30, 100: curves100}


def union_sorted_times(curves_iterable, t_max=None):
    pts = []
    for t_k, _ in curves_iterable:
        for tv in t_k:
            if t_max is None or tv <= t_max + 1e-12:
                pts.append(tv)
    if t_max is not None:
        pts.append(t_max)
    pts.sort()
    out = [pts[0]]
    for tv in pts[1:]:
        if tv - out[-1] > 1e-12:
            out.append(tv)
    return out


def verify_worlds_pure(public_rows, public_lambdas, world_a, world_b, exp_a=0, exp_b=14, tol=1e-5):
    tables = build_public_tables(public_rows)
    end_t = {10: 180.0, 30: 60.0, 100: 18.0}
    min_seg_inc = 1e9
    min_end_margin = 1e9
    max_pt_err_time = 0.0
    max_pt_err_tok = 0.0
    for w_obj in (world_a, world_b):
        for n_val in (10, 30, 100):
            if len(w_obj[n_val]) != 14:
                raise AssertionError("Expected 14 curves")
            for t_k, y_k in w_obj[n_val]:
                if len(t_k) != len(y_k) or len(t_k) < 2:
                    raise AssertionError("Invalid PWL knot structure")
                if abs(t_k[0]) > tol or abs(y_k[0]) > tol or abs(t_k[-1] - end_t[n_val]) > tol:
                    raise AssertionError("Invalid curve endpoints")
                for k in range(len(t_k) - 1):
                    if t_k[k + 1] <= t_k[k] or y_k[k] < -tol:
                        raise AssertionError("Invalid knot ordering or negative score")
                    dy = y_k[k + 1] - y_k[k]
                    if dy < -tol:
                        raise AssertionError("Decreasing progress curve")
                    min_seg_inc = min(min_seg_inc, dy)
                if n_val == 100:
                    if abs(y_k[-1] - 100.0) > tol:
                        raise AssertionError("100-agent endpoint != 100")
                else:
                    if y_k[-1] < 95.0 - tol or y_k[-1] > 120.0 + tol:
                        raise AssertionError("Small-team endpoint outside [95, 120]")
                    min_end_margin = min(min_end_margin, y_k[-1] - 95.0, 120.0 - y_k[-1])
        for n_val, h_val, c_val, m_val in public_rows:
            t_tab, c_tab, _ = tables[n_val]
            mean_t = sum(eval_pwl(tk, yk, h_val) for tk, yk in w_obj[n_val]) / 14.0
            t_from_c = invert_strict_pwl(t_tab, c_tab, c_val)
            mean_c = sum(eval_pwl(tk, yk, t_from_c) for tk, yk in w_obj[n_val]) / 14.0
            err_t = abs(mean_t - m_val)
            err_c = abs(mean_c - m_val)
            max_pt_err_time = max(max_pt_err_time, err_t)
            max_pt_err_tok = max(max_pt_err_tok, err_c)
            if err_t > tol or err_c > tol:
                raise AssertionError("54-point dual-axis mismatch")
    all_curves = world_a[10] + world_a[30] + world_a[100] + world_b[10] + world_b[30] + world_b[100]
    u_180 = union_sorted_times(world_a[10] + world_b[10], 180.0)
    u_60 = union_sorted_times(all_curves, 60.0)
    u_18 = union_sorted_times(all_curves, 18.0)
    max_small_diff = 0.0
    for i in range(14):
        for tv in u_180:
            max_small_diff = max(max_small_diff, abs(eval_pwl(*world_a[10][i], tv) - eval_pwl(*world_b[10][i], tv)))
        for tv in u_60:
            max_small_diff = max(max_small_diff, abs(eval_pwl(*world_a[30][i], tv) - eval_pwl(*world_b[30][i], tv)))
    if max_small_diff > tol:
        raise AssertionError("Small-team mismatch between A and B")
    check_18 = sorted(u_18 + [0.5 * (u_18[k] + u_18[k + 1]) for k in range(len(u_18) - 1)])
    max_mean100_diff = 0.0
    for tv in check_18:
        ma = sum(eval_pwl(*world_a[100][i], tv) for i in range(14)) / 14.0
        mb = sum(eval_pwl(*world_b[100][i], tv) for i in range(14)) / 14.0
        max_mean100_diff = max(max_mean100_diff, abs(ma - mb))
    if max_mean100_diff > tol:
        raise AssertionError("100-agent continuous-time mean mismatch")
    min_dom_pos = 1e9
    for w_obj in (world_a, world_b):
        for i in range(14):
            for tv in u_18:
                v100 = eval_pwl(*w_obj[100][i], tv)
                v30 = eval_pwl(*w_obj[30][i], tv)
                v10 = eval_pwl(*w_obj[10][i], tv)
                if v100 < v30 - tol or v100 < v10 - tol or v30 < v10 - tol:
                    raise AssertionError("Dominance violation on [0,18]")
                if tv > 0.0:
                    min_dom_pos = min(min_dom_pos, v100 - v30, v100 - v10, v30 - v10)
            for tv in u_60:
                if tv >= 18.0 - 1e-12:
                    v30 = eval_pwl(*w_obj[30][i], tv)
                    v10 = eval_pwl(*w_obj[10][i], tv)
                    if v30 < v10 - tol:
                        raise AssertionError("Dominance violation on [18,60]")
                    min_dom_pos = min(min_dom_pos, v30 - v10)
    max_early_time_err = 0.0
    max_plateau_gap = 0.0
    t10_tab, c10_tab, _ = tables[10]
    t100_tab, c100_tab, _ = tables[100]
    per_task_records = []
    pass_a = 0
    pass_b = 0
    min_margin_a = 1e9
    min_margin_b = 1e9
    for i in range(14):
        lam = public_lambdas[i]
        s10_18_a = eval_pwl(*world_a[10][i], 18.0)
        ba = 0.95 * s10_18_a
        bb = 0.95 * eval_pwl(*world_b[10][i], 18.0)
        if ba <= 0.0 or abs(ba - bb) > tol:
            raise AssertionError("Invalid early benchmark b_i")
        ua_ge, ua_gt = first_arrival_and_exceed(*world_a[10][i], ba)
        ub_ge, ub_gt = first_arrival_and_exceed(*world_b[10][i], bb)
        if ua_ge is None or ub_ge is None or not (0.0 < ua_ge < 18.0) or abs(ua_ge - ub_ge) > tol:
            raise AssertionError("Invalid u_i")
        max_plateau_gap = max(max_plateau_gap, abs(ua_gt - ua_ge), abs(ub_gt - ub_ge))
        for w_obj in (world_a, world_b):
            for n_val in (10, 30, 100):
                t_ge, t_gt = first_arrival_and_exceed(*w_obj[n_val][i], ba)
                if t_ge is None or t_gt is None:
                    raise AssertionError("Missing early crossing")
                max_plateau_gap = max(max_plateau_gap, abs(t_gt - t_ge))
                err_eb = abs(t_ge - ua_ge * ((n_val / 10.0) ** (-lam)))
                max_early_time_err = max(max_early_time_err, err_eb)
                if err_eb > tol:
                    raise AssertionError("Early power-law crossing mismatch")
        tau10_ge, tau10_gt = first_arrival_and_exceed(*world_a[10][i], 95.0)
        tau30_ge, tau30_gt = first_arrival_and_exceed(*world_a[30][i], 95.0)
        tau100a_ge, tau100a_gt = first_arrival_and_exceed(*world_a[100][i], 95.0)
        tau100b_ge, tau100b_gt = first_arrival_and_exceed(*world_b[100][i], 95.0)
        if None in (tau10_ge, tau30_ge, tau100a_ge, tau100b_ge):
            raise AssertionError("Missing 95 crossing")
        max_plateau_gap = max(
            max_plateau_gap,
            abs(tau10_gt - tau10_ge),
            abs(tau30_gt - tau30_ge),
            abs(tau100a_gt - tau100a_ge),
            abs(tau100b_gt - tau100b_ge),
        )
        c10_v = eval_pwl(t10_tab, c10_tab, tau10_ge)
        ra = tau10_ge / tau100a_ge
        ca = eval_pwl(t100_tab, c100_tab, tau100a_ge) / c10_v
        rb = tau10_ge / tau100b_ge
        cb = eval_pwl(t100_tab, c100_tab, tau100b_ge) / c10_v
        ok_a = (ra >= 8.0) and (ca <= 1.25)
        ok_b = (rb >= 8.0) and (cb <= 1.25)
        pass_a += int(ok_a)
        pass_b += int(ok_b)
        marg_a = min(ra - 8.0, 1.25 - ca) if ok_a else max(8.0 - ra, ca - 1.25)
        marg_b = min(rb - 8.0, 1.25 - cb) if ok_b else max(8.0 - rb, cb - 1.25)
        if marg_a <= 10.0 * tol or marg_b <= 10.0 * tol:
            raise AssertionError("Threshold boundary margin too small")
        min_margin_a = min(min_margin_a, marg_a)
        min_margin_b = min(min_margin_b, marg_b)
        per_task_records.append({
            "task": i + 1, "lam": lam, "s10_18": s10_18_a, "b": ba, "u": ua_ge,
            "tb30": ua_ge * (3.0 ** (-lam)), "tb100": ua_ge * (10.0 ** (-lam)),
            "tau10": tau10_ge, "tau30": tau30_ge,
            "end10": world_a[10][i][1][-1], "end30": world_a[30][i][1][-1],
            "tau100A": tau100a_ge, "RA": ra, "CA": ca, "margA": marg_a,
            "tau100B": tau100b_ge, "RB": rb, "CB": cb, "margB": marg_b,
        })
    if pass_a != exp_a or pass_b != exp_b:
        raise AssertionError("Unexpected pass counts")
    return {
        "pass_a": pass_a, "pass_b": pass_b,
        "n_u180": len(u_180), "n_u60": len(u_60), "n_u18": len(u_18),
        "min_seg_inc": min_seg_inc, "min_end_margin": min_end_margin, "min_dom_pos": min_dom_pos,
        "max_pt_err_time": max_pt_err_time, "max_pt_err_tok": max_pt_err_tok,
        "max_small_diff": max_small_diff, "max_mean100_diff": max_mean100_diff,
        "max_early_time_err": max_early_time_err, "max_plateau_gap": max_plateau_gap,
        "min_margin_a": min_margin_a, "min_margin_b": min_margin_b, "records": per_task_records,
    }


def verify_challenges_pure(public_rows, public_lambdas, dataset, world_a, tol=1e-5):
    tables = build_public_tables(public_rows)
    max_lin_err = {10: 0.0, 30: 0.0, 100: 0.0}
    for n_val, g_key in ((10, "g10"), (30, "g30"), (100, "g100")):
        t_tab, _, m_tab = tables[n_val]
        for tv in dataset[g_key]:
            m_lin = eval_pwl(t_tab, m_tab, tv)
            m_cur = sum(eval_pwl(*world_a[n_val][i], tv) for i in range(14)) / 14.0
            err = abs(m_cur - m_lin)
            max_lin_err[n_val] = max(max_lin_err[n_val], err)
            if err > tol:
                raise AssertionError("Challenge straight-line mean mismatch")
    counts_verified = []
    for k_target in range(15):
        rem = k_target
        selector = []
        for _ in range(7):
            take = min(2, rem)
            selector.append(take)
            rem -= take
        w_k = make_world_from_pair_states(dataset, tuple(selector))
        res_k = verify_worlds_pure(public_rows, public_lambdas, world_a, w_k, 0, k_target, tol)
        counts_verified.append((k_target, tuple(selector), res_k["pass_b"], res_k["max_mean100_diff"]))
    return max_lin_err, counts_verified


def main():
    bar_sep = " " + chr(124) + " "
    if "--dump-csv" in sys.argv:
        for idx_line, line_txt in enumerate(unpack_witness_lines()):
            print(f"CURVE_{idx_line:02d}:{line_txt}")
        return
    print("=== AT02 SYNTHETIC DISCLOSURE SUFFICIENCY AUDIT (PURE PYTHON, NO OPTIMIZER) ===")
    print("DISCLAIMER: ALL TRAJECTORIES ARE SYNTHETIC AUDIT WITNESSES ONLY.")
    dataset = reconstruct_synthetic_dataset()
    world_a = make_world_from_pair_states(dataset, (0, 0, 0, 0, 0, 0, 0))
    world_b = make_world_from_pair_states(dataset, (2, 2, 2, 2, 2, 2, 2))
    rep = verify_worlds_pure(PUBLIC_CSV_ROWS, PUBLIC_LAMBDAS, world_a, world_b, 0, 14, 1e-5)
    print(f"MAIN TEST VERDICT: PASS (World A = {rep['pass_a']}/14, World B = {rep['pass_b']}/14)")
    print(f"Breakpoint union sizes: U180={rep['n_u180']}, U60={rep['n_u60']}, U18={rep['n_u18']}")
    print(f"Max 54-pt error (time / token): {rep['max_pt_err_time']:.3e} / {rep['max_pt_err_tok']:.3e}")
    print(f"Max small-team A-vs-B diff: {rep['max_small_diff']:.3e}")
    print(f"Max 100-agent continuous mean A-vs-B diff: {rep['max_mean100_diff']:.3e}")
    print(f"Max early power-law crossing time error: {rep['max_early_time_err']:.3e} h")
    print(f"Max arrival-vs-exceedance plateau gap: {rep['max_plateau_gap']:.3e} h")
    print(f"Min segment increment (strict monotonicity): +{rep['min_seg_inc']:.6f}")
    print(f"Min small-team endpoint margin to [95, 120]: +{rep['min_end_margin']:.4f}")
    print(f"Min cross-team dominance gap (t > 0): +{rep['min_dom_pos']:.6f}")
    print(f"Min threshold margin (World A fail / World B pass): +{rep['min_margin_a']:.4f} / +{rep['min_margin_b']:.4f}")
    print("")
    cols = [
        "T#", "lam ", "s10_18", "b_i  ", "u_i  ", "tb30 ", "tb100", "tau10 ", "tau30",
        "tau100A", "R_A ", "C_A   ", "mrgA  ", "tau100B", "R_B  ", "C_B   ", "mrgB  ",
    ]
    hdr = bar_sep.join(cols)
    print(hdr)
    print("-" * len(hdr))
    for r in rep["records"]:
        vals = [
            f"{r['task']:2d}", f"{r['lam']:.2f}", f"{r['s10_18']:6.2f}", f"{r['b']:5.2f}", f"{r['u']:5.2f}",
            f"{r['tb30']:5.3f}", f"{r['tb100']:5.3f}", f"{r['tau10']:6.2f}", f"{r['tau30']:5.2f}",
            f"{r['tau100A']:7.2f}", f"{r['RA']:4.2f}", f"{r['CA']:6.4f}", f"{r['margA']:6.4f}",
            f"{r['tau100B']:7.2f}", f"{r['RB']:5.2f}", f"{r['CB']:6.4f}", f"{r['margB']:6.4f}",
        ]
        print(bar_sep.join(vals))
    print("")
    print("=== SECONDARY CHALLENGE AUDIT (DOES NOT OVERWRITE MAIN TEST) ===")
    lin_err, k_list = verify_challenges_pure(PUBLIC_CSV_ROWS, PUBLIC_LAMBDAS, dataset, world_a, 1e-5)
    print(f"Strict straight-line mean max error: N=10:{lin_err[10]:.3e}, N=30:{lin_err[30]:.3e}, N=100:{lin_err[100]:.3e}")
    print("Same-base arbitrary pass counts verified (0..14): " + ", ".join(f"K={kv}:{pv}/14" for kv, _, pv, _ in k_list))


if __name__ == "__main__":
    main()
