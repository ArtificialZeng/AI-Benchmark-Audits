import hashlib
import itertools
from decimal import Decimal

DATA = """1 1 48.8 60.7 52.4 50.5 52.0 49.6 39.2 32.1
2 1 36.5 34.6 36.5 35.6 38.6 34.3 35.8 36.7
3 1 36.3 39.0 33.0 33.9 35.7 32.8 32.2 27.7
4 1 32.3 30.6 33.9 30.7 30.7 33.2 29.3 31.8
5 1 31.6 30.5 33.2 31.3 27.3 36.2 33.2 23.7
6 1 28.5 27.6 29.1 26.5 29.0 28.3 27.7 28.1
7 1 27.2 34.1 24.1 27.4 22.0 19.7 20.4 25.7
8 1 25.9 30.6 33.2 27.1 0.0 13.7 32.5 25.1
9 1 22.8 29.1 21.0 28.0 26.4 29.6 13.9 9.1
10 1 21.5 22.2 22.6 20.9 21.5 22.1 23.2 16.9
11 1 21.3 52.3 27.1 29.8 40.1 4.6 4.6 0.0
12 2 59.2 68.7 65.7 0.0 68.3 69.4 60.1 56.1
13 2 47.5 52.8 56.5 62.3 60.8 48.1 40.5 47.9
14 2 38.4 33.9 41.1 42.8 25.5 16.5 5.8 25.1
15 2 37.6 36.3 41.7 44.5 43.2 25.1 33.0 19.0
16 2 34.3 45.8 45.8 23.9 42.6 34.9 29.3 34.3
17 2 24.2 36.3 40.5 41.5 41.7 26.1 32.7 21.5
18 2 22.8 12.9 18.6 6.7 9.1 7.2 13.2 9.3
19 2 20.9 20.1 18.2 7.1 1.4 2.7 1.4 0.5
20 2 20.3 5.1 11.6 15.7 9.8 16.4 18.8 17.3
21 2 19.1 67.2 42.1 24.1 36.6 18.3 21.8 28.4
22 2 15.8 17.5 17.5 15.4 10.2 9.7 8.5 14.1
23 2 14.7 13.4 12.4 19.2 16.6 15.0 13.7 11.3
24 3 43.3 53.9 49.4 56.2 55.3 47.4 48.7 48.5
25 3 38.0 40.9 34.9 42.2 21.1 37.8 35.4 37.1
26 3 32.6 31.3 15.7 41.8 28.6 34.3 29.9 35.0
27 3 26.5 32.2 20.7 34.2 22.8 32.2 29.0 14.9
28 3 20.5 26.6 22.1 21.7 28.5 8.0 22.6 20.3
29 3 11.4 22.2 16.4 18.9 18.7 14.9 13.7 15.2
30 4 67.6 70.2 69.1 66.4 68.3 68.8 62.9 68.9
31 4 58.7 57.6 49.5 73.5 2.5 51.8 44.2 49.3
32 4 43.4 46.5 24.6 22.7 43.7 35.2 44.1 20.5
33 4 37.7 37.7 20.3 35.7 38.2 26.6 37.7 36.4
34 4 36.5 43.4 40.1 27.3 35.8 35.8 31.3 19.5
35 5 20.6 21.1 21.7 23.7 21.7 20.9 6.3 18.8
36 5 18.3 20.4 16.5 19.6 19.4 17.8 17.8 18.4
37 5 17.1 17.2 16.9 17.5 16.8 17.2 15.6 16.2
38 5 16.8 20.3 17.3 5.6 14.4 12.4 9.9 8.1
39 5 14.1 12.5 12.5 14.2 14.2 14.4 13.6 13.7
40 5 3.1 3.3 3.2 2.7 3.0 2.7 2.7 2.5
41 6 57.5 80.0 72.6 74.0 79.6 70.1 49.8 65.3
42 6 14.7 18.3 18.0 17.8 17.9 17.5 17.7 16.2
43 6 12.1 18.4 14.9 14.5 14.3 7.2 1.6 6.9
44 7 29.3 34.1 31.9 27.2 34.4 33.5 29.1 32.6
45 7 27.8 67.8 59.5 61.7 27.2 29.8 18.1 26.4
46 7 25.6 47.8 47.6 51.0 32.6 36.7 27.3 21.6
47 7 19.7 29.0 26.0 13.1 22.2 19.7 11.2 16.8
48 7 9.0 11.3 10.7 11.4 9.0 10.2 6.2 9.6
"""

