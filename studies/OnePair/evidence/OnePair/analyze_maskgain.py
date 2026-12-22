#!/usr/bin/env python3
"""Pure Python stdlib single-item & group ablation on the 63 extra items.

Fixed panel: 13 systems with runs>=4 on all 228 items.
Budget: B=4, Threshold: S>=1 (exact hypergeometric via math.comb + Fraction).
Evaluation set: ALWAYS the 165 positives>0 items (52 families, LOFO).
For every scoring family f, ALWAYS exclude ALL items of family f from the
active selection set. Zero simulation.

Ablations:
  - Baselines: select=165 (-31/15) and select=228 (+2/3) verified vs crossselect
  - Group: select = 165 + tried_fail (trials>0, positives==0)
  - Group: select = 165 + untried (trials==0)
  - Add-one: select = 165 + {x} for each x in 63 extra items
  - Remove-one: select = 228 - {x} for each x in 63 extra items
Also checks training-set tied-top sensitivity [min, max] for every run.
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
    people_meta = {int(r["item"]): (int(r["trials"]), int(r["positives"])) for r in people}
    set_165 = set(items_165)
    items_63 = sorted(it for it in items_228 if it not in set_165)
    tried_fail = sorted(it for it in items_63 if people_meta[it][0] > 0)
    untried = sorted(it for it in items_63 if people_meta[it][0] == 0)
    assert len(items_165) == 165 and len(items_228) == 228 and len(items_63) == 63
    assert len(tried_fail) + len(untried) == 63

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
    return items_165, items_63, items_228, tried_fail, untried, people_meta, fixed_models, obs, item_family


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
    items_165, items_63, items_228, tried_fail, untried, people_meta, models, obs, item_family = load_data()
    singles, mixed = build_schemes(models, 4)
    all_schemes = singles + mixed

    print(f"Extra 63 items: tried_fail={len(tried_fail)}, untried={len(untried)}")

    # Precompute exact per-item success prob P(S>=1)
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

    ev_fams = defaultdict(list)
    for it in items_165:
        ev_fams[item_family[it]].append(it)
    for fam in ev_fams:
        ev_fams[fam].sort()
    ev_fams = dict(sorted(ev_fams.items()))
    ev_fam_set = set(ev_fams.keys())

    # Precompute eval score of every scheme on each of the 52 eval families
    ev_score = {fam: {s: sum((probs[s][it] for it in f_items), Fraction(0)) for s in all_schemes} for fam, f_items in ev_fams.items()}

    # Precompute baseline family-excluded training totals for 165 and 228
    def precompute_sel_train(sel_items):
        sel_by_fam = defaultdict(list)
        for it in sel_items:
            sel_by_fam[item_family[it]].append(it)
        tot = {s: sum((probs[s][it] for it in sel_items), Fraction(0)) for s in all_schemes}
        tr = {}
        for fam in ev_fams:
            ex = sel_by_fam.get(fam, [])
            if ex:
                tr[fam] = {s: tot[s] - sum((probs[s][it] for it in ex), Fraction(0)) for s in all_schemes}
            else:
                tr[fam] = dict(tot)
        return tr

    tr_165 = precompute_sel_train(items_165)
    tr_228 = precompute_sel_train(items_228)

    def eval_from_train_dict(tr_dict, delta_item=None, delta_sign=0):
        """Evaluate LOFO on 165 items; if delta_item is given, add delta_sign*prob[s][delta_item]
        for every scoring family fam != item_family[delta_item]."""
        tot_s = Fraction(0)
        tot_m = Fraction(0)
        tot_min = Fraction(0)
        tot_max = Fraction(0)
        uniq_s = set()
        uniq_m = set()
        tie_fams_s = 0
        tie_fams_m = 0
        d_fam = item_family[delta_item] if delta_item is not None else None
        per_fam_m = {}

        for fam in ev_fams:
            base = tr_dict[fam]
            use_delta = (delta_item is not None and fam != d_fam)

            max_s = None
            tied_s = []
            for s in singles:
                val = base[s] + (delta_sign * probs[s][delta_item] if use_delta else 0)
                if max_s is None or val > max_s:
                    max_s = val
                    tied_s = [s]
                elif val == max_s:
                    tied_s.append(s)
            if len(tied_s) > 1:
                tie_fams_s += 1
            pick_s = tied_s[0]  # singles already sorted by tie_key

            max_m = None
            tied_m = []
            for s in mixed:
                val = base[s] + (delta_sign * probs[s][delta_item] if use_delta else 0)
                if max_m is None or val > max_m:
                    max_m = val
                    tied_m = [s]
                elif val == max_m:
                    tied_m.append(s)
            if len(tied_m) > 1:
                tie_fams_m += 1
            pick_m = tied_m[0]  # mixed already sorted by tie_key

            uniq_s.add(label(pick_s))
            uniq_m.add(label(pick_m))
            per_fam_m[fam] = label(pick_m)

            es = ev_score[fam]
            hs = es[pick_s]
            hm = es[pick_m]
            tot_s += hs
            tot_m += hm

            min_d = min(es[s] for s in tied_m) - max(es[s] for s in tied_s)
            max_d = max(es[s] for s in tied_m) - min(es[s] for s in tied_s)
            tot_min += min_d
            tot_max += max_d

        diff = tot_m - tot_s
        return diff, tot_s, tot_m, tot_min, tot_max, uniq_s, uniq_m, tie_fams_s, tie_fams_m, per_fam_m

    # Verify baselines against crossselect_summary.csv
    b165 = eval_from_train_dict(tr_165)
    b228 = eval_from_train_dict(tr_228)
    print(f"Baseline select=165: diff={float(b165[0]):+.6f} ({b165[0]}) [tie {float(b165[3]):+.6f}, {float(b165[4]):+.6f}]")
    print(f"Baseline select=228: diff={float(b228[0]):+.6f} ({b228[0]}) [tie {float(b228[3]):+.6f}, {float(b228[4]):+.6f}]")
    assert b165[0] == Fraction(-31, 15), f"Unexpected 165 baseline: {b165[0]}"
    assert b228[0] == Fraction(2, 3), f"Unexpected 228 baseline: {b228[0]}"

    # Group ablations
    tr_188 = precompute_sel_train(sorted(items_165 + tried_fail))
    tr_205 = precompute_sel_train(sorted(items_165 + untried))
    g_tf = eval_from_train_dict(tr_188)
    g_un = eval_from_train_dict(tr_205)

    summary_rows = []
    for name, n_sel, res in [
        ("baseline_165", 165, b165),
        ("group_165_plus_tried_fail", 165 + len(tried_fail), g_tf),
        ("group_165_plus_untried", 165 + len(untried), g_un),
        ("baseline_228", 228, b228),
    ]:
        diff, ts, tm, tmin, tmax, us, um, tfs, tfm, _ = res
        summary_rows.append({
            "run": name,
            "n_select": n_sel,
            "single_eval_165": f"{float(ts):.6f}",
            "mixed_eval_165": f"{float(tm):.6f}",
            "diff_m_minus_s": f"{float(diff):.6f}",
            "diff_exact": f"{diff.numerator}/{diff.denominator}",
            "tied_min_diff": f"{float(tmin):.6f}",
            "tied_max_diff": f"{float(tmax):.6f}",
            "tie_fams_s": tfs,
            "tie_fams_m": tfm,
            "unique_singles": ";".join(sorted(us)),
            "unique_mixed": ";".join(sorted(um)),
        })
        print(f"Group {name:26s} (n_sel={n_sel}): diff={float(diff):+.6f} ({diff}) [tie {float(tmin):+.6f}, {float(tmax):+.6f}] S={sorted(us)} M={sorted(um)}")

    # Item-by-item ablations on the 63 extra items
    base165_m = b165[9]
    base228_m = b228[9]
    item_rows = []
    add_flips = []
    rem_flips = []
    add_changed = []
    rem_changed = []

    for it in items_63:
        tr_cnt, pos_cnt = people_meta[it]
        grp = "tried_fail" if tr_cnt > 0 else "untried"
        fam = item_family[it]
        in_165_f = fam in ev_fam_set

        a_res = eval_from_train_dict(tr_165, it, +1)
        r_res = eval_from_train_dict(tr_228, it, -1)

        a_diff, _, _, a_min, a_max, _, a_um, _, a_tfm, a_pfm = a_res
        r_diff, _, _, r_min, r_max, _, r_um, _, r_tfm, r_pfm = r_res

        a_flip = a_diff > 0
        r_flip = r_diff <= 0
        a_chg_fams = sorted(f for f in ev_fams if a_pfm[f] != base165_m[f])
        r_chg_fams = sorted(f for f in ev_fams if r_pfm[f] != base228_m[f])

        if a_flip:
            add_flips.append((it, grp, fam, a_diff, a_min, a_max, a_chg_fams))
        if r_flip:
            rem_flips.append((it, grp, fam, r_diff, r_min, r_max, r_chg_fams))
        if a_chg_fams:
            add_changed.append((it, grp, fam, float(a_diff), len(a_chg_fams)))
        if r_chg_fams:
            rem_changed.append((it, grp, fam, float(r_diff), len(r_chg_fams)))

        item_rows.append({
            "item": it,
            "group": grp,
            "trials": tr_cnt,
            "positives": pos_cnt,
            "family": fam,
            "family_in_165": "YES" if in_165_f else "NO",
            "add_one_diff": f"{float(a_diff):.6f}",
            "add_one_diff_exact": f"{a_diff.numerator}/{a_diff.denominator}",
            "add_one_tie_min": f"{float(a_min):.6f}",
            "add_one_tie_max": f"{float(a_max):.6f}",
            "add_one_tie_fams_m": a_tfm,
            "add_one_flips_gt0": "YES" if a_flip else "NO",
            "add_one_changed_fams": ";".join(str(f) for f in a_chg_fams),
            "add_one_unique_mixed": ";".join(sorted(a_um)),
            "rem_one_diff": f"{float(r_diff):.6f}",
            "rem_one_diff_exact": f"{r_diff.numerator}/{r_diff.denominator}",
            "rem_one_tie_min": f"{float(r_min):.6f}",
            "rem_one_tie_max": f"{float(r_max):.6f}",
            "rem_one_tie_fams_m": r_tfm,
            "rem_one_flips_le0": "YES" if r_flip else "NO",
            "rem_one_changed_fams": ";".join(str(f) for f in r_chg_fams),
            "rem_one_unique_mixed": ";".join(sorted(r_um)),
        })

    print(f"\n=== SINGLE-ITEM ABLATION SUMMARY (63 extra items) ===")
    print(f"Add-one to 165 -> flips >0 (sufficient): {len(add_flips)}/63 (tried_fail={sum(1 for x in add_flips if x[1]=='tried_fail')}, untried={sum(1 for x in add_flips if x[1]=='untried')})")
    for x in add_flips[:15]:
        print(f"  +item {x[0]:3d} ({x[1]:10s}, fam={x[2]:2d}): diff={float(x[3]):+.6f} ({x[3]}) [tie {float(x[4]):+.4f}, {float(x[5]):+.4f}] chg_fams={len(x[6])}")
    if len(add_flips) > 15:
        print(f"  ... ({len(add_flips) - 15} more)")

    print(f"\nRemove-one from 228 -> flips <=0 (necessary): {len(rem_flips)}/63 (tried_fail={sum(1 for x in rem_flips if x[1]=='tried_fail')}, untried={sum(1 for x in rem_flips if x[1]=='untried')})")
    for x in rem_flips:
        print(f"  -item {x[0]:3d} ({x[1]:10s}, fam={x[2]:2d}): diff={float(x[3]):+.6f} ({x[3]}) [tie {float(x[4]):+.4f}, {float(x[5]):+.4f}] chg_fams={len(x[6])}")

    print(f"\nNon-baseline changed-choice counts: add_one={len(add_changed)}/63, rem_one={len(rem_changed)}/63")

    write_csv("maskgain_summary.csv", summary_rows)
    write_csv("maskgain_item_ablation.csv", item_rows)
    print(f"\nWrote maskgain_summary.csv ({len(summary_rows)} rows), maskgain_item_ablation.csv ({len(item_rows)} rows)")


if __name__ == "__main__":
    main()
