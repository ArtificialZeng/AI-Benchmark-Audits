#!/usr/bin/env python3
"""Pure Python stdlib exact combinatorial sensitivity check for S >= 1 across
budgets B in {2, 3, 4} and 4 item sets (each with its own runs>=4 complete panel).

Exact probability of at least 1 success drawing k without replacement from (w, n):
  P(X = 0) = comb(n - w, k) / comb(n, k)   (0 if k > n - w)
  Single (a, B):       p = 1 - P(X_a = 0; k=B)
  Mixed (a,ka)+(b,kb): p = 1 - P(X_a = 0; k=ka) * P(X_b = 0; k=kb)
Independent across systems and items. No simulation.

Evaluates full-data best single vs best mixed and Leave-One-Family-Out (LOFO),
including min and max test difference (mixed - single) across ALL training-set
tied top schemes.
"""

import csv
import itertools
import math
from collections import defaultdict
from fractions import Fraction


def load_data():
    with open("people.csv", encoding="utf-8", newline="") as f:
        people = list(csv.DictReader(f))
    item_sets = {
        "pos_gt_0": sorted(int(r["item"]) for r in people if int(r["positives"]) > 0),
        "pos_ge_2": sorted(int(r["item"]) for r in people if int(r["positives"]) >= 2),
        "all_228": sorted(int(r["item"]) for r in people),
        "trials_gt_0": sorted(int(r["item"]) for r in people if int(r["trials"]) > 0),
    }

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

    return item_sets, all_models, agents, obs, item_family


def p_zero(w, n, k):
    """Exact P(X=0) for X ~ Hypergeometric(n, w, k)."""
    fail = n - w
    if k > fail:
        return Fraction(0)
    return Fraction(math.comb(fail, k), math.comb(n, k))


def build_schemes(models, budget):
    singles = [("single", m, 0, budget, 0) for m in models]
    mixed = []
    for a, b in itertools.combinations(models, 2):
        for ka in range(1, budget):
            kb = budget - ka
            mixed.append(("mixed", a, b, ka, kb))
    return singles, mixed


def label(s):
    kind, a, b, ka, kb = s
    if kind == "single":
        return f"{a}({ka})"
    return f"{a}({ka})+{b}({kb})"


def tie_key(s):
    _, a, b, ka, kb = s
    return (a, b, ka, kb)


