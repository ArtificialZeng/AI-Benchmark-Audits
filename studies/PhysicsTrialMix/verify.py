#!/usr/bin/env python3
# Standalone exact verifier for Research FP01 / 01 (arXiv:2611.06910 Table 8)
# Dependencies: Python 3 standard library only (fractions, math)
from fractions import Fraction
from math import comb
# 1. Invert rounded 1-decimal summary statistics from Table 8 (N=56, 3 trials/task)
N_TASKS = 56
N_TRIALS = 168
def invert_marginals(p1_1dp, p3_1dp, c_all3, c_ge1):
    sols = []
    for n0 in range(N_TASKS + 1):
        for n1 in range(N_TASKS + 1 - n0):
            for n2 in range(N_TASKS + 1 - n0 - n1):
                n3 = N_TASKS - n0 - n1 - n2
                if n3 != c_all3 or (n1 + n2 + n3) != c_ge1:
                    continue
                tot = n1 + 2 * n2 + 3 * n3
                if round(100.0 * tot / N_TRIALS, 1) == p1_1dp and round(100.0 * c_ge1 / N_TASKS, 1) == p3_1dp:
                    sols.append((n0, n1, n2, n3, tot))
    return sols
# 2. Exact hypergeometric cell weights scaled by 9 (denominator 56*9 = 504)
def hg_pmf(succ, draws):
    den = comb(3, draws)
    out = {}
    for s in range(draws + 1):
        if s <= succ and (draws - s) <= (3 - succ):
            out[s] = Fraction(comb(succ, s) * comb(3 - succ, draws - s), den)
        else:
            out[s] = Fraction(0, 1)
    return out
def weight_matrices(draw_c, draw_g):
    w1 = [[0] * 4 for _ in range(4)]
    w2 = [[0] * 4 for _ in range(4)]
    for i in range(4):
        pc = hg_pmf(i, draw_c)
        for j in range(4):
            pg = hg_pmf(j, draw_g)
            p_ge1 = sum(pc[sc] * pg[sg] for sc in pc for sg in pg if sc + sg >= 1)
            p_ge2 = sum(pc[sc] * pg[sg] for sc in pc for sg in pg if sc + sg >= 2)
            val1 = p_ge1 * 9
            val2 = p_ge2 * 9
            assert val1.denominator == 1 and val2.denominator == 1
            w1[i][j] = int(val1)
            w2[i][j] = int(val2)
    return w1, w2
# 3. Exact two-sided paired sign-flip permutation p-value (including equality |D| >= 7)
PVAL_CACHE = {}
def exact_sign_flip_p(m1, m2, m3, d_obs=7):
    key = (m1, m2, m3, d_obs)
    if key in PVAL_CACHE:
        return PVAL_CACHE[key]
    dist = {0: 1}
    for step, cnt in ((1, m1), (2, m2), (3, m3)):
        for _ in range(cnt):
            nxt = {}
            for v, w in dist.items():
                nxt[v + step] = nxt.get(v + step, 0) + w
                nxt[v - step] = nxt.get(v - step, 0) + w
            dist = nxt
    tail = sum(w for v, w in dist.items() if abs(v) >= abs(d_obs))
    ans = Fraction(tail, 1 << (m1 + m2 + m3))
    PVAL_CACHE[key] = ans
    return ans
def partitions4(tot, caps):
    res = []
    for a0 in range(min(tot, caps[0]) + 1):
        r1 = tot - a0
        for a1 in range(min(r1, caps[1]) + 1):
            r2 = r1 - a1
            for a2 in range(min(r2, caps[2]) + 1):
                a3 = r2 - a2
                if a3 <= caps[3]:
                    res.append((a0, a1, a2, a3))
    return res
def pareto_front(pts):
    spts = sorted(pts)
    out = []
    for p in spts:
        if not any((q[0] >= p[0] and q[1] >= p[1]) and (q[0] > p[0] or q[1] > p[1]) for q in spts):
            out.append(p)
    return out
