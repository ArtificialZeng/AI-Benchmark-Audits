#!/usr/bin/env python3
"""Pure Python stdlib exact integer fixed-point enumeration of all C(63,2)=1,953
two-item additions (165 + {x,y}) and two-item removals (228 - {x,y}) among the
63 extra items.

Fixed panel: 13 systems with runs>=4 on all 228 items.
Budget: B=4, Threshold: S>=1. Eval set: ALWAYS 165 positives>0 items (52 fams, LOFO).
Zero simulation; exact integer arithmetic scaled by LCM of all denominators.
Exact candidate pruning guarantees zero loss of optimal or tied-optimal schemes.
"""

import csv
import itertools
import math
from collections import Counter, defaultdict
from fractions import Fraction


def load_data():
    with open("people.csv", encoding="utf-8", newline="") as f:
        people = list(csv.DictReader(f))
    items_165 = sorted(int(r["item"]) for r in people if int(r["positives"]) > 0)
    items_228 = sorted(int(r["item"]) for r in people)
    people_meta = {int(r["item"]): (int(r["trials"]), int(r["positives"])) for r in people}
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
            obs[(m, it)] = (w, n)
            item_family[it] = fam

    fixed_models = [m for m in all_models if all((m, it) in obs and obs[(m, it)][1] >= 4 for it in items_228)]
    assert len(fixed_models) == 13
    return items_165, items_63, items_228, people_meta, fixed_models, obs, item_family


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


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    items_165, items_63, items_228, people_meta, models, obs, item_family = load_data()
    singles, mixed = build_schemes(models, 4)
    n_s = len(singles)
    n_m = len(mixed)
    all_schemes = singles + mixed
    n_all = len(all_schemes)

    # Exact Fractions per (scheme_idx, item)
    pz = {}
    for m in models:
        for k in (1, 2, 3, 4):
            pz[(m, k)] = {it: p_zero(obs[(m, it)][0], obs[(m, it)][1], k) for it in items_228}

    denoms = set()
    probs_f = []
    for s in all_schemes:
        kind, a, b, ka, kb = s
        if kind == "single":
            d = {it: Fraction(1) - pz[(a, ka)][it] for it in items_228}
        else:
            d = {it: Fraction(1) - pz[(a, ka)][it] * pz[(b, kb)][it] for it in items_228}
        for v in d.values():
            denoms.add(v.denominator)
        probs_f.append(d)

    SCALE = math.lcm(*denoms)
    print(f"Exact integer fixed-point SCALE (LCM) = {SCALE} ({len(str(SCALE))} digits)")

    # Integer probabilities: p_int[it][si]
    p_int = {it: [probs_f[si][it].numerator * (SCALE // probs_f[si][it].denominator) for si in range(n_all)] for it in items_228}

    ev_fams = defaultdict(list)
    for it in items_165:
        ev_fams[item_family[it]].append(it)
    ev_fam_list = sorted(ev_fams.keys())
    n_fams = len(ev_fam_list)

    # Eval scores per fam: ev_sc[fi][si]
    ev_sc = [[sum(p_int[it][si] for it in ev_fams[fam]) for si in range(n_all)] for fi, fam in enumerate(ev_fam_list)]

    def make_train_base(sel_items):
        sel_by_fam = defaultdict(list)
        for it in sel_items:
            sel_by_fam[item_family[it]].append(it)
        tot = [sum(p_int[it][si] for it in sel_items) for si in range(n_all)]
        tr = []
        for fam in ev_fam_list:
            ex = sel_by_fam.get(fam, [])
            if ex:
                tr.append([tot[si] - sum(p_int[it][si] for it in ex) for si in range(n_all)])
            else:
                tr.append(list(tot))
        return tr

    tr_165 = make_train_base(items_165)
    tr_228 = make_train_base(items_228)

    # Exact candidate pruning per (base, fam) with max 2-item perturbation = 2*SCALE
    MAX_DELTA = 2 * SCALE

    def build_pruned(tr_base):
        cand_s = []
        cand_m = []
        for fi in range(n_fams):
            row = tr_base[fi]
            ms = max(row[:n_s])
            mm = max(row[n_s:])
            cand_s.append([si for si in range(n_s) if row[si] + MAX_DELTA >= ms])
            cand_m.append([si for si in range(n_s, n_all) if row[si] + MAX_DELTA >= mm])
        return cand_s, cand_m

    cs_165, cm_165 = build_pruned(tr_165)
    cs_228, cm_228 = build_pruned(tr_228)

    print(f"Avg pruned candidates (add2): single={sum(len(x) for x in cs_165)/n_fams:.2f}/{n_s}, mixed={sum(len(x) for x in cm_165)/n_fams:.2f}/{n_m}")
    print(f"Avg pruned candidates (rem2): single={sum(len(x) for x in cs_228)/n_fams:.2f}/{n_s}, mixed={sum(len(x) for x in cm_228)/n_fams:.2f}/{n_m}")

    # Fast exact evaluator for a pair (x, y) with sign in (+1, -1)
    # Note: caches (fam, x, y) is unnecessary since we iterate per pair across 52 fams.
    def eval_pair(tr_base, cand_s, cand_m, x, y, sign, base_m_picks=None):
        fx = item_family[x]
        fy = item_family[y]
        px = p_int[x]
        py = p_int[y]
        tot_d = 0
        tot_min = 0
        tot_max = 0
        tie_fams_m = 0
        changed_fams = []
        uniq_m = set()

        for fi in range(n_fams):
            fam = ev_fam_list[fi]
            row = tr_base[fi]
            use_x = (fam != fx)
            use_y = (fam != fy)
            es = ev_sc[fi]

            # Best single(s)
            cs = cand_s[fi]
            if not use_x and not use_y:
                max_s = None
                tied_s = []
                for si in cs:
                    v = row[si]
                    if max_s is None or v > max_s:
                        max_s = v
                        tied_s = [si]
                    elif v == max_s:
                        tied_s.append(si)
            else:
                max_s = None
                tied_s = []
                for si in cs:
                    v = row[si]
                    if use_x:
                        v += sign * px[si]
                    if use_y:
                        v += sign * py[si]
                    if max_s is None or v > max_s:
                        max_s = v
                        tied_s = [si]
                    elif v == max_s:
                        tied_s.append(si)

            # Best mixed
            cm = cand_m[fi]
            if not use_x and not use_y:
                max_m = None
                tied_m = []
                for si in cm:
                    v = row[si]
                    if max_m is None or v > max_m:
                        max_m = v
                        tied_m = [si]
                    elif v == max_m:
                        tied_m.append(si)
            else:
                max_m = None
                tied_m = []
                for si in cm:
                    v = row[si]
                    if use_x:
                        v += sign * px[si]
                    if use_y:
                        v += sign * py[si]
                    if max_m is None or v > max_m:
                        max_m = v
                        tied_m = [si]
                    elif v == max_m:
                        tied_m.append(si)

            pick_s = tied_s[0]
            pick_m = tied_m[0]
            if len(tied_m) > 1:
                tie_fams_m += 1
            uniq_m.add(pick_m)
            if base_m_picks is not None and pick_m != base_m_picks[fi]:
                changed_fams.append(fam)

            tot_d += es[pick_m] - es[pick_s]
            if len(tied_m) == 1 and len(tied_s) == 1:
                d_f = es[pick_m] - es[pick_s]
                tot_min += d_f
                tot_max += d_f
            else:
                m_vals = [es[si] for si in tied_m]
                s_vals = [es[si] for si in tied_s]
                tot_min += min(m_vals) - max(s_vals)
                tot_max += max(m_vals) - min(s_vals)

        return tot_d, tot_min, tot_max, tie_fams_m, changed_fams, uniq_m

    # Verify baselines (use dummy excluded items? no, compute directly)
    def get_base_picks(tr_base, cand_s, cand_m):
        picks_s = []
        picks_m = []
        tot_d = 0
        for fi in range(n_fams):
            row = tr_base[fi]
            ps = max(cand_s[fi], key=lambda si: (row[si], -si))
            pm = max(cand_m[fi], key=lambda si: (row[si], -si))
            picks_s.append(ps)
            picks_m.append(pm)
            tot_d += ev_sc[fi][pm] - ev_sc[fi][ps]
        return tot_d, picks_s, picks_m

    b165_d, _, b165_pm = get_base_picks(tr_165, cs_165, cm_165)
    b228_d, _, b228_pm = get_base_picks(tr_228, cs_228, cm_228)
    assert Fraction(b165_d, SCALE) == Fraction(-31, 15)
    assert Fraction(b228_d, SCALE) == Fraction(2, 3)
    print(f"Verified baselines: 165={Fraction(b165_d, SCALE)}, 228={Fraction(b228_d, SCALE)}")

    all_pairs = list(itertools.combinations(items_63, 2))
    print(f"Enumerating {len(all_pairs)} unordered pairs for add2 and rem2...")

    def grp(it):
        return "tried_fail" if people_meta[it][0] > 0 else "untried"

    # ADD-TWO enumeration
    add_rows = []
    add_no71_pos = []
    add_all_pos = 0
    add_all_max_pos = 0
    add_all_min_pos = 0
    add_no71_max_pos = 0
    add_no71_min_pos = 0
    add_no71_fam_cnt = Counter()

    for x, y in all_pairs:
        d, dmin, dmax, tfm, chg, um = eval_pair(tr_165, cs_165, cm_165, x, y, +1, b165_pm)
        has71 = (x == 71 or y == 71)
        if d > 0:
            add_all_pos += 1
        if dmax > 0:
            add_all_max_pos += 1
        if dmin > 0:
            add_all_min_pos += 1
        if not has71:
            if d > 0:
                add_no71_pos.append((x, y, grp(x), grp(y), d, dmin, dmax, chg, um))
                for f in chg:
                    add_no71_fam_cnt[f] += 1
            if dmax > 0:
                add_no71_max_pos += 1
            if dmin > 0:
                add_no71_min_pos += 1

        fd = Fraction(d, SCALE)
        add_rows.append({
            "x": x, "y": y,
            "grp_x": grp(x), "grp_y": grp(y),
            "fam_x": item_family[x], "fam_y": item_family[y],
            "has_71": "YES" if has71 else "NO",
            "diff": f"{float(fd):.6f}",
            "diff_exact": f"{fd.numerator}/{fd.denominator}",
            "tie_min": f"{float(Fraction(dmin, SCALE)):.6f}",
            "tie_max": f"{float(Fraction(dmax, SCALE)):.6f}",
            "tie_fams_m": tfm,
            "flips_gt0": "YES" if d > 0 else "NO",
            "tie_max_gt0": "YES" if dmax > 0 else "NO",
            "tie_min_gt0": "YES" if dmin > 0 else "NO",
            "changed_fams": ";".join(str(f) for f in chg),
        })

    # REMOVE-TWO enumeration
    rem_rows = []
    rem_no71_220_le0 = []
    rem_all_le0 = 0
    rem_all_min_le0 = 0
    rem_all_max_le0 = 0
    rem_no71_220_min_le0 = 0
    rem_no71_220_max_le0 = 0
    rem_no71_220_fam_cnt = Counter()

    for x, y in all_pairs:
        d, dmin, dmax, tfm, chg, um = eval_pair(tr_228, cs_228, cm_228, x, y, -1, b228_pm)
        has71 = (x == 71 or y == 71)
        has220 = (x == 220 or y == 220)
        excl = not (has71 or has220)
        if d <= 0:
            rem_all_le0 += 1
        if dmin <= 0:
            rem_all_min_le0 += 1
        if dmax <= 0:
            rem_all_max_le0 += 1
        if excl:
            if d <= 0:
                rem_no71_220_le0.append((x, y, grp(x), grp(y), d, dmin, dmax, chg, um))
                for f in chg:
                    rem_no71_220_fam_cnt[f] += 1
            if dmin <= 0:
                rem_no71_220_min_le0 += 1
            if dmax <= 0:
                rem_no71_220_max_le0 += 1

        fd = Fraction(d, SCALE)
        rem_rows.append({
            "x": x, "y": y,
            "grp_x": grp(x), "grp_y": grp(y),
            "fam_x": item_family[x], "fam_y": item_family[y],
            "has_71_or_220": "YES" if (has71 or has220) else "NO",
            "diff": f"{float(fd):.6f}",
            "diff_exact": f"{fd.numerator}/{fd.denominator}",
            "tie_min": f"{float(Fraction(dmin, SCALE)):.6f}",
            "tie_max": f"{float(Fraction(dmax, SCALE)):.6f}",
            "tie_fams_m": tfm,
            "flips_le0": "YES" if d <= 0 else "NO",
            "tie_min_le0": "YES" if dmin <= 0 else "NO",
            "tie_max_le0": "YES" if dmax <= 0 else "NO",
            "changed_fams": ";".join(str(f) for f in chg),
        })

    # Print rich summary
    print(f"\n=== ADD-TWO (165 + {{x,y}}, total={len(all_pairs)} pairs) ===")
    print(f"  All pairs: tie_break>0 = {add_all_pos}, tie_min>0 = {add_all_min_pos}, tie_max>0 = {add_all_max_pos}")
    print(f"  Excl item 71 (1891 pairs): tie_break>0 = {len(add_no71_pos)}, tie_min>0 = {add_no71_min_pos}, tie_max>0 = {add_no71_max_pos}")
    add_no71_pos.sort(key=lambda t: (-t[4], t[0], t[1]))
    for t in add_no71_pos[:10]:
        print(f"    +({t[0]},{t[1]}) [{t[2]}/{t[3]}]: diff={float(Fraction(t[4],SCALE)):+.6f} [tie {float(Fraction(t[5],SCALE)):+.4f}, {float(Fraction(t[6],SCALE)):+.4f}] chg={t[7]}")
    print(f"  Most impacted fams in excl-71 flipped pairs: {add_no71_fam_cnt.most_common(5)}")

    print(f"\n=== REMOVE-TWO (228 - {{x,y}}, total={len(all_pairs)} pairs) ===")
    print(f"  All pairs: tie_break<=0 = {rem_all_le0}, tie_min<=0 = {rem_all_min_le0}, tie_max<=0 = {rem_all_max_le0}")
    print(f"  Excl 71 & 220 (1830 pairs): tie_break<=0 = {len(rem_no71_220_le0)}, tie_min<=0 = {rem_no71_220_min_le0}, tie_max<=0 = {rem_no71_220_max_le0}")
    rem_no71_220_le0.sort(key=lambda t: (t[4], t[0], t[1]))
    for t in rem_no71_220_le0[:10]:
        print(f"    -({t[0]},{t[1]}) [{t[2]}/{t[3]}]: diff={float(Fraction(t[4],SCALE)):+.6f} [tie {float(Fraction(t[5],SCALE)):+.4f}, {float(Fraction(t[6],SCALE)):+.4f}] chg={t[7]}")
    print(f"  Most impacted fams in excl-71/220 flipped pairs: {rem_no71_220_fam_cnt.most_common(5)}")

    summary_rows = [
        {"experiment": "add2_all_1953", "n_pairs": 1953, "flip_tie_break": add_all_pos, "flip_tie_conservative_all": add_all_min_pos, "flip_tie_any": add_all_max_pos, "top_changed_fams": ""},
        {"experiment": "add2_excl_71_1891", "n_pairs": 1891, "flip_tie_break": len(add_no71_pos), "flip_tie_conservative_all": add_no71_min_pos, "flip_tie_any": add_no71_max_pos, "top_changed_fams": ";".join(f"{k}:{v}" for k, v in add_no71_fam_cnt.most_common(5))},
        {"experiment": "rem2_all_1953", "n_pairs": 1953, "flip_tie_break": rem_all_le0, "flip_tie_conservative_all": rem_all_max_le0, "flip_tie_any": rem_all_min_le0, "top_changed_fams": ""},
        {"experiment": "rem2_excl_71_220_1830", "n_pairs": 1830, "flip_tie_break": len(rem_no71_220_le0), "flip_tie_conservative_all": rem_no71_220_max_le0, "flip_tie_any": rem_no71_220_min_le0, "top_changed_fams": ";".join(f"{k}:{v}" for k, v in rem_no71_220_fam_cnt.most_common(5))},
    ]

    write_csv("twomarks_summary.csv", summary_rows)
    write_csv("twomarks_add2_pairs.csv", add_rows)
    write_csv("twomarks_rem2_pairs.csv", rem_rows)
    print("\nWrote twomarks_summary.csv, twomarks_add2_pairs.csv (1953 rows), twomarks_rem2_pairs.csv (1953 rows)")


if __name__ == "__main__":
    main()
