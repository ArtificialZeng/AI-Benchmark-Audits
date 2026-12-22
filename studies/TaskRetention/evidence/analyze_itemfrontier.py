#!/usr/bin/env python3
"""Item-level frontier coverage & equal-budget hypergeometric analysis for METR TH1.1.

Pure Python standard library only. Reads strictly from current directory:
  agents.csv, people.csv, results.csv
Outputs:
  itemfrontier_summary.csv
  itemfrontier_equal_budget.csv
  itemfrontier_regressions.csv
  itemfrontier_family_summary.csv
"""

import csv
import math
from collections import defaultdict
from pathlib import Path


def load_data():
    agents = {}
    with open("agents.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            mid = int(r["model"])
            yr = int(r["date"][:4])
            cohort = "<=2024" if yr <= 2024 else str(yr)
            agents[mid] = {
                "model": mid,
                "name": r["name"],
                "date": r["date"],
                "year": yr,
                "cohort": cohort,
            }

    people = {}
    with open("people.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            item = int(r["item"])
            people[item] = (int(r["trials"]), int(r["positives"]))

    results = {}  # (model, item) -> dict
    item_meta = {}
    with open("results.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            mid = int(r["model"])
            item = int(r["item"])
            fam = int(r["family"])
            timing = r["timing"]
            source = r["source"]
            minutes = float(r["minutes"])
            wins = int(r["wins"])
            runs = int(r["runs"])
            results[(mid, item)] = {
                "wins": wins,
                "runs": runs,
                "family": fam,
                "timing": timing,
                "source": source,
                "minutes": minutes,
            }
            if item not in item_meta:
                item_meta[item] = {
                    "family": fam,
                    "timing": timing,
                    "source": source,
                    "minutes": minutes,
                }
    return agents, people, results, item_meta


def passes(wins: int, runs: int, crit: str) -> bool:
    if runs <= 0:
        return False
    if crit == "any":
        return wins >= 1
    if crit == "ge_half":
        return wins * 2 >= runs
    if crit == "gt_half":
        return wins * 2 > runs
    raise ValueError(crit)


def hypergeom_pass_prob(wins: int, runs: int, d: int, crit: str) -> float:
    """Exact probability that drawing d runs without replacement from (wins, runs) meets crit."""
    if runs < d or d <= 0:
        return 0.0
    if crit == "any":
        t = 1
    elif crit == "ge_half":
        t = (d + 1) // 2
    elif crit == "gt_half":
        t = d // 2 + 1
    else:
        raise ValueError(crit)
    total = math.comb(runs, d)
    ok = 0
    for k in range(t, min(d, wins) + 1):
        if d - k <= runs - wins:
            ok += math.comb(wins, k) * math.comb(runs - wins, d - k)
    return ok / total


def expected_union_prob(fail_probs: list[float], k: int) -> float:
    """Exact P(at least 1 system passes) when choosing k systems without replacement."""
    m = len(fail_probs)
    if m < k or k <= 0:
        return float("nan")
    # Elementary symmetric polynomial DP for sum_{|S|=k} prod_{i in S} q_i
    dp = [0.0] * (k + 1)
    dp[0] = 1.0
    for q in fail_probs:
        upper = min(k, m)
        for j in range(upper, 0, -1):
            dp[j] += dp[j - 1] * q
    avg_all_fail = dp[k] / math.comb(m, k)
    return 1.0 - avg_all_fail


def cohort_models(agents, label: str) -> list[int]:
    if label == "<=2024":
        return sorted(m for m, a in agents.items() if a["year"] <= 2024)
    if label == "2025":
        return sorted(m for m, a in agents.items() if a["year"] == 2025)
    if label == "2026":
        return sorted(m for m, a in agents.items() if a["year"] == 2026)
    if label == "<=2025":
        return sorted(m for m, a in agents.items() if a["year"] <= 2025)
    if label == "<=2026":
        return sorted(m for m, a in agents.items() if a["year"] <= 2026)
    raise ValueError(label)


def main():
    agents, people, results, item_meta = load_data()
    all_items = sorted(people.keys())
    human_items = sorted(i for i in all_items if people[i][1] > 0)
    assert len(all_items) == 228, f"Expected 228 items, got {len(all_items)}"
    assert len(human_items) == 165, f"Expected 165 human-passed items, got {len(human_items)}"

    cohorts = ["<=2024", "2025", "2026", "<=2025", "<=2026"]
    crits = ["any", "ge_half", "gt_half"]

    # 1. Raw observed batch coverage (missing measurements excluded from denominator, not treated as failure)
    sum_rows = []
    batch_pass_sets = {}  # (cohort, crit) -> set of items covered
    for c in cohorts:
        mids = cohort_models(agents, c)
        for item_set_name, items in [("all_228", all_items), ("human_165", human_items)]:
            for crit in crits:
                observed = 0
                covered = 0
                missing = 0
                cov_items = set()
                for it in items:
                    recs = [results[(m, it)] for m in mids if (m, it) in results and results[(m, it)]["runs"] > 0]
                    if not recs:
                        missing += 1
                        continue
                    observed += 1
                    if any(passes(r["wins"], r["runs"], crit) for r in recs):
                        covered += 1
                        cov_items.add(it)
                if item_set_name == "all_228":
                    batch_pass_sets[(c, crit)] = cov_items
                sum_rows.append({
                    "cohort": c,
                    "n_systems": len(mids),
                    "item_set": item_set_name,
                    "criterion": crit,
                    "n_items_total": len(items),
                    "n_items_observed": observed,
                    "n_items_missing": missing,
                    "n_items_covered": covered,
                    "coverage_pct_of_observed": f"{100.0 * covered / observed:.4f}",
                    "coverage_pct_of_total": f"{100.0 * covered / len(items):.4f}",
                })

    # 2. Equal-budget sampling without replacement (fixed K systems, fixed d draws/item)
    # Use K=5 (size of 2026 cohort) and d in (1, 2, 4) across 2024/2025/2026 batches
    eq_rows = []
    for c in ["<=2024", "2025", "2026"]:
        mids = cohort_models(agents, c)
        for K in [5]:
            for d in [1, 2, 4]:
                for item_set_name, items in [("all_228", all_items), ("human_165", human_items)]:
                    for crit in crits:
                        exp_sum = 0.0
                        elig_items = 0
                        inelig_items = 0
                        for it in items:
                            fail_ps = []
                            for m in mids:
                                r = results.get((m, it))
                                if r is not None and r["runs"] >= d:
                                    p = hypergeom_pass_prob(r["wins"], r["runs"], d, crit)
                                    fail_ps.append(1.0 - p)
                            if len(fail_ps) >= K:
                                exp_sum += expected_union_prob(fail_ps, K)
                                elig_items += 1
                            else:
                                inelig_items += 1
                        eq_rows.append({
                            "cohort": c,
                            "n_systems_pool": len(mids),
                            "K_systems_drawn": K,
                            "d_draws_per_item": d,
                            "item_set": item_set_name,
                            "criterion": crit,
                            "n_items_total": len(items),
                            "n_items_eligible": elig_items,
                            "n_items_missing_or_insufficient": inelig_items,
                            "expected_items_covered": f"{exp_sum:.4f}",
                            "expected_pct_of_eligible": f"{100.0 * exp_sum / elig_items:.4f}" if elig_items > 0 else "",
                        })

    # 3. Direct 2025 vs 2026 (and <=2024 vs 2025) same-task, same-threshold drop-offs
    reg_rows = []
    for c_prev, c_next in [("<=2024", "2025"), ("2025", "2026")]:
        m_prev = cohort_models(agents, c_prev)
        m_next = cohort_models(agents, c_next)
        for crit in crits:
            for it in all_items:
                rec_p = [results[(m, it)] for m in m_prev if (m, it) in results and results[(m, it)]["runs"] > 0]
                rec_n = [results[(m, it)] for m in m_next if (m, it) in results and results[(m, it)]["runs"] > 0]
                if not rec_p or not rec_n:
                    continue
                p_ok = any(passes(r["wins"], r["runs"], crit) for r in rec_p)
                n_ok = any(passes(r["wins"], r["runs"], crit) for r in rec_n)
                if p_ok and not n_ok:
                    meta = item_meta[it]
                    hp = people[it][1] > 0
                    prev_pass_models = [agents[m]["name"] for m in m_prev if (m, it) in results and passes(results[(m, it)]["wins"], results[(m, it)]["runs"], crit)]
                    prev_wr = [f"{m}:{results[(m,it)]['wins']}/{results[(m,it)]['runs']}" for m in m_prev if (m, it) in results and passes(results[(m, it)]["wins"], results[(m, it)]["runs"], crit)]
                    next_wr = [f"{m}:{results[(m,it)]['wins']}/{results[(m,it)]['runs']}" for m in m_next if (m, it) in results]
                    reg_rows.append({
                        "transition": f"{c_prev}->{c_next}",
                        "criterion": crit,
                        "item": it,
                        "family": meta["family"],
                        "source": meta["source"],
                        "timing": meta["timing"],
                        "minutes": f"{meta['minutes']:.3f}",
                        "human_passed": "YES" if hp else "NO",
                        "prev_passing_systems": ";".join(prev_wr),
                        "next_recorded_systems": ";".join(next_wr),
                    })

    # 4. Family-level clustering of 2025->2026 drops & timing
    fam_items = defaultdict(list)
    for it in all_items:
        fam_items[item_meta[it]["family"]].append(it)

    fam_rows = []
    for fam in sorted(fam_items.keys()):
        its = fam_items[fam]
        n_est = sum(1 for it in its if item_meta[it]["timing"] == "estimate")
        n_hum = sum(1 for it in its if people[it][1] > 0)
        drops_any = sum(1 for r in reg_rows if r["transition"] == "2025->2026" and r["criterion"] == "any" and r["family"] == fam)
        drops_ge = sum(1 for r in reg_rows if r["transition"] == "2025->2026" and r["criterion"] == "ge_half" and r["family"] == fam)
        drops_gt = sum(1 for r in reg_rows if r["transition"] == "2025->2026" and r["criterion"] == "gt_half" and r["family"] == fam)
        if drops_any or drops_ge or drops_gt:
            fam_rows.append({
                "family": fam,
                "source": item_meta[its[0]]["source"],
                "n_items_family": len(its),
                "n_human_passed": n_hum,
                "n_estimate_timing": n_est,
                "drops_25_to_26_any": drops_any,
                "drops_25_to_26_ge_half": drops_ge,
                "drops_25_to_26_gt_half": drops_gt,
            })

    for fname, rows in [
        ("itemfrontier_summary.csv", sum_rows),
        ("itemfrontier_equal_budget.csv", eq_rows),
        ("itemfrontier_regressions.csv", reg_rows),
        ("itemfrontier_family_summary.csv", fam_rows),
    ]:
        with open(fname, "w", encoding="utf-8", newline="") as f:
            if rows:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
        print(f"Wrote {fname} ({len(rows)} rows)")

    print("\n--- Observed Coverage (all_228 & human_165) ---")
    for r in sum_rows:
        if r["cohort"] in ("<=2024", "2025", "2026"):
            print(f"{r['cohort']:6s} {r['item_set']:9s} {r['criterion']:7s} "
                  f"cov={r['n_items_covered']}/{r['n_items_observed']} ({r['coverage_pct_of_observed']}%) miss={r['n_items_missing']}")

    print("\n--- Equal-Budget K=5, d=4 ---")
    for r in eq_rows:
        if r["d_draws_per_item"] == 4:
            print(f"{r['cohort']:6s} {r['item_set']:9s} {r['criterion']:7s} "
                  f"exp={r['expected_items_covered']}/{r['n_items_eligible']} ({r['expected_pct_of_eligible']}%) inelig={r['n_items_missing_or_insufficient']}")

    print("\n--- 2025->2026 Drops (passed in 2025, none in 2026) ---")
    for r in reg_rows:
        if r["transition"] == "2025->2026":
            print(r["criterion"], f"item={r['item']}", f"fam={r['family']}", r["timing"], f"hum={r['human_passed']}", r["prev_passing_systems"])


if __name__ == "__main__":
    main()
