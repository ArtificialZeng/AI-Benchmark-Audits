#!/usr/bin/env python3
"""Pure-Python exact combinatorial analysis for matchbudget (METR TH1.1).

No simulation, no third-party packages: uses only stdlib (csv, math, fractions, itertools).
"""

import csv
import itertools
import math
from fractions import Fraction

AGENTS_FILE = "agents.csv"
PEOPLE_FILE = "people.csv"
RESULTS_FILE = "results.csv"


def prob_at_least_c(wins: int, runs: int, k: int, c: int) -> Fraction:
    """Exact hypergeometric P(X >= c) drawing k without replacement from (wins, runs)."""
    denom = math.comb(runs, k)
    if denom == 0:
        return Fraction(0, 1)
    num = 0
    for x in range(c, min(k, wins) + 1):
        if 0 <= k - x <= runs - wins:
            num += math.comb(wins, x) * math.comb(runs - wins, k - x)
    return Fraction(num, denom)


def assign_ranks(rows, key_field: str):
    """Assign standard competition ranks (1, 1, 3, ...) descending by Fraction value."""
    sorted_vals = sorted([r[key_field] for r in rows], reverse=True)
    rank_map = {}
    for idx, val in enumerate(sorted_vals):
        if val not in rank_map:
            rank_map[val] = idx + 1
    return {id(r): rank_map[r[key_field]] for r in rows}


