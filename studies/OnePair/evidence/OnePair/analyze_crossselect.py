#!/usr/bin/env python3
"""Pure Python stdlib 2x2 cross-selection vs cross-scoring decomposition.

Fixed panel: 13 systems with runs>=4 on all 228 items.
Budget: B=4, Threshold: S>=1 (exact hypergeometric via math.comb + Fraction).
NO simulation.

Selection sets: 165 (positives>0), 228 (all items).
Scoring sets:   165 (positives>0), 228 (all items).
For every scoring family f in eval_set, ALWAYS exclude ALL items of family f
from select_set before picking best Single and best Mixed by max expected
covered tasks on (select_set \\ family_f). Deterministic tie-break: (a,b,ka,kb).

Verifies exact reproduction of the two diagonals against fixedpanel_summary.csv
and decomposes every cell into common 165 items vs extra 63 items.
"""

import csv
import itertools
import math
from collections import defaultdict
from fractions import Fraction


def load_data():
    with open("people.csv", encoding="utf-8", newline="") as f:
        people = list(csv.DictReader(f))
    items_165 = sorted(int(r["item"]) for r in people if int(r["positives"]) > 0)
    items_228 = sorted(int(r["item"]) for r in people)
    set_165 = set(items_165)
    items_63 = sorted(it for it in items_228 if it not in set_165)
    assert len(items_165) == 165 and len(items_228) == 228 and len(items_63) == 63

    agents = {}
    with open("agents.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            agents[int(r["model"])] = r["name"]
    all_models = sorted(agents.keys())

    obs = {}
    item_family = {}
    with open("results.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            m = int(r["model"])
            it = int(r["item"])
            w = int(r["wins"])
            n = int(r["runs"])
            fam = int(r["family"])
            if (m, it) in obs:
                raise ValueError(f"Duplicate (model={m}, item={it})")
            obs[(m, it)] = (w, n)
            if it in item_family and item_family[it] != fam:
                raise ValueError(f"Item {it} multi-family")
            item_family[it] = fam

    fixed_models = [m for m in all_models if all((m, it) in obs and obs[(m, it)][1] >= 4 for it in items_228)]
    assert len(fixed_models) == 13
    return items_165, items_63, items_228, fixed_models, agents, obs, item_family


def p_zero(w, n, k):
    fail = n - w
    if k > fail:
        return Fraction(0)
    return Fraction(math.comb(fail, k), math.comb(n, k))


def build_schemes(models, budget=4):
    singles = [("single", m, 0, budget, 0) for m in models]
    mixed = []
    for a, b in itertools.combinations(models, 2):
        for ka in range(1, budget):
            mixed.append(("mixed", a, b, ka, budget - ka))
    return singles, mixed


def label(s):
    kind, a, b, ka, kb = s
    return f"{a}({ka})" if kind == "single" else f"{a}({ka})+{b}({kb})"


def tie_key(s):
    _, a, b, ka, kb = s
    return (a, b, ka, kb)


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    items_165, items_63, items_228, models, agents, obs, item_family = load_data()
    set_165 = set(items_165)
    singles, mixed = build_schemes(models, 4)

    # Precompute exact per-item success probability P(S>=1) over all 228 items
    pz = {}
    for m in models:
        for k in (1, 2, 3, 4):
            pz[(m, k)] = {it: p_zero(obs[(m, it)][0], obs[(m, it)][1], k) for it in items_228}

    probs = {}
    for s in singles:
        _, a, _, ka, _ = s
        probs[s] = {it: Fraction(1) - pz[(a, ka)][it] for it in items_228}
    for s in mixed:
        _, a, b, ka, kb = s
        probs[s] = {it: Fraction(1) - pz[(a, ka)][it] * pz[(b, kb)][it] for it in items_228}

    # Family maps for both sets
    def group_by_fam(items):
        d = defaultdict(list)
        for it in items:
            d[item_family[it]].append(it)
        for fam in d:
            d[fam].sort()
        return dict(sorted(d.items()))

    fam_map = {165: group_by_fam(items_165), 228: group_by_fam(items_228)}
    item_map = {165: items_165, 228: items_228}

    # Precompute full sum over selection set for fast exact subtraction
    sel_total = {
        sel: {s: sum((probs[s][it] for it in item_map[sel]), Fraction(0)) for s in singles + mixed}
        for sel in (165, 228)
    }

    # Read fixedpanel_summary.csv for exact diagonal verification
    fp_diag = {}
    with open("fixedpanel_summary.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["budget"] == "4" and r["item_set"] in ("pos_gt_0", "all_228"):
                key = (165, 165) if r["item_set"] == "pos_gt_0" else (228, 228)
                fp_diag[key] = r

    summary_rows = []
    fold_rows = []
    cell_results = {}

    for sel in (165, 228):
        for ev in (165, 228):
            ev_fams = fam_map[ev]
            sel_fams = fam_map[sel]

            tot_s_all = Fraction(0)
            tot_m_all = Fraction(0)
            tot_s_165 = Fraction(0)
            tot_m_165 = Fraction(0)
            tot_s_63 = Fraction(0)
            tot_m_63 = Fraction(0)
            tot_tie_min = Fraction(0)
            tot_tie_max = Fraction(0)
            tot_tie_min_165 = Fraction(0)
            tot_tie_max_165 = Fraction(0)
            tot_tie_min_63 = Fraction(0)
            tot_tie_max_63 = Fraction(0)

            m_wins = s_wins = ties = 0
            tie_folds_s = tie_folds_m = 0
            uniq_s = set()
            uniq_m = set()
            nonzero_fams = []

            for fam, f_ev_items in ev_fams.items():
                f_sel_items = sel_fams.get(fam, [])
                f_ev_165 = [it for it in f_ev_items if it in set_165]
                f_ev_63 = [it for it in f_ev_items if it not in set_165]
                n_train = sel - len(f_sel_items)

                # Training scores on select_set \ family(fam)
                s_tr = {s: sel_total[sel][s] - sum((probs[s][it] for it in f_sel_items), Fraction(0)) for s in singles}
                max_s_tr = max(s_tr.values())
                tied_s = sorted((s for s in singles if s_tr[s] == max_s_tr), key=tie_key)
                pick_s = tied_s[0]
                if len(tied_s) > 1:
                    tie_folds_s += 1

                m_tr = {s: sel_total[sel][s] - sum((probs[s][it] for it in f_sel_items), Fraction(0)) for s in mixed}
                max_m_tr = max(m_tr.values())
                tied_m = sorted((s for s in mixed if m_tr[s] == max_m_tr), key=tie_key)
                pick_m = tied_m[0]
                if len(tied_m) > 1:
                    tie_folds_m += 1

                uniq_s.add(label(pick_s))
                uniq_m.add(label(pick_m))

                # Evaluate on eval family (split into common 165 and extra 63)
                def eval_part(s, part_items):
                    return sum((probs[s][it] for it in part_items), Fraction(0))

                hs_165 = eval_part(pick_s, f_ev_165)
                hm_165 = eval_part(pick_m, f_ev_165)
                hs_63 = eval_part(pick_s, f_ev_63)
                hm_63 = eval_part(pick_m, f_ev_63)
                hs_all = hs_165 + hs_63
                hm_all = hm_165 + hm_63
                df_all = hm_all - hs_all
                df_165 = hm_165 - hs_165
                df_63 = hm_63 - hs_63

                # Tie sensitivity across ALL (tied_m, tied_s)
                min_d = min(eval_part(s, f_ev_items) for s in tied_m) - max(eval_part(s, f_ev_items) for s in tied_s)
                max_d = max(eval_part(s, f_ev_items) for s in tied_m) - min(eval_part(s, f_ev_items) for s in tied_s)
                min_d165 = min(eval_part(s, f_ev_165) for s in tied_m) - max(eval_part(s, f_ev_165) for s in tied_s)
                max_d165 = max(eval_part(s, f_ev_165) for s in tied_m) - min(eval_part(s, f_ev_165) for s in tied_s)
                min_d63 = min(eval_part(s, f_ev_63) for s in tied_m) - max(eval_part(s, f_ev_63) for s in tied_s)
                max_d63 = max(eval_part(s, f_ev_63) for s in tied_m) - min(eval_part(s, f_ev_63) for s in tied_s)

                tot_s_all += hs_all
                tot_m_all += hm_all
                tot_s_165 += hs_165
                tot_m_165 += hm_165
                tot_s_63 += hs_63
                tot_m_63 += hm_63
                tot_tie_min += min_d
                tot_tie_max += max_d
                tot_tie_min_165 += min_d165
                tot_tie_max_165 += max_d165
                tot_tie_min_63 += min_d63
                tot_tie_max_63 += max_d63

                if df_all > 0:
                    m_wins += 1
                elif df_all < 0:
                    s_wins += 1
                else:
                    ties += 1

                if df_all != 0:
                    nonzero_fams.append((fam, len(f_ev_165), len(f_ev_63), label(pick_s), label(pick_m), df_165, df_63, df_all))

                fold_rows.append({
                    "select_set": sel,
                    "eval_set": ev,
                    "family": fam,
                    "n_sel_excluded": len(f_sel_items),
                    "n_train": n_train,
                    "n_eval": len(f_ev_items),
                    "n_eval_165": len(f_ev_165),
                    "n_eval_63": len(f_ev_63),
                    "single_picked": label(pick_s),
                    "single_tied_count": len(tied_s),
                    "mixed_picked": label(pick_m),
                    "mixed_tied_count": len(tied_m),
                    "single_eval_total": f"{float(hs_all):.6f}",
                    "mixed_eval_total": f"{float(hm_all):.6f}",
                    "diff_total": f"{float(df_all):.6f}",
                    "diff_total_exact": f"{df_all.numerator}/{df_all.denominator}",
                    "diff_165": f"{float(df_165):.6f}",
                    "diff_63": f"{float(df_63):.6f}",
                    "tied_min_diff_total": f"{float(min_d):.6f}",
                    "tied_max_diff_total": f"{float(max_d):.6f}",
                })

            tot_d = tot_m_all - tot_s_all
            tot_d165 = tot_m_165 - tot_s_165
            tot_d63 = tot_m_63 - tot_s_63

            # Verify diagonal exact match
            diag_ok = "N/A"
            if (sel, ev) in fp_diag:
                r = fp_diag[(sel, ev)]
                ok = (
                    f"{tot_s_all.numerator}/{tot_s_all.denominator}" == r["lofo_single_exact"]
                    and f"{tot_m_all.numerator}/{tot_m_all.denominator}" == r["lofo_mixed_exact"]
                    and f"{float(tot_d):.6f}" == r["lofo_diff_m_minus_s"]
                )
                diag_ok = "PASS" if ok else "FAIL"
                assert ok, f"Diagonal mismatch on ({sel}, {ev})!"

            cell_results[(sel, ev)] = (tot_s_all, tot_m_all, tot_d, tot_d165, tot_d63, tot_tie_min, tot_tie_max)

            summary_rows.append({
                "select_set": sel,
                "eval_set": ev,
                "n_eval_fams": len(ev_fams),
                "single_eval_total": f"{float(tot_s_all):.6f}",
                "mixed_eval_total": f"{float(tot_m_all):.6f}",
                "diff_total": f"{float(tot_d):.6f}",
                "diff_total_exact": f"{tot_d.numerator}/{tot_d.denominator}",
                "single_eval_165": f"{float(tot_s_165):.6f}",
                "mixed_eval_165": f"{float(tot_m_165):.6f}",
                "diff_165": f"{float(tot_d165):.6f}",
                "diff_165_exact": f"{tot_d165.numerator}/{tot_d165.denominator}",
                "single_eval_63": f"{float(tot_s_63):.6f}",
                "mixed_eval_63": f"{float(tot_m_63):.6f}",
                "diff_63": f"{float(tot_d63):.6f}",
                "diff_63_exact": f"{tot_d63.numerator}/{tot_d63.denominator}",
                "tied_min_diff_total": f"{float(tot_tie_min):.6f}",
                "tied_max_diff_total": f"{float(tot_tie_max):.6f}",
                "tied_min_diff_165": f"{float(tot_tie_min_165):.6f}",
                "tied_max_diff_165": f"{float(tot_tie_max_165):.6f}",
                "tied_min_diff_63": f"{float(tot_tie_min_63):.6f}",
                "tied_max_diff_63": f"{float(tot_tie_max_63):.6f}",
                "m_beats_s_fams": m_wins,
                "s_beats_m_fams": s_wins,
                "tie_fams": ties,
                "tie_folds_s": tie_folds_s,
                "tie_folds_m": tie_folds_m,
                "unique_singles": ";".join(sorted(uniq_s)),
                "unique_mixed": ";".join(sorted(uniq_m)),
                "diagonal_repro_fixedpanel": diag_ok,
            })

            print(f"\n=== SELECT={sel} | EVAL={ev} (diag={diag_ok}) ===")
            print(f"  Total: S={float(tot_s_all):.6f}, M={float(tot_m_all):.6f}, diff={float(tot_d):+.6f} ({tot_d}) [tie {float(tot_tie_min):+.6f}, {float(tot_tie_max):+.6f}]")
            print(f"  Part 165: S={float(tot_s_165):.6f}, M={float(tot_m_165):.6f}, diff={float(tot_d165):+.6f} ({tot_d165})")
            print(f"  Part  63: S={float(tot_s_63):.6f}, M={float(tot_m_63):.6f}, diff={float(tot_d63):+.6f} ({tot_d63})")
            print(f"  Fams W/L/T={m_wins}/{s_wins}/{ties} | Unique S={sorted(uniq_s)} | Unique M={sorted(uniq_m)}")
            for fam, n165, n63, ps, pm, d165, d63, da in sorted(nonzero_fams, key=lambda x: -x[7]):
                print(f"    fam={fam:2d} (165:{n165},63:{n63}): M={pm:11s} vs S={ps:5s} | d165={float(d165):+.4f} d63={float(d63):+.4f} tot={float(da):+.4f}")

    # Clean 2x2 decomposition of selection vs scoring effect
    d_165_165 = cell_results[(165, 165)][2]
    d_165_228 = cell_results[(165, 228)][2]
    d_228_165 = cell_results[(228, 165)][2]
    d_228_228 = cell_results[(228, 228)][2]
    print("\n=== 2x2 EFFECT DECOMPOSITION (total diff: mixed - single) ===")
    print(f"  Total diagonal shift (228,228) - (165,165) = {float(d_228_228 - d_165_165):+.6f} ({d_228_228 - d_165_165})")
    print(f"  Only change SELECTION (eval=165): (228,165) - (165,165) = {float(d_228_165 - d_165_165):+.6f} ({d_228_165 - d_165_165})")
    print(f"  Only change SELECTION (eval=228): (228,228) - (165,228) = {float(d_228_228 - d_165_228):+.6f} ({d_228_228 - d_165_228})")
    print(f"  Only change SCORING   (sel =165): (165,228) - (165,165) = {float(d_165_228 - d_165_165):+.6f} ({d_165_228 - d_165_165})")
    print(f"  Only change SCORING   (sel =228): (228,228) - (228,165) = {float(d_228_228 - d_228_165):+.6f} ({d_228_228 - d_228_165})")

    write_csv("crossselect_summary.csv", summary_rows)
    write_csv("crossselect_folds.csv", fold_rows)
    print(f"\nWrote crossselect_summary.csv ({len(summary_rows)} rows), crossselect_folds.csv ({len(fold_rows)} rows)")


if __name__ == "__main__":
    main()