def main():
    c_sols = invert_marginals(27.4, 44.6, 8, 25)
    g_sols = invert_marginals(23.2, 30.4, 9, 17)
    assert len(c_sols) == 1 and len(g_sols) == 1
    c = c_sols[0][:4]
    g = g_sols[0][:4]
    d_obs = c_sols[0][4] - g_sols[0][4]
    print(f'Claude marginals (0..3, passes): {c_sols[0]}')
    print(f'GPT-6  marginals (0..3, passes): {g_sols[0]}')
    base1 = 9 * max(c[1] + c[2] + c[3], g[1] + g[2] + g[3])
    base2 = 9 * max(c[2] + c[3], g[2] + g[3])
    print(f'Pure baselines (units 1/504): ge1={base1}/504 ({base1//9}/56), ge2={base2}/504 ({base2//9}/56)')
    w1_21, w2_21 = weight_matrices(2, 1)
    w1_12, w2_12 = weight_matrices(1, 2)
    tables = []
    for col1 in partitions4(g[1], c):
        cap2 = tuple(c[i] - col1[i] for i in range(4))
        for col2 in partitions4(g[2], cap2):
            cap3 = tuple(cap2[i] - col2[i] for i in range(4))
            for col3 in partitions4(g[3], cap3):
                col0 = tuple(cap3[i] - col3[i] for i in range(4))
                tables.append(tuple((col0[i], col1[i], col2[i], col3[i]) for i in range(4)))
    n_all = len(tables)
    n_p05 = 0
    pos_21_all = pos_12_all = pos_21_p05 = pos_12_p05 = 0
    max_21 = (-999, None)
    min_21 = (999, None)
    max_12 = (-999, None)
    min_12 = (999, None)
    all4_neg_best = (999, None)
    wit21_cnt = wit12_cnt = 0
    excluded = []
    pts21_all = set()
    pts12_all = set()
    pts21_p05 = set()
    pts12_p05 = set()
    for tbl in tables:
        d1_21 = sum(w1_21[i][j] * tbl[i][j] for i in range(4) for j in range(4)) - base1
        d2_21 = sum(w2_21[i][j] * tbl[i][j] for i in range(4) for j in range(4)) - base2
        d1_12 = sum(w1_12[i][j] * tbl[i][j] for i in range(4) for j in range(4)) - base1
        d2_12 = sum(w2_12[i][j] * tbl[i][j] for i in range(4) for j in range(4)) - base2
        assert d1_21 + d2_21 <= 51 and (d2_21 % 2 == 0)
        assert 2 * d1_12 + 3 * d2_12 <= 60 and (d2_12 % 2 == 0)
        u2 = sum(i * j * tbl[i][j] for i in range(4) for j in range(4))
        u1 = sum(j * (tbl[1][j] + tbl[2][j]) for j in range(4))
        v1 = sum(i * (tbl[i][1] + tbl[i][2]) for i in range(4))
        assert (d1_21, d2_21, d1_12, d2_12) == (81 - u1 - u2, 2 * u1 - 30, 54 - v1 - u2, 2 * v1 - 24)
        m2 = tbl[0][2] + tbl[2][0] + tbl[1][3] + tbl[3][1]
        m3 = tbl[0][3] + tbl[3][0]
        m1 = 205 - 2 * u2 - 4 * m2 - 9 * m3
        assert m1 == tbl[0][1] + tbl[1][0] + tbl[1][2] + tbl[2][1] + tbl[2][3] + tbl[3][2]
        pv = exact_sign_flip_p(m1, m2, m3, d_obs)
        pts21_all.add((d1_21, d2_21))
        pts12_all.add((d1_12, d2_12))
        m_21 = min(d1_21, d2_21)
        m_12 = min(d1_12, d2_12)
        if m_21 > 0:
            pos_21_all += 1
        if m_12 > 0:
            pos_12_all += 1
        if pv < Fraction(1, 20):
            excluded.append((tbl, pv, (d1_21, d2_21), (d1_12, d2_12)))
            continue
        n_p05 += 1
        pts21_p05.add((d1_21, d2_21))
        pts12_p05.add((d1_12, d2_12))
        if m_21 > 0:
            pos_21_p05 += 1
        if m_12 > 0:
            pos_12_p05 += 1
        if m_21 == 25:
            wit21_cnt += 1
        if m_12 == 12:
            wit12_cnt += 1
        if m_21 > max_21[0]:
            max_21 = (m_21, (tbl, d1_21, d2_21, pv))
        if m_21 < min_21[0]:
            min_21 = (m_21, (tbl, d1_21, d2_21, pv))
        if m_12 > max_12[0]:
            max_12 = (m_12, (tbl, d1_12, d2_12, pv))
        if m_12 < min_12[0]:
            min_12 = (m_12, (tbl, d1_12, d2_12, pv))
        worst4 = max(d1_21, d2_21, d1_12, d2_12)
        if worst4 < all4_neg_best[0]:
            all4_neg_best = (worst4, (tbl, (d1_21, d2_21), (d1_12, d2_12), pv))
    cf21 = {(x, y) for x in range(-32, 82) for y in range(-30, 49, 2)
        if x + y <= 51 and 2 * x + 3 * y <= 138 and -2 * x + y <= 72
        and x + y >= -32 and 2 * x + 3 * y >= -72
        and not (y == -30 and x % 3 != 0) and not (y == -28 and x % 3 == 2)}
    cf12 = {(x, y) for x in range(-56, 55) for y in range(-24, 25, 2)
        if x + y <= 30 and 2 * x + 3 * y <= 60 and -2 * x + y <= 120
        and x + y >= -56 and 2 * x + 3 * y >= -120
        and not (y in (-24, 24) and x % 3 != 0)
        and not (y == -22 and x % 3 == 2) and not (y == 22 and x % 3 == 1)}
    assert cf21 == pts21_all and (cf21 - {(-32, 0)}) == pts21_p05
    assert cf12 == pts12_all and (cf12 - {(-56, 0)}) == pts12_p05
    print(f'Total legal tables: {n_all}; p>=0.05 tables: {n_p05}; excluded (p<0.05): {len(excluded)}')
    print(f'Excluded table: {excluded[0][0]} p={excluded[0][1]} ({float(excluded[0][1]):.6f})')
    print(f'Double-win tables (all / p>=0.05): 2+1={pos_21_all}/{pos_21_p05}, 1+2={pos_12_all}/{pos_12_p05}')
    t21, a21, b21, p21 = max_21[1]
    print(f'2+1 MAX common margin: {max_21[0]}/504 ({100*max_21[0]/504:.4f} pp), witnesses={wit21_cnt}')
    print(f'  2+1 witness: {t21} d=({a21},{b21})/504 p={p21} ({float(p21):.6f})')
    tw21, aw21, bw21, pw21 = min_21[1]
    print(f'2+1 MIN common margin: {min_21[0]}/504 ({100*min_21[0]/504:.4f} pp) at {tw21} d=({aw21},{bw21})/504 p={pw21}')
    t12, a12, b12, p12 = max_12[1]
    print(f'1+2 MAX common margin: {max_12[0]}/504 ({100*max_12[0]/504:.4f} pp), witnesses={wit12_cnt}')
    print(f'  1+2 witness: {t12} d=({a12},{b12})/504 p={p12} ({float(p12):.6f})')
    tw12, aw12, bw12, pw12 = min_12[1]
    print(f'1+2 MIN common margin: {min_12[0]}/504 ({100*min_12[0]/504:.4f} pp) at {tw12} d=({aw12},{bw12})/504 p={pw12}')
    ts, d21s, d12s, ps = all4_neg_best[1]
    print(f'Simultaneous 4-loss counterexample: {ts} 2+1={d21s}/504 1+2={d12s}/504 p={ps} ({float(ps):.6f})')
    pf21 = pareto_front(pts21_p05)
    pf12 = pareto_front(pts12_p05)
    print(f'2+1 feasible points (all/p>=0.05): {len(pts21_all)}/{len(pts21_p05)}, Pareto: {len(pf21)} ({pf21[0]}..{pf21[-1]})')
    print(f'1+2 feasible points (all/p>=0.05): {len(pts12_all)}/{len(pts12_p05)}, Pareto: {len(pf12)} ({pf12[0]}..{pf12[-1]})')
    verdict = 'SUPPORTED' if (max_21[0] > 0 or max_12[0] > 0) else 'REFUTED'
    print(f'VERDICT: {verdict}')
if __name__ == '__main__':
    main()
