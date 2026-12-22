#!/usr/bin/env python3
"""Pure Python stdlib out-of-sample (LOFO & LOIO) pair/single selection check.

Thresholds per (model, item) on the 165 people.csv positives>0 tasks:
  - ge_half: wins * 2 >= runs (missing or runs<=0 -> False)
  - gt_half: wins * 2 >  runs (missing or runs<=0 -> False)

Selection rule on training set:
  - Pair (i < j): max union, tie-break max(cov[i]+cov[j]), tie-break min(i, j).
  - Single (i):   max cov[i], tie-break min(i).
Also computes min, max, and uniform mean holdout coverage across all pairs
tied for maximum training union.
"""

import csv
import itertools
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
    model_ids = sorted(agents.keys())

    # obs[(model, item)] = (wins, runs), item_family[item] = int(family)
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
                raise ValueError(f"Item {it} has multiple families: {item_family[it]} vs {fam}")
            item_family[it] = fam

    assert len(pos_items) == 165, f"Expected 165 pos>0 items, got {len(pos_items)}"
    assert len(model_ids) == 23, f"Expected 23 models, got {len(model_ids)}"
    assert len(item_family) == 165, "Some pos>0 items missing from results.csv"

    families = defaultdict(list)
    for it in pos_items:
        families[item_family[it]].append(it)
    for fam in families:
        families[fam].sort()

    return pos_items, model_ids, agents, obs, item_family, dict(sorted(families.items()))


def build_bitmasks(pos_items, model_ids, obs, rule):
    """Return dict model -> int bitmask over pos_items indices."""
    idx_map = {it: idx for idx, it in enumerate(pos_items)}
    masks = {m: 0 for m in model_ids}
    for m in model_ids:
        bit = 0
        for it in pos_items:
            if (m, it) in obs:
                w, n = obs[(m, it)]
                if n > 0:
                    ok = (w * 2 >= n) if rule == "ge_half" else (w * 2 > n)
                    if ok:
                        bit |= 1 << idx_map[it]
        masks[m] = bit
    return masks, idx_map


def subset_mask(items, idx_map):
    b = 0
    for it in items:
        b |= 1 << idx_map[it]
    return b


