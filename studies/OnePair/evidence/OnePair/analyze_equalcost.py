#!/usr/bin/env python3
"""Pure Python stdlib exact combinatorial equal-budget (4 draws/task) analysis.

Compares on the 165 people.csv positives>0 tasks and 15 complete systems (runs>=4):
  - Single (4+0): 15 schemes
  - Mixed  (2+2): 105 schemes (a < b)
  - Mixed  (1+3 / 3+1): 210 schemes (a < b, k_a in {1, 3})
Total: 330 schemes. Exact hypergeometric convolution using math.comb + Fraction.
No simulation. Evaluates thresholds S >= 1, S >= 2, S >= 3.
Also runs Leave-One-Family-Out (LOFO) selection by max expected covered tasks.
"""

import csv
import itertools
import math
from collections import defaultdict
from fractions import Fraction


def load_data():
    with open("people.csv", encoding="utf-8", newline="") as f:
        pos_items = sorted(int(r["item"]) for r in csv.DictReader(f) if int(r["positives"]) > 0)
    pos_set = set(pos_items)

    agents = {}
    with open("agents.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            agents[int(r["model"])] = r["name"]

    obs = {}
    item_family = {}
    with open("results.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            it = int(r["item"])
            if it not in pos_set:
                continue
            m = int(r["model"])
            w = int(r["wins"])
            n = int(r["runs"])
            fam = int(r["family"])
            if (m, it) in obs:
                raise ValueError(f"Duplicate (model={m}, item={it})")
            obs[(m, it)] = (w, n)
            if it in item_family and item_family[it] != fam:
                raise ValueError(f"Item {it} multi-family")
            item_family[it] = fam

    complete_models = []
    for m in sorted(agents.keys()):
        if all((m, it) in obs and obs[(m, it)][1] >= 4 for it in pos_items):
            complete_models.append(m)

    assert len(pos_items) == 165, f"Expected 165 items, got {len(pos_items)}"
    assert len(complete_models) == 15, f"Expected 15 complete models, got {len(complete_models)}"

    families = defaultdict(list)
    for it in pos_items:
        families[item_family[it]].append(it)
    for fam in families:
        families[fam].sort()

    return pos_items, complete_models, agents, obs, item_family, dict(sorted(families.items()))


def hyper_pmf(w, n, k):
    """Exact PMF dict x -> Fraction for X ~ Hypergeometric(n, w, k)."""
    denom = math.comb(n, k)
    pmf = {}
    lo = max(0, k - (n - w))
    hi = min(k, w)
    for x in range(lo, hi + 1):
        pmf[x] = Fraction(math.comb(w, x) * math.comb(n - w, k - x), denom)
    return pmf


def build_single_pmfs(pos_items, models, obs):
    """pmfs[(m, k, it)] = dict x -> Fraction for k in (1,2,3,4)."""
    pmfs = {}
    for m in models:
        for it in pos_items:
            w, n = obs[(m, it)]
            for k in (1, 2, 3, 4):
                pmfs[(m, k, it)] = hyper_pmf(w, n, k)
    return pmfs


def scheme_probs_per_item(scheme, pos_items, pmfs):
    """Return dict c in (1,2,3) -> list of exact Fractions (aligned with pos_items)."""
    kind, a, b, ka, kb = scheme
    out = {1: [], 2: [], 3: []}
    if kind == "single":
        for it in pos_items:
            pa = pmfs[(a, 4, it)]
            for c in (1, 2, 3):
                out[c].append(sum((p for x, p in pa.items() if x >= c), Fraction(0)))
    else:
        for it in pos_items:
            pa = pmfs[(a, ka, it)]
            pb = pmfs[(b, kb, it)]
            p_ge = {1: Fraction(0), 2: Fraction(0), 3: Fraction(0)}
            for xa, pra in pa.items():
                for xb, prb in pb.items():
                    s = xa + xb
                    if s >= 1:
                        pr = pra * prb
                        p_ge[1] += pr
                        if s >= 2:
                            p_ge[2] += pr
                            if s >= 3:
                                p_ge[3] += pr
            for c in (1, 2, 3):
                out[c].append(p_ge[c])
    return out


def build_schemes(models):
    """Canonical tuple: (kind, a, b, ka, kb). For single: b=0, ka=4, kb=0. For mixed: a<b."""
    schemes = []
    for m in models:
        schemes.append(("single", m, 0, 4, 0))
    for a, b in itertools.combinations(models, 2):
        schemes.append(("mixed", a, b, 2, 2))
        schemes.append(("mixed", a, b, 1, 3))
        schemes.append(("mixed", a, b, 3, 1))
    return schemes


def scheme_label(scheme):
    kind, a, b, ka, kb = scheme
    if kind == "single":
        return f"{a}(4)"
    return f"{a}({ka})+{b}({kb})"


def scheme_tie_key(scheme):
    """Deterministic tie-break: smallest numeric id(s) and allocation order."""
    kind, a, b, ka, kb = scheme
    return (a, b, ka, kb)


def prod_frac(fracs):
    res = Fraction(1)
    for f in fracs:
        if f == 0:
            return Fraction(0)
        res *= f
    return res


def rank_map(values, higher_better=True):
    """Standard competition ranking (1,1,3,...)."""
    sorted_vals = sorted(set(values), reverse=higher_better)
    pos = {}
    for v in values:
        pos[v] = 0
    counts = defaultdict(int)
    for v in values:
        counts[v] += 1
    r = 1
    for v in sorted_vals:
        pos[v] = r
        r += counts[v]
    return [pos[v] for v in values]


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    pos_items, models, agents, obs, item_family, families = load_data()
    idx_map = {it: i for i, it in enumerate(pos_items)}
    pmfs = build_single_pmfs(pos_items, models, obs)
    schemes = build_schemes(models)

    print(f"Items (positives>0): {len(pos_items)}, Complete models (runs>=4): {len(models)}")
    print(f"Schemes: {len(schemes)} (15 single + 105 [2+2] + 210 [1+3/3+1])")
    print(f"Families (LOFO folds): {len(families)}")

    # Precompute exact per-item probabilities for all schemes and c in (1,2,3)
    s_probs = {}
    for s in schemes:
        s_probs[s] = scheme_probs_per_item(s, pos_items, pmfs)

    # Full-data exact metrics
    full_exp = {c: {} for c in (1, 2, 3)}
    full_all = {c: {} for c in (1, 2, 3)}
    for s in schemes:
        for c in (1, 2, 3):
            ps = s_probs[s][c]
            full_exp[c][s] = sum(ps, Fraction(0))
            full_all[c][s] = prod_frac(ps)

    # Ranks for all schemes (wide CSV)
    ranks_exp = {c: rank_map([full_exp[c][s] for s in schemes], True) for c in (1, 2, 3)}
    ranks_all = {c: rank_map([full_all[c][s] for s in schemes], True) for c in (1, 2, 3)}

    all_scheme_rows = []
    for i, s in enumerate(schemes):
        kind, a, b, ka, kb = s
        alloc = "4+0" if kind == "single" else f"{ka}+{kb}"
        row = {
            "scheme": scheme_label(s),
            "kind": kind,
            "alloc": alloc,
            "model_a": a,
            "name_a": agents[a],
            "model_b": b if kind == "mixed" else "",
            "name_b": agents[b] if kind == "mixed" else "",
            "ka": ka,
            "kb": kb,
        }
        for c in (1, 2, 3):
            e = full_exp[c][s]
            p = full_all[c][s]
            row[f"rank_exp_c{c}"] = ranks_exp[c][i]
            row[f"exp_c{c}"] = f"{float(e):.6f}"
            row[f"exp_c{c}_exact"] = f"{e.numerator}/{e.denominator}"
            row[f"rank_all_c{c}"] = ranks_all[c][i]
            row[f"all_c{c}_pct"] = f"{float(p)*100:.6f}"
            row[f"all_c{c}_exact"] = f"{p.numerator}/{p.denominator}"
        all_scheme_rows.append(row)

    # Sort by c>=1 exp desc, then tie key
    all_scheme_rows.sort(key=lambda r: (r["rank_exp_c1"], r["model_a"], r["model_b"] or 0, r["ka"]))
    write_csv("equalcost_all_schemes.csv", all_scheme_rows)

    single_schemes = [s for s in schemes if s[0] == "single"]
    mixed_schemes = [s for s in schemes if s[0] == "mixed"]

    summary_rows = []
    lofo_rows = []

    for c in (1, 2, 3):
        best_single = min(single_schemes, key=lambda s: (-full_exp[c][s], scheme_tie_key(s)))
        best_mixed = min(mixed_schemes, key=lambda s: (-full_exp[c][s], scheme_tie_key(s)))
        best_all = min(schemes, key=lambda s: (-full_exp[c][s], scheme_tie_key(s)))

        bs_all_p = min(single_schemes, key=lambda s: (-full_all[c][s], scheme_tie_key(s)))
        bm_all_p = min(mixed_schemes, key=lambda s: (-full_all[c][s], scheme_tie_key(s)))

        pos_all_single = sum(1 for s in single_schemes if full_all[c][s] > 0)
        pos_all_mixed = sum(1 for s in mixed_schemes if full_all[c][s] > 0)

        diff_exp = full_exp[c][best_mixed] - full_exp[c][best_single]
        diff_all = full_all[c][best_mixed] - full_all[c][best_single]

        # Largest impact items between full-data best mixed and best single
        item_diffs = []
        for idx, it in enumerate(pos_items):
            d = s_probs[best_mixed][c][idx] - s_probs[best_single][c][idx]
            if d != 0:
                item_diffs.append((it, item_family[it], d, s_probs[best_mixed][c][idx], s_probs[best_single][c][idx]))
        item_diffs.sort(key=lambda x: (-abs(x[2]), x[0]))

        # LOFO validation
        lofo_s_exp = Fraction(0)
        lofo_m_exp = Fraction(0)
        lofo_s_all_prod = Fraction(1)
        lofo_m_all_prod = Fraction(1)
        lofo_m_beats_s = 0
        lofo_s_beats_m = 0
        lofo_ties = 0
        lofo_single_set = set()
        lofo_mixed_set = set()
        counterexamples = []

        for fam, f_items in sorted(families.items()):
            f_idxs = [idx_map[it] for it in f_items]
            # Training exp = full_exp - holdout_exp
            def split_exp(s):
                h = sum((s_probs[s][c][idx] for idx in f_idxs), Fraction(0))
                return full_exp[c][s] - h, h

            best_s_fold = None
            best_s_key = None
            best_s_hold = None
            for s in single_schemes:
                tr, ho = split_exp(s)
                k = (-tr, scheme_tie_key(s))
                if best_s_key is None or k < best_s_key:
                    best_s_key = k
                    best_s_fold = s
                    best_s_hold = ho

            best_m_fold = None
            best_m_key = None
            best_m_hold = None
            for s in mixed_schemes:
                tr, ho = split_exp(s)
                k = (-tr, scheme_tie_key(s))
                if best_m_key is None or k < best_m_key:
                    best_m_key = k
                    best_m_fold = s
                    best_m_hold = ho

            lofo_single_set.add(scheme_label(best_s_fold))
            lofo_mixed_set.add(scheme_label(best_m_fold))

            s_hold_all = prod_frac([s_probs[best_s_fold][c][idx] for idx in f_idxs])
            m_hold_all = prod_frac([s_probs[best_m_fold][c][idx] for idx in f_idxs])

            lofo_s_exp += best_s_hold
            lofo_m_exp += best_m_hold
            lofo_s_all_prod *= s_hold_all
            lofo_m_all_prod *= m_hold_all

            diff_f = best_m_hold - best_s_hold
            if diff_f > 0:
                lofo_m_beats_s += 1
            elif diff_f < 0:
                lofo_s_beats_m += 1
                counterexamples.append((fam, len(f_items), scheme_label(best_m_fold), float(best_m_hold), scheme_label(best_s_fold), float(best_s_hold), float(diff_f)))
            else:
                lofo_ties += 1

            lofo_rows.append({
                "threshold": f"c>={c}",
                "family": fam,
                "n_test": len(f_items),
                "test_items": ";".join(str(x) for x in f_items),
                "single_picked": scheme_label(best_s_fold),
                "single_train_exp": f"{float(-best_s_key[0]):.6f}",
                "single_test_exp": f"{float(best_s_hold):.6f}",
                "single_test_exp_exact": f"{best_s_hold.numerator}/{best_s_hold.denominator}",
                "single_test_all_pct": f"{float(s_hold_all)*100:.6f}",
                "mixed_picked": scheme_label(best_m_fold),
                "mixed_train_exp": f"{float(-best_m_key[0]):.6f}",
                "mixed_test_exp": f"{float(best_m_hold):.6f}",
                "mixed_test_exp_exact": f"{best_m_hold.numerator}/{best_m_hold.denominator}",
                "mixed_test_all_pct": f"{float(m_hold_all)*100:.6f}",
                "test_diff_mixed_minus_single": f"{float(diff_f):.6f}",
                "test_diff_exact": f"{diff_f.numerator}/{diff_f.denominator}",
            })

        summary_rows.append({
            "threshold": f"c>={c}",
            "full_best_overall": scheme_label(best_all),
            "full_best_single": scheme_label(best_single),
            "full_best_single_name": agents[best_single[1]],
            "full_best_single_exp": f"{float(full_exp[c][best_single]):.6f}",
            "full_best_single_exp_exact": f"{full_exp[c][best_single].numerator}/{full_exp[c][best_single].denominator}",
            "full_best_single_all_pct": f"{float(full_all[c][best_single])*100:.6f}",
            "full_best_single_all_exact": f"{full_all[c][best_single].numerator}/{full_all[c][best_single].denominator}",
            "full_best_mixed": scheme_label(best_mixed),
            "full_best_mixed_exp": f"{float(full_exp[c][best_mixed]):.6f}",
            "full_best_mixed_exp_exact": f"{full_exp[c][best_mixed].numerator}/{full_exp[c][best_mixed].denominator}",
            "full_best_mixed_all_pct": f"{float(full_all[c][best_mixed])*100:.6f}",
            "full_best_mixed_all_exact": f"{full_all[c][best_mixed].numerator}/{full_all[c][best_mixed].denominator}",
            "full_diff_exp_m_minus_s": f"{float(diff_exp):.6f}",
            "full_diff_all_pct_m_minus_s": f"{float(diff_all)*100:.6f}",
            "pos_all_single_count": pos_all_single,
            "pos_all_mixed_count": pos_all_mixed,
            "lofo_single_exp_total": f"{float(lofo_s_exp):.6f}",
            "lofo_single_exp_exact": f"{lofo_s_exp.numerator}/{lofo_s_exp.denominator}",
            "lofo_single_all_pct": f"{float(lofo_s_all_prod)*100:.6f}",
            "lofo_mixed_exp_total": f"{float(lofo_m_exp):.6f}",
            "lofo_mixed_exp_exact": f"{lofo_m_exp.numerator}/{lofo_m_exp.denominator}",
            "lofo_mixed_all_pct": f"{float(lofo_m_all_prod)*100:.6f}",
            "lofo_diff_exp_m_minus_s": f"{float(lofo_m_exp - lofo_s_exp):.6f}",
            "lofo_m_beats_s_folds": lofo_m_beats_s,
            "lofo_s_beats_m_folds": lofo_s_beats_m,
            "lofo_tie_folds": lofo_ties,
            "lofo_unique_singles": ";".join(sorted(lofo_single_set)),
            "lofo_unique_mixed": ";".join(sorted(lofo_mixed_set)),
        })

        print(f"\n=== THRESHOLD c >= {c} ===")
        print(f"  Best Single: {scheme_label(best_single)} ({agents[best_single[1]]}) | E={float(full_exp[c][best_single]):.6f} ({full_exp[c][best_single]}) | P(all)={float(full_all[c][best_single])*100:.6f}%")
        print(f"  Best Mixed : {scheme_label(best_mixed)} | E={float(full_exp[c][best_mixed]):.6f} ({full_exp[c][best_mixed]}) | P(all)={float(full_all[c][best_mixed])*100:.6f}%")
        print(f"  Full diff (Mixed-Single): E={float(diff_exp):+.6f} | P(all)={float(diff_all)*100:+.6f}% | pos_all(S/M)={pos_all_single}/{pos_all_mixed}")
        print(f"  Best P(all) Single: {scheme_label(bs_all_p)} ({float(full_all[c][bs_all_p])*100:.6f}%) | Best P(all) Mixed: {scheme_label(bm_all_p)} ({float(full_all[c][bm_all_p])*100:.6f}%)")
        print(f"  Top 5 overall by E[covered]:")
        top5 = sorted(schemes, key=lambda s: (-full_exp[c][s], scheme_tie_key(s)))[:5]
        for idx, s in enumerate(top5, 1):
            print(f"    #{idx} {scheme_label(s):12s} | E={float(full_exp[c][s]):.6f} | P(all)={float(full_all[c][s])*100:.6f}%")
        print(f"  LOFO totals: Single E={float(lofo_s_exp):.6f} ({float(lofo_s_all_prod)*100:.6f}%) | Mixed E={float(lofo_m_exp):.6f} ({float(lofo_m_all_prod)*100:.6f}%) | diff={float(lofo_m_exp-lofo_s_exp):+.6f}")
        print(f"  LOFO folds: mixed>single={lofo_m_beats_s}, single>mixed={lofo_s_beats_m}, tie={lofo_ties}")
        print(f"  LOFO unique singles: {sorted(lofo_single_set)}")
        print(f"  LOFO unique mixed  : {sorted(lofo_mixed_set)}")
        if counterexamples:
            print(f"  LOFO counterexamples (single > mixed):")
            for ce in counterexamples:
                print(f"    fam={ce[0]} (n={ce[1]}): mixed {ce[2]}={ce[3]:.4f} < single {ce[4]}={ce[5]:.4f} (diff={ce[6]:+.4f})")
        print(f"  Top impact items (best_mixed - best_single):")
        for it, fam, d, pm, ps in item_diffs[:5]:
            print(f"    item {it:3d} (fam {fam:2d}): mixed={float(pm):.4f}, single={float(ps):.4f}, diff={float(d):+.4f} ({d})")

    write_csv("equalcost_summary.csv", summary_rows)
    write_csv("equalcost_lofo_folds.csv", lofo_rows)
    print("\nWrote equalcost_summary.csv, equalcost_all_schemes.csv, equalcost_lofo_folds.csv")


if __name__ == "__main__":
    main()