def main():
    # Load agents
    agents = {}
    with open(AGENTS_FILE, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            mid = int(row["model"])
            agents[mid] = row["name"]
    model_ids = sorted(agents.keys())

    # Load people: restrict strictly to positives > 0
    pos_items = []
    with open(PEOPLE_FILE, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            item = int(row["item"])
            pos = int(row["positives"])
            if pos > 0:
                pos_items.append(item)
    pos_items.sort()
    pos_set = set(pos_items)
    n_tasks = len(pos_items)

    # Load results for pos_items
    obs = {}  # (model, item) -> (wins, runs)
    with open(RESULTS_FILE, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            mid = int(row["model"])
            item = int(row["item"])
            if item not in pos_set:
                continue
            w = int(float(row["wins"]))
            n = int(float(row["runs"]))
            obs[(mid, item)] = (w, n)

    # Check completeness (runs >= 4 on ALL pos_items)
    missing_by_model = {}
    complete_models = []
    for mid in model_ids:
        miss = []
        for item in pos_items:
            if (mid, item) not in obs or obs[(mid, item)][1] < 4:
                miss.append(item)
        missing_by_model[mid] = miss
        if not miss:
            complete_models.append(mid)

    print(f"Total items with positives>0: {n_tasks}")
    print(f"Total models: {len(model_ids)}, complete (runs>=4 on all {n_tasks}): {len(complete_models)}")
    print(f"Complete pairs: {math.comb(len(complete_models), 2)}, incomplete pairs: {math.comb(len(model_ids), 2) - math.comb(len(complete_models), 2)}")

    # Precompute exact P(X >= c) for complete models & tasks
    prob = {}  # (c, mid, item) -> Fraction
    for c in (2, 3):
        for mid in complete_models:
            for item in pos_items:
                w, n = obs[(mid, item)]
                prob[(c, mid, item)] = prob_at_least_c(w, n, 4, c)

    # Evaluate all complete pairs exactly
    complete_rows = []
    task_stats = {
        c: {
            item: {"sum_p": Fraction(0, 1), "zero_pairs": 0, "lt1_pairs": 0, "min_p": Fraction(1, 1)}
            for item in pos_items
        }
        for c in (2, 3)
    }

    for a, b in itertools.combinations(complete_models, 2):
        rec = {
            "model_a": a,
            "name_a": agents[a],
            "model_b": b,
            "name_b": agents[b],
        }
        for c in (2, 3):
            exp_cov = Fraction(0, 1)
            all_cov = Fraction(1, 1)
            zero_tasks = 0
            for item in pos_items:
                pa = prob[(c, a, item)]
                pb = prob[(c, b, item)]
                pc = Fraction(1, 1) - (Fraction(1, 1) - pa) * (Fraction(1, 1) - pb)
                exp_cov += pc
                all_cov *= pc
                if pc == 0:
                    zero_tasks += 1
                ts = task_stats[c][item]
                ts["sum_p"] += pc
                if pc == 0:
                    ts["zero_pairs"] += 1
                if pc < 1:
                    ts["lt1_pairs"] += 1
                if pc < ts["min_p"]:
                    ts["min_p"] = pc
            rec[f"exp_cov_c{c}_frac"] = exp_cov
            rec[f"all_cov_c{c}_frac"] = all_cov
            rec[f"zero_tasks_c{c}"] = zero_tasks
        complete_rows.append(rec)

    n_pairs = len(complete_rows)
    # Assign exact competition ranks
    rk_exp2 = assign_ranks(complete_rows, "exp_cov_c2_frac")
    rk_all2 = assign_ranks(complete_rows, "all_cov_c2_frac")
    rk_exp3 = assign_ranks(complete_rows, "exp_cov_c3_frac")
    rk_all3 = assign_ranks(complete_rows, "all_cov_c3_frac")

    for r in complete_rows:
        r["rank_exp_c2"] = rk_exp2[id(r)]
        r["rank_all_c2"] = rk_all2[id(r)]
        r["rank_exp_c3"] = rk_exp3[id(r)]
        r["rank_all_c3"] = rk_all3[id(r)]

    # Sort by rank_exp_c2 then rank_all_c2
    complete_rows.sort(key=lambda r: (r["rank_exp_c2"], r["rank_all_c2"], r["model_a"], r["model_b"]))

    # Save complete pairs CSV
    out_cols = [
        "rank_exp_c2", "rank_all_c2", "rank_exp_c3", "rank_all_c3",
        "model_a", "name_a", "model_b", "name_b",
        "exp_cov_c2", "all_cov_c2_pct", "zero_tasks_c2",
        "exp_cov_c3", "all_cov_c3_pct", "zero_tasks_c3",
    ]
    with open("matchbudget_complete_pairs.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=out_cols)
        w.writeheader()
        for r in complete_rows:
            w.writerow({
                "rank_exp_c2": r["rank_exp_c2"],
                "rank_all_c2": r["rank_all_c2"],
                "rank_exp_c3": r["rank_exp_c3"],
                "rank_all_c3": r["rank_all_c3"],
                "model_a": r["model_a"],
                "name_a": r["name_a"],
                "model_b": r["model_b"],
                "name_b": r["name_b"],
                "exp_cov_c2": f"{float(r['exp_cov_c2_frac']):.6f}",
                "all_cov_c2_pct": f"{float(r['all_cov_c2_frac']) * 100.0:.6f}",
                "zero_tasks_c2": r["zero_tasks_c2"],
                "exp_cov_c3": f"{float(r['exp_cov_c3_frac']):.6f}",
                "all_cov_c3_pct": f"{float(r['all_cov_c3_frac']) * 100.0:.6f}",
                "zero_tasks_c3": r["zero_tasks_c3"],
            })

    # Save incomplete pairs CSV
    incomplete_rows = []
    for a, b in itertools.combinations(model_ids, 2):
        ma = missing_by_model[a]
        mb = missing_by_model[b]
        if ma or mb:
            incomplete_rows.append({
                "model_a": a,
                "name_a": agents[a],
                "model_b": b,
                "name_b": agents[b],
                "missing_count_a": len(ma),
                "missing_items_a": ";".join(str(x) for x in ma),
                "missing_count_b": len(mb),
                "missing_items_b": ";".join(str(x) for x in mb),
                "union_missing_count": len(set(ma) | set(mb)),
            })
    with open("matchbudget_incomplete_pairs.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(incomplete_rows[0].keys()))
        w.writeheader()
        w.writerows(incomplete_rows)

    # Critical tasks analysis & CSV
    crit_rows = []
    for item in pos_items:
        t2 = task_stats[2][item]
        t3 = task_stats[3][item]
        crit_rows.append({
            "item": item,
            "mean_pcov_c2": float(t2["sum_p"] / n_pairs),
            "zero_pairs_c2": t2["zero_pairs"],
            "lt1_pairs_c2": t2["lt1_pairs"],
            "min_pcov_c2": float(t2["min_p"]),
            "mean_pcov_c3": float(t3["sum_p"] / n_pairs),
            "zero_pairs_c3": t3["zero_pairs"],
            "lt1_pairs_c3": t3["lt1_pairs"],
            "min_pcov_c3": float(t3["min_p"]),
        })
    crit_rows.sort(key=lambda r: (r["mean_pcov_c2"], r["mean_pcov_c3"], r["item"]))
    with open("matchbudget_critical_tasks.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(crit_rows[0].keys()))
        w.writeheader()
        for r in crit_rows:
            out = dict(r)
            for k in ("mean_pcov_c2", "min_pcov_c2", "mean_pcov_c3", "min_pcov_c3"):
                out[k] = f"{r[k]:.6f}"
            w.writerow(out)

    # Print concise highlights
    print("\n=== RULE c>=2 (at least 2 successes in 4 draws) ===")
    nz2 = sum(1 for r in complete_rows if r["all_cov_c2_frac"] > 0)
    print(f"Pairs with P(all 165 covered) > 0: {nz2}/{n_pairs}")
    print("Top 10 by E[covered] (c>=2):")
    for r in complete_rows[:10]:
        print(
            f"  #{r['rank_exp_c2']:2d} (all#{r['rank_all_c2']:2d}) {r['model_a']:2d}+{r['model_b']:2d} "
            f"{r['name_a']} + {r['name_b']} | E={float(r['exp_cov_c2_frac']):.4f} | "
            f"P(all)={float(r['all_cov_c2_frac'])*100:.4f}% | zero={r['zero_tasks_c2']}"
        )

    print("\n=== RULE c>=3 (at least 3 successes in 4 draws) ===")
    nz3 = sum(1 for r in complete_rows if r["all_cov_c3_frac"] > 0)
    print(f"Pairs with P(all 165 covered) > 0: {nz3}/{n_pairs}")
    top3_rows = sorted(complete_rows, key=lambda r: (r["rank_exp_c3"], r["rank_all_c3"]))
    print("Top 10 by E[covered] (c>=3):")
    for r in top3_rows[:10]:
        print(
            f"  #{r['rank_exp_c3']:2d} (all#{r['rank_all_c3']:2d}) {r['model_a']:2d}+{r['model_b']:2d} "
            f"{r['name_a']} + {r['name_b']} | E={float(r['exp_cov_c3_frac']):.4f} | "
            f"P(all)={float(r['all_cov_c3_frac'])*100:.4f}% | zero={r['zero_tasks_c3']}"
        )

    print("\nTop 10 pairs by P(all covered) (c>=2):")
    top_all2 = sorted(complete_rows, key=lambda r: (r["rank_all_c2"], r["rank_exp_c2"]))
    for r in top_all2[:10]:
        print(
            f"  all#{r['rank_all_c2']:2d} (E#{r['rank_exp_c2']:2d}) {r['model_a']:2d}+{r['model_b']:2d} "
            f"{r['name_a']} + {r['name_b']} | P(all)={float(r['all_cov_c2_frac'])*100:.4f}% | "
            f"E={float(r['exp_cov_c2_frac']):.4f}"
        )

    print("\nTop 5 MOST CRITICAL TASKS (lowest mean p_cov across 105 complete pairs, c>=2):")
    for r in crit_rows[:5]:
        print(
            f"  item {r['item']:3d}: c>=2 mean_p={r['mean_pcov_c2']:.4f} (zero={r['zero_pairs_c2']}/105) | "
            f"c>=3 mean_p={r['mean_pcov_c3']:.4f} (zero={r['zero_pairs_c3']}/105)"
        )

    # Also check which task(s) are strictly 0/4 for best models or bottleneck for #1 pair
    b1 = complete_rows[0]
    a1, b1m = b1["model_a"], b1["model_b"]
    print(f"\nExact lowest-pcov tasks for #1 pair ({a1}+{b1m}: {agents[a1]} + {agents[b1m]}):")
    items_b1 = []
    for item in pos_items:
        p2 = float(Fraction(1, 1) - (Fraction(1, 1) - prob[(2, a1, item)]) * (Fraction(1, 1) - prob[(2, b1m, item)]))
        p3 = float(Fraction(1, 1) - (Fraction(1, 1) - prob[(3, a1, item)]) * (Fraction(1, 1) - prob[(3, b1m, item)]))
        if p2 < 1.0 or p3 < 1.0:
            items_b1.append((item, p2, p3, obs[(a1, item)], obs[(b1m, item)]))
    items_b1.sort(key=lambda x: (x[1], x[2], x[0]))
    for x in items_b1[:8]:
        print(f"  item {x[0]:3d}: p2={x[1]:.4f}, p3={x[2]:.4f} | A(w/n)={x[3]}, B(w/n)={x[4]}")


if __name__ == "__main__":
    main()