def evaluate_rule(rule, scheme, pos_items, model_ids, agents, obs, item_family, families):
    masks, idx_map = build_bitmasks(pos_items, model_ids, obs, rule)
    pairs = list(itertools.combinations(model_ids, 2))
    full_mask = (1 << len(pos_items)) - 1

    # Full-data oracle (post-hoc reference)
    oracle_pair_key = None
    oracle_pair = None
    max_full_union = -1
    full_unions = {}
    for a, b in pairs:
        u = (masks[a] | masks[b]).bit_count()
        s = masks[a].bit_count() + masks[b].bit_count()
        full_unions[(a, b)] = u
        if u > max_full_union:
            max_full_union = u
        key = (u, s, -a, -b)
        if oracle_pair_key is None or key > oracle_pair_key:
            oracle_pair_key = key
            oracle_pair = (a, b)
    oracle_pair_tie_count = sum(1 for u in full_unions.values() if u == max_full_union)
    oracle_pair_cov = max_full_union
    oracle_pair_sum = masks[oracle_pair[0]].bit_count() + masks[oracle_pair[1]].bit_count()

    oracle_single = max(model_ids, key=lambda m: (masks[m].bit_count(), -m))
    oracle_single_cov = masks[oracle_single].bit_count()

    if scheme == "LOFO":
        folds = [(str(fam), f_items) for fam, f_items in sorted(families.items())]
    else:
        folds = [(str(it), [it]) for it in pos_items]

    fold_rows = []
    tot_pair_cov = 0
    tot_tie_min = 0
    tot_tie_max = 0
    tot_tie_mean = Fraction(0)
    tot_single_cov = 0
    tot_single_tie_min = 0
    tot_single_tie_max = 0
    tot_single_tie_mean = Fraction(0)
    pair_fail_items = []
    single_fail_items = []
    unique_selected_pairs = set()
    unique_selected_singles = set()
    tie_divergent_folds = []
    pair_chosen_ties_count = 0
    single_chosen_ties_count = 0

    for fold_id, test_items in folds:
        test_m = subset_mask(test_items, idx_map)
        train_m = full_mask ^ test_m
        n_test = len(test_items)
        n_train = len(pos_items) - n_test

        # Single model training scores
        s_train_cov = {m: (masks[m] & train_m).bit_count() for m in model_ids}
        max_s_cov = max(s_train_cov.values())
        tied_singles = [m for m in model_ids if s_train_cov[m] == max_s_cov]
        best_single = min(tied_singles)
        if len(tied_singles) > 1:
            single_chosen_ties_count += 1
        unique_selected_singles.add(best_single)

        s_test_cov = (masks[best_single] & test_m).bit_count()
        s_fails = [it for it in test_items if not ((masks[best_single] >> idx_map[it]) & 1)]
        tot_single_cov += s_test_cov
        single_fail_items.extend(s_fails)

        s_tie_test_covs = [(masks[m] & test_m).bit_count() for m in tied_singles]
        tot_single_tie_min += min(s_tie_test_covs)
        tot_single_tie_max += max(s_tie_test_covs)
        tot_single_tie_mean += Fraction(sum(s_tie_test_covs), len(s_tie_test_covs))

        # Pair training scores
        p_train_union = {}
        max_p_union = -1
        for a, b in pairs:
            u = ((masks[a] | masks[b]) & train_m).bit_count()
            p_train_union[(a, b)] = u
            if u > max_p_union:
                max_p_union = u

        tied_pairs = [(a, b) for a, b in pairs if p_train_union[(a, b)] == max_p_union]
        if len(tied_pairs) > 1:
            pair_chosen_ties_count += 1
        # Tie-break: max sum of individual covered in train, then smallest (a, b)
        best_pair = max(tied_pairs, key=lambda p: (s_train_cov[p[0]] + s_train_cov[p[1]], -p[0], -p[1]))
        unique_selected_pairs.add(best_pair)
        ba, bb = best_pair
        bp_train_sum = s_train_cov[ba] + s_train_cov[bb]
        bp_test_mask = (masks[ba] | masks[bb]) & test_m
        bp_test_cov = bp_test_mask.bit_count()
        bp_fails = [it for it in test_items if not ((bp_test_mask >> idx_map[it]) & 1)]

        pair_tie_test_covs = [((masks[a] | masks[b]) & test_m).bit_count() for a, b in tied_pairs]
        t_min = min(pair_tie_test_covs)
        t_max = max(pair_tie_test_covs)
        t_mean = Fraction(sum(pair_tie_test_covs), len(pair_tie_test_covs))

        if t_min < t_max:
            tie_divergent_folds.append((fold_id, n_test, len(tied_pairs), t_min, t_max, float(t_mean), best_pair, bp_test_cov))

        tot_pair_cov += bp_test_cov
        tot_tie_min += t_min
        tot_tie_max += t_max
        tot_tie_mean += t_mean
        pair_fail_items.extend(bp_fails)

        # Also check best oracle coverage available on this fold's test items (for counterexample detection)
        fold_rows.append({
            "rule": rule,
            "scheme": scheme,
            "fold_id": fold_id,
            "n_train": n_train,
            "n_test": n_test,
            "selected_pair_a": ba,
            "selected_pair_a_name": agents[ba],
            "selected_pair_b": bb,
            "selected_pair_b_name": agents[bb],
            "pair_train_union": max_p_union,
            "pair_train_indiv_sum": bp_train_sum,
            "pair_test_cov": bp_test_cov,
            "pair_test_fail_items": ";".join(str(x) for x in bp_fails),
            "pair_tied_top_count": len(tied_pairs),
            "pair_tied_top_ids": ";".join(f"{a}+{b}" for a, b in tied_pairs),
            "pair_tied_test_min": t_min,
            "pair_tied_test_max": t_max,
            "pair_tied_test_mean": f"{float(t_mean):.6f}",
            "selected_single": best_single,
            "selected_single_name": agents[best_single],
            "single_train_cov": max_s_cov,
            "single_test_cov": s_test_cov,
            "single_test_fail_items": ";".join(str(x) for x in s_fails),
            "single_tied_top_count": len(tied_singles),
            "single_tied_test_min": min(s_tie_test_covs),
            "single_tied_test_max": max(s_tie_test_covs),
            "single_tied_test_mean": f"{float(Fraction(sum(s_tie_test_covs), len(s_tie_test_covs))):.6f}",
        })

    # Find fold counterexamples: failed items where some OTHER pair succeeds on the fold
    summary = {
        "rule": rule,
        "scheme": scheme,
        "n_items": len(pos_items),
        "n_folds": len(folds),
        "oracle_pair_a": oracle_pair[0],
        "oracle_pair_b": oracle_pair[1],
        "oracle_pair_names": f"{agents[oracle_pair[0]]} + {agents[oracle_pair[1]]}",
        "oracle_pair_cov": oracle_pair_cov,
        "oracle_pair_indiv_sum": oracle_pair_sum,
        "oracle_pair_tie_count": oracle_pair_tie_count,
        "oracle_single": oracle_single,
        "oracle_single_name": agents[oracle_single],
        "oracle_single_cov": oracle_single_cov,
        "blind_pair_cov": tot_pair_cov,
        "blind_pair_cov_pct": f"{100.0 * tot_pair_cov / len(pos_items):.4f}",
        "blind_pair_fail_count": len(pair_fail_items),
        "blind_pair_fail_items": ";".join(str(x) for x in sorted(pair_fail_items)),
        "blind_pair_unique_selected": len(unique_selected_pairs),
        "blind_pair_selected_list": ";".join(f"{a}+{b}" for a, b in sorted(unique_selected_pairs)),
        "blind_pair_tie_folds": pair_chosen_ties_count,
        "blind_pair_tie_divergent_folds": len(tie_divergent_folds),
        "tied_union_test_min_total": tot_tie_min,
        "tied_union_test_max_total": tot_tie_max,
        "tied_union_test_mean_total": f"{float(tot_tie_mean):.6f}",
        "blind_single_cov": tot_single_cov,
        "blind_single_cov_pct": f"{100.0 * tot_single_cov / len(pos_items):.4f}",
        "blind_single_fail_count": len(single_fail_items),
        "blind_single_fail_items": ";".join(str(x) for x in sorted(single_fail_items)),
        "blind_single_unique_selected": len(unique_selected_singles),
        "blind_single_selected_list": ";".join(str(m) for m in sorted(unique_selected_singles)),
        "blind_single_tie_folds": single_chosen_ties_count,
        "blind_single_tied_min_total": tot_single_tie_min,
        "blind_single_tied_max_total": tot_single_tie_max,
        "blind_single_tied_mean_total": f"{float(tot_single_tie_mean):.6f}",
        "pair_gain_over_single": tot_pair_cov - tot_single_cov,
        "oracle_minus_blind_pair": oracle_pair_cov - tot_pair_cov,
    }
    return summary, fold_rows, tie_divergent_folds


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    pos_items, model_ids, agents, obs, item_family, families = load_data()
    summaries = []
    lofo_rows = []
    loio_rows = []

    for rule in ["ge_half", "gt_half"]:
        for scheme in ["LOFO", "LOIO"]:
            s, rows, div_folds = evaluate_rule(rule, scheme, pos_items, model_ids, agents, obs, item_family, families)
            summaries.append(s)
            if scheme == "LOFO":
                lofo_rows.extend(rows)
            else:
                loio_rows.extend(rows)

            print(f"=== {rule} | {scheme} ({s['n_folds']} folds) ===")
            print(f"  Oracle pair: {s['oracle_pair_a']}+{s['oracle_pair_b']} ({s['oracle_pair_names']}) cov={s['oracle_pair_cov']}/165 (ties={s['oracle_pair_tie_count']})")
            print(f"  Oracle single: {s['oracle_single']} ({s['oracle_single_name']}) cov={s['oracle_single_cov']}/165")
            print(f"  Blind pair (tie-break): cov={s['blind_pair_cov']}/165 ({s['blind_pair_cov_pct']}%) | fails={s['blind_pair_fail_count']} [{s['blind_pair_fail_items']}]")
            print(f"  Blind pair tied-union totals: min={s['tied_union_test_min_total']}, max={s['tied_union_test_max_total']}, mean={s['tied_union_test_mean_total']} (tie_folds={s['blind_pair_tie_folds']}, divergent={s['blind_pair_tie_divergent_folds']})")
            print(f"  Unique selected pairs ({s['blind_pair_unique_selected']}): {s['blind_pair_selected_list']}")
            print(f"  Blind single (tie-break): cov={s['blind_single_cov']}/165 ({s['blind_single_cov_pct']}%) | fails={s['blind_single_fail_count']} | tied min/max/mean={s['blind_single_tied_min_total']}/{s['blind_single_tied_max_total']}/{s['blind_single_tied_mean_total']}")
            print(f"  Unique selected singles ({s['blind_single_unique_selected']}): {s['blind_single_selected_list']}")
            print(f"  Oracle - Blind pair = {s['oracle_minus_blind_pair']} | Pair gain over Single = {s['pair_gain_over_single']}")
            if div_folds:
                print(f"  Sample divergent-tie folds (up to 5):")
                for df in div_folds[:5]:
                    fid, nt, tc, tmin, tmax, tmean, bp, bpc = df
                    print(f"    fold={fid} (n={nt}, ties={tc}): min={tmin}, max={tmax}, mean={tmean:.4f} | picked={bp[0]}+{bp[1]} cov={bpc}")

    write_csv("blindpick_summary.csv", summaries)
    write_csv("blindpick_lofo_folds.csv", lofo_rows)
    write_csv("blindpick_loio_folds.csv", loio_rows)
    print("\nWrote blindpick_summary.csv, blindpick_lofo_folds.csv, blindpick_loio_folds.csv")


if __name__ == "__main__":
    main()