def prod_frac(vals):
    r = Fraction(1)
    for v in vals:
        if v == 0:
            return Fraction(0)
        r *= v
    return r


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    item_sets, all_models, agents, obs, item_family = load_data()
    summary_rows = []
    fold_rows = []

    for set_name in ["pos_gt_0", "pos_ge_2", "all_228", "trials_gt_0"]:
        items = item_sets[set_name]
        models = [m for m in all_models if all((m, it) in obs and obs[(m, it)][1] >= 4 for it in items)]
        families = defaultdict(list)
        for it in items:
            families[item_family[it]].append(it)
        for fam in families:
            families[fam].sort()
        idx_map = {it: i for i, it in enumerate(items)}

        # Precompute p_zero[(m, k)] -> list aligned with items
        pz = {}
        for m in models:
            for k in (1, 2, 3, 4):
                pz[(m, k)] = [p_zero(obs[(m, it)][0], obs[(m, it)][1], k) for it in items]

        for budget in (2, 3, 4):
            singles, mixed = build_schemes(models, budget)
            probs = {}
            full_exp = {}
            full_all = {}
            for s in singles:
                _, a, _, ka, _ = s
                ps = [Fraction(1) - pz[(a, ka)][i] for i in range(len(items))]
                probs[s] = ps
                full_exp[s] = sum(ps, Fraction(0))
                full_all[s] = prod_frac(ps)
            for s in mixed:
                _, a, b, ka, kb = s
                ps = [Fraction(1) - pz[(a, ka)][i] * pz[(b, kb)][i] for i in range(len(items))]
                probs[s] = ps
                full_exp[s] = sum(ps, Fraction(0))
                full_all[s] = prod_frac(ps)

            best_s = min(singles, key=lambda s: (-full_exp[s], tie_key(s)))
            best_m = min(mixed, key=lambda s: (-full_exp[s], tie_key(s)))
            full_diff = full_exp[best_m] - full_exp[best_s]

            # LOFO
            lofo_s_exp = Fraction(0)
            lofo_m_exp = Fraction(0)
            lofo_tie_min_diff = Fraction(0)
            lofo_tie_max_diff = Fraction(0)
            lofo_m_wins = 0
            lofo_s_wins = 0
            lofo_ties = 0
            tie_folds_s = 0
            tie_folds_m = 0
            uniq_s = set()
            uniq_m = set()

            for fam, f_items in sorted(families.items()):
                f_idxs = [idx_map[it] for it in f_items]

                s_tr = {}
                s_ho = {}
                for s in singles:
                    h = sum((probs[s][i] for i in f_idxs), Fraction(0))
                    s_tr[s] = full_exp[s] - h
                    s_ho[s] = h
                max_s_tr = max(s_tr.values())
                tied_s = sorted((s for s in singles if s_tr[s] == max_s_tr), key=tie_key)
                pick_s = tied_s[0]
                if len(tied_s) > 1:
                    tie_folds_s += 1

                m_tr = {}
                m_ho = {}
                for s in mixed:
                    h = sum((probs[s][i] for i in f_idxs), Fraction(0))
                    m_tr[s] = full_exp[s] - h
                    m_ho[s] = h
                max_m_tr = max(m_tr.values())
                tied_m = sorted((s for s in mixed if m_tr[s] == max_m_tr), key=tie_key)
                pick_m = tied_m[0]
                if len(tied_m) > 1:
                    tie_folds_m += 1

                uniq_s.add(label(pick_s))
                uniq_m.add(label(pick_m))

                ho_s = s_ho[pick_s]
                ho_m = m_ho[pick_m]
                diff_f = ho_m - ho_s

                s_ho_tied_min = min(s_ho[s] for s in tied_s)
                s_ho_tied_max = max(s_ho[s] for s in tied_s)
                m_ho_tied_min = min(m_ho[s] for s in tied_m)
                m_ho_tied_max = max(m_ho[s] for s in tied_m)
                # Across all (tied_m, tied_s): min(m - s) = min(m) - max(s), max(m - s) = max(m) - min(s)
                fold_min_diff = m_ho_tied_min - s_ho_tied_max
                fold_max_diff = m_ho_tied_max - s_ho_tied_min

                lofo_s_exp += ho_s
                lofo_m_exp += ho_m
                lofo_tie_min_diff += fold_min_diff
                lofo_tie_max_diff += fold_max_diff

                if diff_f > 0:
                    lofo_m_wins += 1
                elif diff_f < 0:
                    lofo_s_wins += 1
                else:
                    lofo_ties += 1

                fold_rows.append({
                    "item_set": set_name,
                    "budget": budget,
                    "family": fam,
                    "n_test": len(f_items),
                    "single_picked": label(pick_s),
                    "single_tied_count": len(tied_s),
                    "single_train_exp": f"{float(max_s_tr):.6f}",
                    "single_test_exp": f"{float(ho_s):.6f}",
                    "mixed_picked": label(pick_m),
                    "mixed_tied_count": len(tied_m),
                    "mixed_train_exp": f"{float(max_m_tr):.6f}",
                    "mixed_test_exp": f"{float(ho_m):.6f}",
                    "test_diff_m_minus_s": f"{float(diff_f):.6f}",
                    "tied_min_diff_m_minus_s": f"{float(fold_min_diff):.6f}",
                    "tied_max_diff_m_minus_s": f"{float(fold_max_diff):.6f}",
                })

            lofo_diff = lofo_m_exp - lofo_s_exp
            reversed_flag = (lofo_diff > 0)
            summary_rows.append({
                "item_set": set_name,
                "n_items": len(items),
                "n_families": len(families),
                "n_complete_models": len(models),
                "complete_models": ";".join(str(m) for m in models),
                "budget": budget,
                "n_single_schemes": len(singles),
                "n_mixed_schemes": len(mixed),
                "full_best_single": label(best_s),
                "full_best_single_exp": f"{float(full_exp[best_s]):.6f}",
                "full_best_single_exact": f"{full_exp[best_s].numerator}/{full_exp[best_s].denominator}",
                "full_best_single_all_pct": f"{float(full_all[best_s])*100:.6f}",
                "full_best_mixed": label(best_m),
                "full_best_mixed_exp": f"{float(full_exp[best_m]):.6f}",
                "full_best_mixed_exact": f"{full_exp[best_m].numerator}/{full_exp[best_m].denominator}",
                "full_best_mixed_all_pct": f"{float(full_all[best_m])*100:.6f}",
                "full_diff_m_minus_s": f"{float(full_diff):.6f}",
                "lofo_single_exp": f"{float(lofo_s_exp):.6f}",
                "lofo_single_exact": f"{lofo_s_exp.numerator}/{lofo_s_exp.denominator}",
                "lofo_mixed_exp": f"{float(lofo_m_exp):.6f}",
                "lofo_mixed_exact": f"{lofo_m_exp.numerator}/{lofo_m_exp.denominator}",
                "lofo_diff_m_minus_s": f"{float(lofo_diff):.6f}",
                "lofo_tied_min_diff": f"{float(lofo_tie_min_diff):.6f}",
                "lofo_tied_max_diff": f"{float(lofo_tie_max_diff):.6f}",
                "lofo_m_beats_s": lofo_m_wins,
                "lofo_s_beats_m": lofo_s_wins,
                "lofo_ties": lofo_ties,
                "lofo_tie_folds_s": tie_folds_s,
                "lofo_tie_folds_m": tie_folds_m,
                "lofo_unique_singles": ";".join(sorted(uniq_s)),
                "lofo_unique_mixed": ";".join(sorted(uniq_m)),
                "reversal_mixed_beats_single": "YES" if reversed_flag else "NO",
            })

            tag = " [REVERSAL: MIXED > SINGLE]" if reversed_flag else ""
            print(
                f"{set_name:11s} (n={len(items):3d}, f={len(families):2d}, m={len(models):2d}) B={budget} | "
                f"Full: S={label(best_s)}({float(full_exp[best_s]):.4f}) M={label(best_m)}({float(full_exp[best_m]):.4f}) d={float(full_diff):+.4f} | "
                f"LOFO: S={float(lofo_s_exp):.4f} M={float(lofo_m_exp):.4f} d={float(lofo_diff):+.4f} "
                f"[tie {float(lofo_tie_min_diff):+.4f}, {float(lofo_tie_max_diff):+.4f}] W/L/T={lofo_m_wins}/{lofo_s_wins}/{lofo_ties}{tag}"
            )

    write_csv("budgetshift_summary.csv", summary_rows)
    write_csv("budgetshift_lofo_folds.csv", fold_rows)
    print(f"\nWrote budgetshift_summary.csv ({len(summary_rows)} rows), budgetshift_lofo_folds.csv ({len(fold_rows)} rows)")


if __name__ == "__main__":
    main()