EXPECTED_BYTES = 2110
EXPECTED_SHA256 = "9a2372729d9069b216cae09d6172a64a49c8082e4557be37b8db091229f7ffe8"
THRESHOLD = 41

MODELS = [
    "Fable 5.2",
    "Opus 5.5",
    "GPT-6.2 Astra",
    "Gemini 4 Carbon",
    "Muse Wonder Full",
    "Qwen4-Max",
    "Kimi K3.1 Pro",
]

DOMAINS = {
    1: "Language Models",
    2: "Robotics & Reinforcement Learning",
    3: "ML Systems & Efficiency",
    4: "Generative Models & Vision",
    5: "AI for Science",
    6: "AI for Engineering",
    7: "Interpretability, Theory & Robustness",
}

FALLBACK_CELLS = {(39, 1), (39, 2), (39, 3), (45, 3)}


def parse_and_verify():
    raw = DATA.encode("ascii")
    byte_len = len(raw)
    digest = hashlib.sha256(raw).hexdigest()
    assert byte_len == EXPECTED_BYTES, f"Byte mismatch: {byte_len}"
    assert digest == EXPECTED_SHA256, f"SHA256 mismatch: {digest}"
    rows = []
    for idx, line in enumerate(DATA.strip().splitlines(), start=1):
        parts = line.split()
        assert len(parts) == 10, f"Malformed row {idx}"
        r_id = int(parts[0])
        dom = int(parts[1])
        assert r_id == idx, f"Row sequence mismatch at {idx}: {r_id}"
        assert 1 <= dom <= 7, f"Invalid domain {dom}"
        human = Decimal(parts[2])
        scores = [Decimal(x) for x in parts[3:]]
        rows.append((r_id, dom, human, scores))
    assert len(rows) == 48, f"Expected 48 rows, got {len(rows)}"
    dom_order = []
    for r in rows:
        if not dom_order or dom_order[-1] != r[1]:
            dom_order.append(r[1])
    assert dom_order == [1, 2, 3, 4, 5, 6, 7], f"Non-contiguous domains: {dom_order}"
    return byte_len, digest, rows


def pair_label(p):
    return f"({p[0]+1}:{MODELS[p[0]]} + {p[1]+1}:{MODELS[p[1]]})"


def evaluate_lodo(rows, active_indices, win_mat, valid_pairs, label):
    print(f"=== {label} ===")
    worst_total = 0
    best_total = 0
    fold_records = []
    for dom in range(1, 8):
        train_idx = [i for i in active_indices if rows[i][1] != dom]
        test_idx = [i for i in active_indices if rows[i][1] == dom]
        train_wins = {}
        for p in valid_pairs:
            train_wins[p] = sum(1 for i in train_idx if win_mat[i][p[0]] or win_mat[i][p[1]])
        max_tr = max(train_wins.values())
        tied = [p for p in valid_pairs if train_wins[p] == max_tr]
        test_wins = {}
        for p in tied:
            test_wins[p] = sum(1 for i in test_idx if win_mat[i][p[0]] or win_mat[i][p[1]])
        w_val = min(test_wins.values())
        b_val = max(test_wins.values())
        any7 = sum(1 for i in test_idx if any(win_mat[i]))
        worst_total += w_val
        best_total += b_val
        fold_records.append((dom, train_idx, test_idx, max_tr, tied, test_wins, w_val, b_val, any7))
        tied_desc = "; ".join(f"{pair_label(p)} -> {test_wins[p]}/{len(test_idx)}" for p in tied)
        print(
            f"Fold {dom} ({DOMAINS[dom]}): train_max={max_tr}/{len(train_idx)} | "
            f"tied_count={len(tied)} | held_out_range=[{w_val}, {b_val}]/{len(test_idx)} "
            f"(7-col={any7}/{len(test_idx)}) | {tied_desc}"
        )
    print(f"SUMMARY [{label}]: worst_tie_sum={worst_total}/{len(active_indices)}, best_tie_sum={best_total}/{len(active_indices)}")
    return worst_total, best_total, fold_records


def report_k_bounds(active_indices, win_mat, tag):
    n_tot = len(active_indices)
    for k in range(1, 8):
        best_cov = -1
        best_subs = []
        for sub in itertools.combinations(range(7), k):
            cov = sum(1 for i in active_indices if any(win_mat[i][m] for m in sub))
            if cov > best_cov:
                best_cov = cov
                best_subs = [sub]
            elif cov == best_cov:
                best_subs.append(sub)
        sub_str = ", ".join(str([m + 1 for m in s]) for s in best_subs)
        print(f"  [{tag}] k={k} max coverage: {best_cov}/{n_tot} (subsets={len(best_subs)}: {sub_str})")


