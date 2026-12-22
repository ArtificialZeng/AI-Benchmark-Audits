import csv
import itertools
import os
from collections import Counter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AGENTS_CSV = os.path.join(BASE_DIR, "agents.csv")
PEOPLE_CSV = os.path.join(BASE_DIR, "people.csv")
RESULTS_CSV = os.path.join(BASE_DIR, "results.csv")


def write_csv(filename, fieldnames, rows):
    path = os.path.join(BASE_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in rows:
            w.writerow(row)
    return path


def main():
    # 1. Load agents
    agents = {}
    with open(AGENTS_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            m = int(row["model"].strip())
            agents[m] = row["name"].strip()
    models = sorted(agents.keys())
    pairs = list(itertools.combinations(models, 2))
    print(f"Models: {len(models)}, Pairs: {len(pairs)}")

    # 2. Load people with positives > 0
    pos_items = set()
    all_people = 0
    with open(PEOPLE_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            all_people += 1
            it = int(row["item"].strip())
            pos = int(row["positives"].strip())
            if pos > 0:
                pos_items.add(it)
    items = sorted(pos_items)
    n_items = len(items)
    print(f"People total: {all_people}, positives > 0 items: {n_items}")

    # 3. Load results restricted to pos_items
    # cell[(m, it)] = (wins, runs)
    cells = {}
    item_meta = {}
    with open(RESULTS_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            m = int(row["model"].strip())
            it = int(row["item"].strip())
            if it not in pos_items:
                continue
            w = int(round(float(row["wins"].strip())))
            r = int(round(float(row["runs"].strip())))
            cells[(m, it)] = (w, r)
            if it not in item_meta:
                item_meta[it] = (row["source"].strip(), row["family"].strip())

    print(f"Cells loaded for pos_items: {len(cells)} (max possible {len(models) * n_items})")

    def passes_ge50(m, it):
        wr = cells.get((m, it))
        if wr is None or wr[1] <= 0:
            return False
        return 2 * wr[0] >= wr[1]

    def passes_gt50(m, it):
        wr = cells.get((m, it))
        if wr is None or wr[1] <= 0:
            return False
        return 2 * wr[0] > wr[1]

    # Bitmask representation for fast exact coverage
    item_idx = {it: idx for idx, it in enumerate(items)}
    full_mask = (1 << n_items) - 1

    model_mask_ge = {}
    model_mask_gt = {}
    for m in models:
        mg = 0
        mgt = 0
        for it in items:
            bit = 1 << item_idx[it]
            if passes_ge50(m, it):
                mg |= bit
            if passes_gt50(m, it):
                mgt |= bit
        model_mask_ge[m] = mg
        model_mask_gt[m] = mgt

    # 4. Baseline all 253 pairs (>= 0.5)
    pair_cov_ge = []
    for a, b in pairs:
        cov = (model_mask_ge[a] | model_mask_ge[b]).bit_count()
        pair_cov_ge.append((cov, a, b))
    pair_cov_ge.sort(key=lambda x: (-x[0], x[1], x[2]))
    base_full = {(a, b) for cov, a, b in pair_cov_ge if cov == n_items}

    print(f"\n=== BASELINE (>= 0.5, n_items={n_items}) ===")
    print(f"Full-coverage pairs count: {len(base_full)}")
    for cov, a, b in pair_cov_ge[:10]:
        miss = [it for it in items if not ((model_mask_ge[a] | model_mask_ge[b]) & (1 << item_idx[it]))]
        print(f"  ({a:2d}:{agents[a]} | {b:2d}:{agents[b]}) -> {cov}/{n_items} (miss={miss[:5]})")

    # 5. Single-flip sensitivity (wins -> wins-1 and wins -> wins+1)
    # Track both unit-level (cells) and trial-level (individual run outcomes)
    unit_stats = Counter()
    trial_stats = Counter()
    unit_stats_dir = {"win_to_fail": Counter(), "fail_to_win": Counter()}
    trial_stats_dir = {"win_to_fail": Counter(), "fail_to_win": Counter()}
    critical_flips = []

    def classify(new_full):
        if len(new_full) == 0:
            return "disappear"
        if new_full == base_full:
            return "unchanged"
        if len(new_full) > 1:
            return "non_unique"
        return "replaced"

    for (m, it), (w, r) in sorted(cells.items()):
        if r <= 0:
            continue
        bit = 1 << item_idx[it]
        orig_pass = (2 * w >= r)
        orig_mask = model_mask_ge[m]

        # Direction 1: win -> fail (if w > 0)
        if w > 0:
            new_pass = (2 * (w - 1) >= r)
            if new_pass == orig_pass:
                outcome = "unchanged"
                new_full = base_full
            else:
                new_mask = (orig_mask | bit) if new_pass else (orig_mask & ~bit)
                new_full = set()
                for a, b in pairs:
                    ma = new_mask if a == m else model_mask_ge[a]
                    mb = new_mask if b == m else model_mask_ge[b]
                    if (ma | mb) == full_mask:
                        new_full.add((a, b))
                outcome = classify(new_full)

            unit_stats[outcome] += 1
            unit_stats_dir["win_to_fail"][outcome] += 1
            trial_stats[outcome] += w
            trial_stats_dir["win_to_fail"][outcome] += w

            if outcome != "unchanged":
                critical_flips.append({
                    "direction": "win_to_fail",
                    "item": it,
                    "source": item_meta[it][0],
                    "model": m,
                    "model_name": agents[m],
                    "wins": w,
                    "runs": r,
                    "trial_weight": w,
                    "outcome": outcome,
                    "new_full_count": len(new_full),
                    "new_full_pairs": ";".join(f"({a},{b})" for a, b in sorted(new_full)),
                })

        # Direction 2: fail -> win (if r - w > 0)
        f_cnt = r - w
        if f_cnt > 0:
            new_pass = (2 * (w + 1) >= r)
            if new_pass == orig_pass:
                outcome = "unchanged"
                new_full = base_full
            else:
                new_mask = (orig_mask | bit) if new_pass else (orig_mask & ~bit)
                new_full = set()
                for a, b in pairs:
                    ma = new_mask if a == m else model_mask_ge[a]
                    mb = new_mask if b == m else model_mask_ge[b]
                    if (ma | mb) == full_mask:
                        new_full.add((a, b))
                outcome = classify(new_full)

            unit_stats[outcome] += 1
            unit_stats_dir["fail_to_win"][outcome] += 1
            trial_stats[outcome] += f_cnt
            trial_stats_dir["fail_to_win"][outcome] += f_cnt

            if outcome != "unchanged":
                critical_flips.append({
                    "direction": "fail_to_win",
                    "item": it,
                    "source": item_meta[it][0],
                    "model": m,
                    "model_name": agents[m],
                    "wins": w,
                    "runs": r,
                    "trial_weight": f_cnt,
                    "outcome": outcome,
                    "new_full_count": len(new_full),
                    "new_full_pairs": ";".join(f"({a},{b})" for a, b in sorted(new_full)),
                })

    print(f"\n=== SINGLE-FLIP SENSITIVITY ===")
    print(f"Unit-level (cells) TOTAL: {dict(unit_stats)} (total={sum(unit_stats.values())})")
    print(f"  win_to_fail: {dict(unit_stats_dir['win_to_fail'])} (total={sum(unit_stats_dir['win_to_fail'].values())})")
    print(f"  fail_to_win: {dict(unit_stats_dir['fail_to_win'])} (total={sum(unit_stats_dir['fail_to_win'].values())})")
    print(f"Trial-level (runs) TOTAL: {dict(trial_stats)} (total={sum(trial_stats.values())})")
    print(f"  win_to_fail: {dict(trial_stats_dir['win_to_fail'])} (total={sum(trial_stats_dir['win_to_fail'].values())})")
    print(f"  fail_to_win: {dict(trial_stats_dir['fail_to_win'])} (total={sum(trial_stats_dir['fail_to_win'].values())})")

    print(f"\nCritical flips (outcome != unchanged): {len(critical_flips)} cells")
    for cf in critical_flips:
        print(
            f"  [{cf['direction']:11s}] {cf['outcome']:10s} item={cf['item']:3d}({cf['source']}) "
            f"m={cf['model']:2d}({cf['model_name']}) {cf['wins']}/{cf['runs']} wt={cf['trial_weight']} "
            f"new_n={cf['new_full_count']} {cf['new_full_pairs']}"
        )

    # 6. Leave-one-item-out (逐题剔除, >= 0.5)
    loo_rows = []
    loo_stats = Counter()
    loo_changed = []
    for it in items:
        target_mask = full_mask & ~(1 << item_idx[it])
        new_full = set()
        for a, b in pairs:
            if ((model_mask_ge[a] | model_mask_ge[b]) & target_mask) == target_mask:
                new_full.add((a, b))
        outcome = classify(new_full)
        loo_stats[outcome] += 1
        if outcome != "unchanged":
            loo_changed.append((it, item_meta[it][0], outcome, len(new_full), sorted(new_full)))
        loo_rows.append({
            "mode": "LOO_ge50",
            "dropped_item": it,
            "source": item_meta[it][0],
            "outcome": outcome,
            "full_count": len(new_full),
            "full_pairs": ";".join(f"({a},{b})" for a, b in sorted(new_full)),
        })

    print(f"\n=== LEAVE-ONE-ITEM-OUT (>= 0.5, n={n_items}) ===")
    print(f"LOO stats: {dict(loo_stats)}")
    for lc in loo_changed:
        print(f"  drop item={lc[0]:3d}({lc[1]}): {lc[2]} n={lc[3]} {lc[4]}")

    # 7. Strict > 50% (2 * wins > runs)
    pair_cov_gt = []
    for a, b in pairs:
        cov = (model_mask_gt[a] | model_mask_gt[b]).bit_count()
        pair_cov_gt.append((cov, a, b))
    pair_cov_gt.sort(key=lambda x: (-x[0], x[1], x[2]))
    strict_full = {(a, b) for cov, a, b in pair_cov_gt if cov == n_items}

    print(f"\n=== STRICT > 50% (n_items={n_items}) ===")
    print(f"Full-coverage pairs count: {len(strict_full)}")
    for cov, a, b in pair_cov_gt[:10]:
        miss = [it for it in items if not ((model_mask_gt[a] | model_mask_gt[b]) & (1 << item_idx[it]))]
        print(f"  ({a:2d}:{agents[a]} | {b:2d}:{agents[b]}) -> {cov}/{n_items} (miss={miss[:8]})")
        loo_rows.append({
            "mode": "STRICT_gt50_top10",
            "dropped_item": "",
            "source": f"{cov}/{n_items}",
            "outcome": "full" if cov == n_items else "partial",
            "full_count": cov,
            "full_pairs": f"({a},{b}) miss={miss}",
        })

    # Write CSVs
    summary_rows = []
    for level_name, st_dict in [
        ("unit_all", unit_stats),
        ("unit_win_to_fail", unit_stats_dir["win_to_fail"]),
        ("unit_fail_to_win", unit_stats_dir["fail_to_win"]),
        ("trial_all", trial_stats),
        ("trial_win_to_fail", trial_stats_dir["win_to_fail"]),
        ("trial_fail_to_win", trial_stats_dir["fail_to_win"]),
        ("loo_ge50", loo_stats),
    ]:
        tot = sum(st_dict.values())
        summary_rows.append({
            "level": level_name,
            "total": tot,
            "unchanged": st_dict["unchanged"],
            "disappear": st_dict["disappear"],
            "non_unique": st_dict["non_unique"],
            "replaced": st_dict["replaced"],
        })

    write_csv(
        "summary_onemark.csv",
        ["level", "total", "unchanged", "disappear", "non_unique", "replaced"],
        summary_rows,
    )
    write_csv(
        "critical_flips_onemark.csv",
        ["direction", "item", "source", "model", "model_name", "wins", "runs", "trial_weight", "outcome", "new_full_count", "new_full_pairs"],
        critical_flips,
    )
    write_csv(
        "loo_strict_onemark.csv",
        ["mode", "dropped_item", "source", "outcome", "full_count", "full_pairs"],
        loo_rows,
    )


if __name__ == "__main__":
    main()