def main():
    byte_len, digest, rows = parse_and_verify()
    print("=== 1. DATA INTEGRITY & OFFICIAL BASELINE AUDIT ===")
    print(f"Transcript bytes: {byte_len} (expected {EXPECTED_BYTES}) -> OK")
    print(f"Transcript SHA256: {digest} -> OK")
    for d in range(1, 8):
        d_rows = [r[0] for r in rows if r[1] == d]
        print(f"Domain {d} ({DOMAINS[d]}): n={len(d_rows)}, rows={d_rows[0]}..{d_rows[-1]}")
    h_sum = sum(r[2] for r in rows)
    print(f"Human SOTA sum={h_sum}, mean={h_sum / Decimal(48):.4f}")
    for m in range(7):
        w_cnt = sum(1 for r in rows if r[3][m] > r[2])
        t_cnt = sum(1 for r in rows if r[3][m] == r[2])
        m_sum = sum(r[3][m] for r in rows)
        print(f"Col {m+1} ({MODELS[m]}): wins={w_cnt}/48, ties={t_cnt}, sum={m_sum}, mean={m_sum / Decimal(48):.4f}")
    win_nom = [[r[3][m] > r[2] for m in range(7)] for r in rows]
    any7_rows = [r[0] for r in rows if any(win_nom[r[0] - 1])]
    unbeaten_rows = [r[0] for r in rows if not any(win_nom[r[0] - 1])]
    assert len(any7_rows) == 45, f"Official 45-win mismatch: {len(any7_rows)}"
    print(f"Official 7-column union wins: {len(any7_rows)}/48 (unbeaten rows: {unbeaten_rows}) -> OK")
    exact_ties = []
    plus_point_one = []
    for r in rows:
        for m in range(7):
            diff = r[3][m] - r[2]
            if diff == Decimal("0.0"):
                exact_ties.append((r[0], r[1], m + 1, MODELS[m], str(r[2]), str(r[3][m])))
            elif diff == Decimal("0.1"):
                plus_point_one.append((r[0], r[1], m + 1, MODELS[m], str(r[2]), str(r[3][m])))
    print(f"Exact tie cells (score == human, non-win): {len(exact_ties)} -> {exact_ties}")
    print(f"Margin +0.1 cells (sensitive to +/-0.05): {len(plus_point_one)} -> {plus_point_one}")

    all_pairs = list(itertools.combinations(range(7), 2))
    valid_pairs = [p for p in all_pairs if p != (0, 1)]
    print(f"Total 2-column pairs: {len(all_pairs)}; valid cross-vendor pairs (excluding Col 1 + Col 2): {len(valid_pairs)}")

    print()
    print("=== 2. PRIMARY 7-FOLD LODO CROSS-VENDOR HYPOTHESIS TEST ===")
    w_prim, b_prim, rec_prim = evaluate_lodo(
        rows, list(range(48)), win_nom, valid_pairs, "Primary Test (Published Decimals, Strict >)"
    )
    verdict = "SUPPORTED (>= 41)" if w_prim >= THRESHOLD else "REFUTED (< 41)"
    print(f"PRIMARY VERDICT: worst_tie_sum = {w_prim} vs threshold {THRESHOLD} -> {verdict}")
    print(f"BEST-TIE CHECK: best_tie_sum = {b_prim} vs threshold {THRESHOLD} -> {'SUPPORTED' if b_prim >= THRESHOLD else 'ALSO < 41'}")

    print()
    print("=== 3. HELD-OUT TASK-BY-TASK PREDICTIONS & COUNTEREXAMPLES ===")
    universal_misses = []
    tie_dependent_misses = []
    for dom, _, test_idx, _, tied, _, _, _, _ in rec_prim:
        for i in test_idx:
            r_id, _, h_val, sc_list = rows[i]
            seven_win = any(win_nom[i])
            pair_outcomes = {p: (win_nom[i][p[0]] or win_nom[i][p[1]]) for p in tied}
            n_cov = sum(1 for v in pair_outcomes.values() if v)
            if seven_win and n_cov == 0:
                universal_misses.append(r_id)
                status = "MISSED_BY_ALL_TIED_OPTIMAL"
            elif seven_win and n_cov < len(tied):
                tie_dependent_misses.append(r_id)
                status = f"TIE_DEPENDENT ({n_cov}/{len(tied)} tied pairs win)"
            elif seven_win:
                status = "COVERED_BY_ALL_TIED_OPTIMAL"
            else:
                status = "UNBEATEN_BY_ALL_7_MODELS"
            pred_str = ", ".join(f"({p[0]+1},{p[1]+1}):{int(pair_outcomes[p])}" for p in tied)
            winners_7 = [f"{m+1}:{MODELS[m]}={sc_list[m]}" for m in range(7) if win_nom[i][m]]
            print(f"Row {r_id:2d} (Dom {dom}, H={h_val}): {status} | tied_preds=[{pred_str}] | 7-col winners={winners_7}")
    print("Counterexamples vs 45-task 7-col union:")
    print(f"  Missed by ALL training-optimal pairs ({len(universal_misses)} tasks): {universal_misses}")
    print(f"  Missed by SOME tied training-optimal pairs ({len(tie_dependent_misses)} tasks): {tie_dependent_misses}")
    print(f"  Unbeaten by any of the 7 models ({len(unbeaten_rows)} tasks): {unbeaten_rows}")

    print()
    print("=== 4. FULL-TABLE 48-ROW PAIR RANKING & 1-TO-7 COLUMN UPPER BOUNDS ===")
    best_cv_full = max(sum(1 for i in range(48) if win_nom[i][p[0]] or win_nom[i][p[1]]) for p in valid_pairs)
    best_cv_list = [pair_label(p) for p in valid_pairs if sum(1 for i in range(48) if win_nom[i][p[0]] or win_nom[i][p[1]]) == best_cv_full]
    print(f"  Best fixed cross-vendor pair on all 48 rows: {best_cv_full}/48 ({', '.join(best_cv_list)}); 7-column reference: {len(any7_rows)}/48")
    ranked_pairs = sorted(
        all_pairs,
        key=lambda p: (-sum(1 for i in range(48) if win_nom[i][p[0]] or win_nom[i][p[1]]), p),
    )
    for p in ranked_pairs:
        cov = sum(1 for i in range(48) if win_nom[i][p[0]] or win_nom[i][p[1]])
        note = " [EXCLUDED: SAME VENDOR]" if p == (0, 1) else ""
        print(f"  Full-48 Pair {pair_label(p)}: {cov}/48{note}")
    report_k_bounds(list(range(48)), win_nom, "Full-48 Nominal")

    print()
    print("=== 5. APPENDIX F FALLBACK SENSITIVITY AUDIT ===")
    win_fb_fail = [row[:] for row in win_nom]
    for r_id, c_id in sorted(FALLBACK_CELLS):
        print(
            f"  Fallback cell Row {r_id} Col {c_id} ({MODELS[c_id-1]}): "
            f"published={rows[r_id-1][3][c_id-1]} vs H={rows[r_id-1][2]} (nominal_win={win_nom[r_id-1][c_id-1]})"
        )
        win_fb_fail[r_id - 1][c_id - 1] = False
    evaluate_lodo(rows, list(range(48)), win_fb_fail, valid_pairs, "Fallback Cells Treated as Failure (48 Rows)")
    fb_best_pair = max(sum(1 for i in range(48) if win_fb_fail[i][p[0]] or win_fb_fail[i][p[1]]) for p in valid_pairs)
    fb_7col = sum(1 for i in range(48) if any(win_fb_fail[i]))
    print(f"  Full-48 (fallback=fail): best cross-vendor pair={fb_best_pair}/48, 7-col union={fb_7col}/48")
    report_k_bounds(list(range(48)), win_fb_fail, "Full-48 Fallback=Fail")

    active_46 = [i for i in range(48) if rows[i][0] not in (39, 45)]
    evaluate_lodo(rows, active_46, win_nom, valid_pairs, "Fallback Rows 39 & 45 Dropped (46 Rows)")
    drop_best_pair = max(sum(1 for i in active_46 if win_nom[i][p[0]] or win_nom[i][p[1]]) for p in valid_pairs)
    drop_7col = sum(1 for i in active_46 if any(win_nom[i]))
    print(f"  Full-46 (rows 39,45 dropped): best cross-vendor pair={drop_best_pair}/46, 7-col union={drop_7col}/46")
    report_k_bounds(active_46, win_nom, "Full-46 Drop-Rows")

    print()
    print("=== 6. ROUNDING PERTURBATION (+/- 0.05 PER CELL) GUARANTEED-WIN AUDIT ===")
    win_guar = [[(r[3][m] - Decimal("0.05")) > (r[2] + Decimal("0.05")) for m in range(7)] for r in rows]
    guar_7col = sum(1 for i in range(48) if any(win_guar[i]))
    guar_best_fixed_pair = max(sum(1 for i in range(48) if win_guar[i][p[0]] or win_guar[i][p[1]]) for p in valid_pairs)
    guar_best_pairs = [
        pair_label(p)
        for p in valid_pairs
        if sum(1 for i in range(48) if win_guar[i][p[0]] or win_guar[i][p[1]]) == guar_best_fixed_pair
    ]
    print(
        f"  Full-48 guaranteed strict wins (margin >= 0.2): 7-col={guar_7col}/48, "
        f"best fixed cross-vendor pair={guar_best_fixed_pair}/48 ({', '.join(guar_best_pairs)})"
    )

    print("  [6A] Fixed nominal-selected pairs evaluated on +/-0.05 guaranteed held-out wins:")
    fixed_w_sum = 0
    fixed_b_sum = 0
    for dom, _, test_idx, max_tr, tied, _, _, _, _ in rec_prim:
        g_scores = {p: sum(1 for i in test_idx if win_guar[i][p[0]] or win_guar[i][p[1]]) for p in tied}
        gw = min(g_scores.values())
        gb = max(g_scores.values())
        fixed_w_sum += gw
        fixed_b_sum += gb
        desc = "; ".join(f"{pair_label(p)} -> {g_scores[p]}/{len(test_idx)}" for p in tied)
        print(f"    Fold {dom}: fixed nominal tied (train={max_tr}) -> guar_range=[{gw}, {gb}]/{len(test_idx)} | {desc}")
    print(f"  SUMMARY [6A Fixed Nominal Pairs under +/-0.05]: worst_tie_sum={fixed_w_sum}/48, best_tie_sum={fixed_b_sum}/48")

    print("  [6B-1] Re-selecting pairs on guaranteed training wins (cell-wise margin >= 0.2):")
    evaluate_lodo(rows, list(range(48)), win_guar, valid_pairs, "Re-selected on Guaranteed Wins (Margin >= 0.2)")

    print("  [6B-2] Exhaustive adversarial enumeration over all realizable matrices in [X - 0.05, X + 0.05]:")
    realizable_rows = []
    for r_id, dom, h_val, sc_list in rows:
        diffs = [s - h_val for s in sc_list]
        vecs = []
        for bits in itertools.product([False, True], repeat=7):
            low = Decimal("-0.05")
            uppers = []
            for m in range(7):
                if bits[m]:
                    uppers.append(diffs[m] + Decimal("0.05"))
                else:
                    low = max(low, diffs[m] - Decimal("0.05"))
            if low <= Decimal("0.05") and all(low < u for u in uppers):
                vecs.append(bits)
        realizable_rows.append(vecs)
    amb_idx = [i for i in range(48) if len(realizable_rows[i]) > 1]
    n_mat = 1
    for i in amb_idx:
        n_mat *= len(realizable_rows[i])
    base_mat = [realizable_rows[i][0] for i in range(48)]
    min_w, max_w = 999, -1
    min_b, max_b = 999, -1
    min_full2 = 999
    for choice in itertools.product(*[realizable_rows[i] for i in amb_idx]):
        mat = list(base_mat)
        for pos, r_i in enumerate(amb_idx):
            mat[r_i] = choice[pos]
        full2 = max(sum(1 for i in range(48) if mat[i][p[0]] or mat[i][p[1]]) for p in valid_pairs)
        if full2 < min_full2:
            min_full2 = full2
        ws, bs = 0, 0
        for dom in range(1, 8):
            tr = [0] * 20
            te = [0] * 20
            for r_i in range(48):
                tgt = te if rows[r_i][1] == dom else tr
                row_b = mat[r_i]
                for p_i, (c0, c1) in enumerate(valid_pairs):
                    if row_b[c0] or row_b[c1]:
                        tgt[p_i] += 1
            mx = max(tr)
            tied_te = [te[p_i] for p_i in range(20) if tr[p_i] == mx]
            ws += min(tied_te)
            bs += max(tied_te)
        if ws < min_w:
            min_w = ws
        if ws > max_w:
            max_w = ws
        if bs < min_b:
            min_b = bs
        if bs > max_b:
            max_b = bs
    print(f"    Enumerated all {n_mat} realizable 48x7 win matrices across [X - 0.05, X + 0.05]:")
    print(f"    Re-selected LODO worst_tie_sum guaranteed={min_w}/48 (range [{min_w}, {max_w}])")
    print(f"    Re-selected LODO best_tie_sum  guaranteed={min_b}/48 (range [{min_b}, {max_b}])")
    print(f"    Re-selected Full-48 best pair  guaranteed={min_full2}/48")


if __name__ == "__main__":
    main()
