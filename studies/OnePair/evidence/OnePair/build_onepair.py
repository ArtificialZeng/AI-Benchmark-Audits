#!/usr/bin/env python3
"""Standard-library generator for standalone offline interactive report OnePair.html."""

import csv
import json
import os
from itertools import combinations

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_data():
    with open(os.path.join(BASE_DIR, "agents.csv"), newline="", encoding="utf-8") as f:
        agents = sorted(list(csv.DictReader(f)), key=lambda r: int(r["model"]))

    with open(os.path.join(BASE_DIR, "people.csv"), newline="", encoding="utf-8") as f:
        people = {
            r["item"].strip(): [int(r["positives"]), int(r["trials"])]
            for r in csv.DictReader(f)
        }

    all_item_ids = sorted(people.keys(), key=int)
    pos_items = sorted([i for i, (p, _t) in people.items() if p > 0], key=int)
    pos_set = set(pos_items)

    sys_ids = [a["model"].strip() for a in agents]
    sys_codes = {m: f"S{int(m):02d}" for m in sys_ids}
    sys_names = {a["model"].strip(): a["name"].strip() for a in agents}
    systems = [
        {
            "code": sys_codes[a["model"].strip()],
            "idx": int(a["model"]),
            "name": a["name"].strip(),
            "year": a["date"][:4],
            "crosscheck": int(a["crosscheck"]),
        }
        for a in agents
    ]

    item_meta = {}
    raw_pos_cells = {}
    raw_all_cells = {}
    item_family = {}
    with open(os.path.join(BASE_DIR, "results.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            i = r["item"].strip()
            m = r["model"].strip()
            raw_all_cells[(m, i)] = [int(r["wins"]), int(r["runs"])]
            item_family[i] = r["family"].strip()
            if i not in pos_set:
                continue
            raw_pos_cells[(sys_codes[m], i)] = [int(r["wins"]), int(r["runs"])]
            if i not in item_meta:
                item_meta[i] = {
                    "id": int(i),
                    "source": r["source"].strip(),
                    "timing": r["timing"].strip(),
                    "minutes": round(float(r["minutes"]), 2),
                    "hp": people[i][0],
                    "ht": people[i][1],
                    "fam": int(r["family"]),
                }

    items = [item_meta[i] for i in pos_items]
    matrix = []
    missing_total = 0
    for i in pos_items:
        row = []
        for s in systems:
            v = raw_pos_cells.get((s["code"], i), None)
            if v is None:
                missing_total += 1
            row.append(v)
        matrix.append(row)

    # Full 228-task comparison (reminder that 165 tasks are filtered from 228)
    def eval_best(item_list, pred):
        cov = {
            m: {i for i in item_list if (m, i) in raw_all_cells and pred(*raw_all_cells[(m, i)])}
            for m in sys_ids
        }
        b1_val, b1_m = max((len(cov[m]), m) for m in sys_ids)
        b2_val = 0
        b2_pairs = []
        for a, b in combinations(sys_ids, 2):
            u = len(cov[a] | cov[b])
            if u > b2_val:
                b2_val = u
                b2_pairs = [f"{sys_names[a]} + {sys_names[b]}"]
            elif u == b2_val:
                b2_pairs.append(f"{sys_names[a]} + {sys_names[b]}")
        return {
            "n": len(item_list),
            "best1": b1_val,
            "best1_name": sys_names[b1_m],
            "best2": b2_val,
            "best2_count": len(b2_pairs),
            "best2_pairs": b2_pairs,
        }

    all228_half = eval_best(all_item_ids, lambda w, n: 2 * w >= n)
    all228_strict = eval_best(all_item_ids, lambda w, n: 2 * w > n)
    pos165_strict_ties = eval_best(pos_items, lambda w, n: 2 * w > n)["best2_pairs"]

    # Load blindpick_summary.csv (LOFO 52 groups & LOIO 165 folds)
    blindpick = {}
    with open(os.path.join(BASE_DIR, "blindpick_summary.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = f"{r['rule']}_{r['scheme']}"
            blindpick[key] = {
                "rule": r["rule"],
                "scheme": r["scheme"],
                "n_items": int(r["n_items"]),
                "n_folds": int(r["n_folds"]),
                "oracle_pair_cov": int(r["oracle_pair_cov"]),
                "oracle_single_cov": int(r["oracle_single_cov"]),
                "blind_pair_cov": int(r["blind_pair_cov"]),
                "blind_pair_fail_items": r["blind_pair_fail_items"],
                "blind_pair_unique_selected": int(r["blind_pair_unique_selected"]),
                "blind_pair_tie_folds": int(r["blind_pair_tie_folds"]),
                "blind_single_cov": int(r["blind_single_cov"]),
                "tied_min": int(r["tied_union_test_min_total"]),
                "tied_max": int(r["tied_union_test_max_total"]),
                "tied_mean": round(float(r["tied_union_test_mean_total"]), 2),
                "selected_pairs": [
                    " + ".join(sys_names[x] for x in p.split("+"))
                    for p in r["blind_pair_selected_list"].split(";")
                    if p
                ],
            }

    # Load summary_onemark.csv and critical_flips_onemark.csv
    onemark_summary = []
    with open(os.path.join(BASE_DIR, "summary_onemark.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            onemark_summary.append({
                "level": r["level"],
                "total": int(r["total"]),
                "unchanged": int(r["unchanged"]),
                "disappear": int(r["disappear"]),
                "non_unique": int(r["non_unique"]),
                "replaced": int(r["replaced"]),
            })

    onemark_flips = []
    with open(os.path.join(BASE_DIR, "critical_flips_onemark.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            raw_pairs = r["new_full_pairs"].strip()
            pretty_pairs = ""
            if raw_pairs:
                parts = []
                for p in raw_pairs.split(";"):
                    a, b = p.strip("()").split(",")
                    parts.append(f"{sys_codes[a.strip()]}+{sys_codes[b.strip()]}")
                pretty_pairs = ", ".join(parts)
            onemark_flips.append({
                "direction": r["direction"],
                "item": int(r["item"]),
                "source": r["source"],
                "model_code": sys_codes[r["model"].strip()],
                "model_name": r["model_name"].strip(),
                "wins": int(r["wins"]),
                "runs": int(r["runs"]),
                "trial_weight": int(r["trial_weight"]),
                "outcome": r["outcome"],
                "new_full_count": int(r["new_full_count"]),
                "new_full_pairs": pretty_pairs,
            })

    # Load budgets.csv (draws = 4)
    budgets_d4 = []
    with open(os.path.join(BASE_DIR, "budgets.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(r["draws"]) == 4:
                budgets_d4.append({
                    "rule": r["rule"],
                    "mean_hits": round(float(r["mean_hits"]), 2),
                    "guaranteed": int(r["guaranteed"]),
                    "never": int(r["never"]),
                    "all_pct": round(float(r["all_fraction"]) * 100.0, 2),
                })

    # Load matchbudget_complete_pairs.csv (105 complete pairs)
    mb_pairs = []
    with open(os.path.join(BASE_DIR, "matchbudget_complete_pairs.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            mb_pairs.append({
                "rank_c2": int(r["rank_exp_c2"]),
                "rank_all_c2": int(r["rank_all_c2"]),
                "rank_c3": int(r["rank_exp_c3"]),
                "a": sys_codes[r["model_a"].strip()],
                "b": sys_codes[r["model_b"].strip()],
                "name_a": r["name_a"].strip(),
                "name_b": r["name_b"].strip(),
                "exp_c2": round(float(r["exp_cov_c2"]), 2),
                "all_c2": round(float(r["all_cov_c2_pct"]), 2),
                "z_c2": int(r["zero_tasks_c2"]),
                "exp_c3": round(float(r["exp_cov_c3"]), 2),
                "all_c3": round(float(r["all_cov_c3_pct"]), 2),
                "z_c3": int(r["zero_tasks_c3"]),
            })

    # Threshold summary statistics
    code_to_idx = {s["code"]: idx for idx, s in enumerate(systems)}
    n_items = len(items)

    def passes(cell, mode):
        if cell is None:
            return False
        w, n = cell
        if mode == "any":
            return w > 0
        if mode == "half":
            return 2 * w >= n
        if mode == "strict":
            return 2 * w > n
        if mode == "two_thirds":
            return 3 * w >= 2 * n
        if mode == "three_quarters":
            return 4 * w >= 3 * n
        if mode == "all":
            return w == n
        raise ValueError(mode)

    def min_cover_size(cov_sets):
        codes = list(cov_sets.keys())
        union_all = set().union(*cov_sets.values())
        if len(union_all) < n_items:
            return None, 0, len(union_all)
        for k in range(1, 5):
            cnt = 0
            for combo in combinations(codes, k):
                if len(set().union(*(cov_sets[c] for c in combo))) == n_items:
                    cnt += 1
            if cnt > 0:
                return k, cnt, n_items
        return None, 0, len(union_all)

    mode_stats = {}
    summary_rows = []
    for mode in ["any", "half", "strict", "two_thirds", "three_quarters", "all"]:
        cov = {
            s["code"]: {ii for ii in range(n_items) if passes(matrix[ii][code_to_idx[s["code"]]], mode)}
            for s in systems
        }
        best1_val, best1_code = max((len(v), k) for k, v in cov.items())
        best2_val = 0
        best2_pairs = []
        for a, b in combinations([s["code"] for s in systems], 2):
            u = len(cov[a] | cov[b])
            if u > best2_val:
                best2_val = u
                best2_pairs = [(a, b)]
            elif u == best2_val:
                best2_pairs.append((a, b))
        min_k, min_cnt, union_sz = min_cover_size(cov)
        mode_stats[mode] = {
            "union": union_sz,
            "best1": best1_val,
            "best1_code": best1_code,
            "best2": best2_val,
            "best2_tie_count": len(best2_pairs),
            "min_systems": min_k,
            "min_sets_count": min_cnt,
        }
        summary_rows.append({
            "threshold": mode,
            "n_tasks": n_items,
            "union_covered": union_sz,
            "best_single": best1_val,
            "best_single_code": best1_code,
            "best_pair": best2_val,
            "best_pair_ties": len(best2_pairs),
            "min_systems_full": "" if min_k is None else min_k,
            "n_minimal_sets": min_cnt,
            "missing_cells": missing_total,
        })

    # Two 3/6 boundary tasks for S16 + S23
    boundary_items = []
    idx16, idx23 = code_to_idx["S16"], code_to_idx["S23"]
    for ii, meta in enumerate(items):
        c16 = matrix[ii][idx16]
        c23 = matrix[ii][idx23]
        if not (passes(c16, "strict") or passes(c23, "strict")):
            strict_passers = [
                f"{systems[si]['name']} ({matrix[ii][si][0]}/{matrix[ii][si][1]})"
                for si in range(len(systems))
                if passes(matrix[ii][si], "strict")
            ]
            boundary_items.append({
                "id": meta["id"],
                "source": meta["source"],
                "timing": meta["timing"],
                "minutes": meta["minutes"],
                "hp": meta["hp"],
                "ht": meta["ht"],
                "s16": c16,
                "s23": c23,
                "strict_passers": strict_passers,
            })

    summary_path = os.path.join(BASE_DIR, "frontpair_summary.csv")
    with open(summary_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_rows)

    # Load equalcost_summary.csv and budgetshift_summary.csv (4 total draws vs 4 draws each)
    equalcost_rows = {}
    with open(os.path.join(BASE_DIR, "equalcost_summary.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            equalcost_rows[r["threshold"].strip()] = {
                "full_single_exp": round(float(r["full_best_single_exp"]), 2),
                "full_single_all_pct": round(float(r["full_best_single_all_pct"]), 2),
                "full_mixed_exp": round(float(r["full_best_mixed_exp"]), 2),
                "full_mixed_all_pct": round(float(r["full_best_mixed_all_pct"]), 2),
                "full_diff": round(float(r["full_diff_exp_m_minus_s"]), 2),
                "lofo_single_exp": round(float(r["lofo_single_exp_total"]), 2),
                "lofo_mixed_exp": round(float(r["lofo_mixed_exp_total"]), 2),
                "lofo_diff": round(float(r["lofo_diff_exp_m_minus_s"]), 2),
                "lofo_m_beats_s": int(r["lofo_m_beats_s_folds"]),
                "lofo_s_beats_m": int(r["lofo_s_beats_m_folds"]),
                "lofo_ties": int(r["lofo_tie_folds"]),
            }

    budgetshift_b4 = {}
    with open(os.path.join(BASE_DIR, "budgetshift_summary.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(r["budget"]) == 4 and r["item_set"].strip() in ("pos_gt_0", "all_228"):
                budgetshift_b4[r["item_set"].strip()] = {
                    "n_items": int(r["n_items"]),
                    "n_families": int(r["n_families"]),
                    "n_models": int(r["n_complete_models"]),
                    "full_single_exp": round(float(r["full_best_single_exp"]), 2),
                    "full_single_all_pct": round(float(r["full_best_single_all_pct"]), 2),
                    "full_mixed_exp": round(float(r["full_best_mixed_exp"]), 2),
                    "full_mixed_all_pct": round(float(r["full_best_mixed_all_pct"]), 2),
                    "full_diff": round(float(r["full_diff_m_minus_s"]), 2),
                    "lofo_single_exp": round(float(r["lofo_single_exp"]), 2),
                    "lofo_mixed_exp": round(float(r["lofo_mixed_exp"]), 2),
                    "lofo_diff": round(float(r["lofo_diff_m_minus_s"]), 2),
                    "lofo_m_beats_s": int(r["lofo_m_beats_s"]),
                    "lofo_s_beats_m": int(r["lofo_s_beats_m"]),
                    "lofo_ties": int(r["lofo_ties"]),
                }

    payload = {
        "systems": systems,
        "items": items,
        "matrix": matrix,
        "missing_total": missing_total,
        "mode_stats": mode_stats,
        "pos165_strict_ties": pos165_strict_ties,
        "all228_half": all228_half,
        "all228_strict": all228_strict,
        "blindpick": blindpick,
        "onemark_summary": onemark_summary,
        "onemark_flips": onemark_flips,
        "boundary_items": boundary_items,
        "budgets_d4": budgets_d4,
        "mb_top": mb_pairs[:12],
        "mb_total": len(mb_pairs),
        "mb_nonzero_c2": sum(1 for p in mb_pairs if p["all_c2"] > 0),
        "mb_nonzero_c3": sum(1 for p in mb_pairs if p["all_c3"] > 0),
        "equalcost": equalcost_rows,
        "budgetshift_b4": budgetshift_b4,
    }
    return payload, summary_path


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>One pair covered 165 tasks. Choosing before seeing each group covered 164.</title>
<style>
:root{
  --bg:#f5f6f8;--card:#ffffff;--ink:#141b2d;--muted:#4f5a70;--line:#e3e7ee;
  --accent:#1e40af;--accent-soft:#eef3ff;
  --shared:#0f766e;--shared-bg:#ccf5ef;
  --onlya:#1d4ed8;--onlya-bg:#dbeafe;
  --onlyb:#c2410c;--onlyb-bg:#ffedd5;
  --uncov:#b91c1c;--uncov-bg:#fee2e2;
  --shadow:0 1px 3px rgba(15,23,42,.06),0 1px 2px rgba(15,23,42,.04);
  --radius:14px;
}
@media(prefers-color-scheme:dark){
  :root{
    --bg:#0b1120;--card:#131c31;--ink:#f1f5f9;--muted:#9aa6bc;--line:#25324c;
    --accent:#60a5fa;--accent-soft:#172554;
    --shared:#2dd4bf;--shared-bg:#134e4a;
    --onlya:#60a5fa;--onlya-bg:#1e3a8a;
    --onlyb:#fb923c;--onlyb-bg:#7c2d12;
    --uncov:#f87171;--uncov-bg:#7f1d1d;
  }
}
*{box-sizing:border-box}
body{
  margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans SC",Helvetica,Arial,sans-serif;
  line-height:1.6;-webkit-font-smoothing:antialiased;
}
.wrap{max-width:1160px;margin:0 auto;padding:22px 16px 56px}
header{
  display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start;justify-content:space-between;
  margin-bottom:16px;
}
.title-box h1{margin:0;font-size:clamp(1.4rem,2.8vw,1.95rem);letter-spacing:-.02em;line-height:1.25}
.subtitle{margin:8px 0 0;color:var(--muted);font-size:.95rem;max-width:780px}
.lang-toggle{
  display:inline-flex;border:1px solid var(--line);border-radius:999px;background:var(--card);
  overflow:hidden;box-shadow:var(--shadow);flex-shrink:0;
}
.lang-toggle button{
  border:0;background:transparent;color:var(--muted);padding:8px 15px;font-size:.86rem;
  font-weight:600;cursor:pointer;
}
.lang-toggle button:focus-visible,select:focus-visible,.chip:focus-visible,.filter-btn:focus-visible,.cell:focus-visible{
  outline:2px solid var(--accent);outline-offset:2px;
}
.lang-toggle button.active{background:var(--accent);color:#fff}
.hero-grid{
  display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-bottom:16px;
}
.hero-box{
  background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
  padding:16px 18px;box-shadow:var(--shadow);
}
.hero-box .tag{font-size:.8rem;font-weight:700;color:var(--accent);margin-bottom:8px}
.triad{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;text-align:center}
.triad .num{font-size:1.7rem;font-weight:800;font-variant-numeric:tabular-nums;line-height:1.15}
.triad .cap{font-size:.76rem;color:var(--muted);margin-top:3px}
.banner{
  background:var(--accent-soft);border:1px solid rgba(30,64,175,.2);border-radius:var(--radius);
  padding:12px 15px;font-size:.89rem;margin-bottom:16px;color:var(--ink);
}
.banner a,footer a,#method-body a{color:var(--accent);font-weight:600;text-decoration:none}
.banner a:hover,footer a:hover,#method-body a:hover{text-decoration:underline}
.card{
  background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
  padding:18px;margin-bottom:16px;box-shadow:var(--shadow);
}
.card h2{margin:0 0 8px;font-size:1.08rem;letter-spacing:-.01em}
.card p{margin:0 0 10px;font-size:.9rem;color:var(--muted)}
.card p.lead{color:var(--ink)}
.controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;align-items:end}
label{display:block;font-size:.78rem;font-weight:600;color:var(--muted);margin-bottom:4px}
select{
  width:100%;padding:9px 10px;border:1px solid var(--line);border-radius:10px;
  background:var(--card);color:var(--ink);font-size:.9rem;font-weight:500;
}
.presets{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.chip{
  border:1px solid var(--line);background:var(--bg);color:var(--ink);padding:7px 12px;
  border-radius:999px;font-size:.8rem;font-weight:600;cursor:pointer;
}
.chip:hover{border-color:var(--accent);color:var(--accent)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:16px 0 8px}
.kpi{border:1px solid var(--line);border-radius:12px;padding:12px;background:var(--bg)}
.kpi .val{font-size:1.5rem;font-weight:800;line-height:1.15;font-variant-numeric:tabular-nums}
.kpi .lbl{font-size:.78rem;color:var(--muted);margin-top:3px}
.kpi.shared .val{color:var(--shared)}
.kpi.onlya .val{color:var(--onlya)}
.kpi.onlyb .val{color:var(--onlyb)}
.kpi.uncov .val{color:var(--uncov)}
.bar-wrap{height:15px;border-radius:999px;overflow:hidden;display:flex;background:var(--line);margin:10px 0 6px}
.bar-seg{height:100%;transition:width .2s ease}
.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:.8rem;color:var(--muted);margin-bottom:10px;align-items:center}
.dot{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:middle}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
.filter-btn{
  border:1px solid var(--line);background:var(--card);color:var(--muted);padding:6px 12px;
  border-radius:999px;font-size:.78rem;font-weight:600;cursor:pointer;
}
.filter-btn.active{background:var(--ink);color:var(--card);border-color:var(--ink)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(78px,1fr));gap:6px}
.cell{
  border-radius:9px;padding:7px 4px;text-align:center;cursor:pointer;border:1px solid transparent;
  font-variant-numeric:tabular-nums;background:var(--bg);color:inherit;
  display:flex;flex-direction:column;align-items:center;justify-content:center;
}
.cell:hover{border-color:var(--ink)}
.cell.selected{outline:2px solid var(--accent);outline-offset:1px}
.cell.hidden{display:none}
.cell.st-shared{background:var(--shared-bg);color:var(--shared)}
.cell.st-onlya{background:var(--onlya-bg);color:var(--onlya)}
.cell.st-onlyb{background:var(--onlyb-bg);color:var(--onlyb)}
.cell.st-uncov{background:var(--uncov-bg);color:var(--uncov)}
.cell .tid{font-size:.7rem;font-weight:700}
.cell .cnt{font-size:.74rem;font-weight:700;white-space:nowrap;margin-top:2px}
.cell .miss-tag{font-size:.63rem;opacity:.85}
.inline-detail{
  grid-column:1 / -1;padding:12px 14px;border-radius:11px;border:1px solid var(--accent);
  background:var(--accent-soft);font-size:.87rem;color:var(--ink);text-align:left;
  display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;justify-content:space-between;
}
.close-btn{
  border:1px solid var(--line);background:var(--card);color:var(--ink);
  border-radius:8px;padding:4px 10px;font-size:.78rem;font-weight:600;cursor:pointer;
}
.table-wrap{max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-size:.84rem;font-variant-numeric:tabular-nums}
th,td{padding:8px 9px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{color:var(--muted);font-size:.76rem}
.two-col{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}
.callout{
  border-left:3px solid var(--accent);padding:8px 12px;background:var(--bg);
  border-radius:0 10px 10px 0;font-size:.88rem;margin:10px 0 0;color:var(--ink);
}
footer{margin-top:24px;font-size:.82rem;color:var(--muted);text-align:center}
@media(max-width:600px){
  .grid{grid-template-columns:repeat(auto-fill,minmax(66px,1fr));gap:5px}
  .cell .cnt{font-size:.69rem}
  .card{padding:14px}
  .triad .num{font-size:1.4rem}
}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="title-box">
      <h1 data-i18n="title">One pair covered 165 tasks. Choosing before seeing each group covered 164.</h1>
      <p class="subtitle" data-i18n="subtitle"></p>
    </div>
    <div class="lang-toggle" role="group" aria-label="Language">
      <button id="btn-en" type="button" onclick="setLang('en')">EN</button>
      <button id="btn-zh" type="button" onclick="setLang('zh')">中文</button>
    </div>
  </header>

  <div class="hero-grid">
    <div class="hero-box">
      <div class="tag" data-i18n="hero_half_tag">Threshold ≥ 50% (165 tasks with human success)</div>
      <div class="triad">
        <div><div class="num">165</div><div class="cap" data-i18n="hero_posthoc">Post-hoc pair</div></div>
        <div><div class="num">164</div><div class="cap" data-i18n="hero_lofo">Held-out (52 groups)</div></div>
        <div><div class="num">163</div><div class="cap" data-i18n="hero_single">Best single system</div></div>
      </div>
    </div>
    <div class="hero-box">
      <div class="tag" data-i18n="hero_strict_tag">Strict majority &gt; 50% (same 165 tasks)</div>
      <div class="triad">
        <div><div class="num">163</div><div class="cap" data-i18n="hero_posthoc">Post-hoc pair</div></div>
        <div><div class="num">162</div><div class="cap" data-i18n="hero_lofo">Held-out (52 groups)</div></div>
        <div><div class="num">162</div><div class="cap" data-i18n="hero_single">Best single system</div></div>
      </div>
    </div>
  </div>

  <p class="note" id="hero-note" style="margin:-6px 0 14px;color:var(--muted);font-size:.86rem"></p>
  <div class="banner" id="banner-text"></div>

  <section class="card">
    <h2 data-i18n="controls_h">Compare any two systems and pass threshold</h2>
    <div class="controls">
      <div>
        <label for="sel-a" data-i18n="lbl_a">System A</label>
        <select id="sel-a"></select>
      </div>
      <div>
        <label for="sel-b" data-i18n="lbl_b">System B</label>
        <select id="sel-b"></select>
      </div>
      <div>
        <label for="sel-rule" data-i18n="lbl_rule">Pass threshold</label>
        <select id="sel-rule">
          <option value="half" data-i18n="opt_half">≥ 50% (at least half of runs)</option>
          <option value="strict" data-i18n="opt_strict">&gt; 50% (strictly more than half)</option>
          <option value="any" data-i18n="opt_any">&gt; 0% (at least one win)</option>
          <option value="two_thirds" data-i18n="opt_23">≥ 2/3</option>
          <option value="three_quarters" data-i18n="opt_34">≥ 3/4</option>
          <option value="all" data-i18n="opt_all">= 100% (all runs pass)</option>
        </select>
      </div>
    </div>
    <div class="presets">
      <button class="chip" type="button" onclick="applyPreset('S16','S23','half')" data-i18n="pre_half">Unique full pair (≥50%)</button>
      <button class="chip" type="button" onclick="applyPreset('S16','S23','strict')" data-i18n="pre_strict">Same pair under &gt;50%</button>
      <button class="chip" type="button" onclick="applyPreset('S19','S23','strict')" data-i18n="pre_best_strict">One of five tied pairs (&gt;50%)</button>
      <button class="chip" type="button" onclick="applyPreset('S22','S23','half')" data-i18n="pre_runner">Second by ≥2/4 resampling</button>
    </div>

    <div class="kpis">
      <div class="kpi"><div class="val" id="k-cov">-</div><div class="lbl" data-i18n="k_cov">Combined coverage</div></div>
      <div class="kpi shared"><div class="val" id="k-shared">-</div><div class="lbl" data-i18n="k_shared">Shared</div></div>
      <div class="kpi onlya"><div class="val" id="k-onlya">-</div><div class="lbl" id="lbl-onlya">Only A</div></div>
      <div class="kpi onlyb"><div class="val" id="k-onlyb">-</div><div class="lbl" id="lbl-onlyb">Only B</div></div>
      <div class="kpi uncov"><div class="val" id="k-uncov">-</div><div class="lbl" data-i18n="k_uncov">Uncovered</div></div>
      <div class="kpi"><div class="val" id="k-miss">-</div><div class="lbl" data-i18n="k_miss">Missing scores (A / B)</div></div>
    </div>

    <div class="bar-wrap" aria-hidden="true">
      <div class="bar-seg" id="b-shared" style="background:var(--shared)"></div>
      <div class="bar-seg" id="b-onlya" style="background:var(--onlya)"></div>
      <div class="bar-seg" id="b-onlyb" style="background:var(--onlyb)"></div>
      <div class="bar-seg" id="b-uncov" style="background:var(--uncov)"></div>
    </div>
    <div class="legend">
      <span><i class="dot" style="background:var(--shared)"></i><span data-i18n="k_shared">Shared</span></span>
      <span><i class="dot" style="background:var(--onlya)"></i><span id="leg-a">Only A</span></span>
      <span><i class="dot" style="background:var(--onlyb)"></i><span id="leg-b">Only B</span></span>
      <span><i class="dot" style="background:var(--uncov)"></i><span data-i18n="k_uncov">Uncovered</span></span>
      <span style="margin-left:auto;font-weight:600" id="miss-note"></span>
    </div>

    <div class="filters">
      <button class="filter-btn active" type="button" data-f="all" onclick="setFilter('all')" data-i18n="f_all">All 165</button>
      <button class="filter-btn" type="button" data-f="shared" onclick="setFilter('shared')" data-i18n="k_shared">Shared</button>
      <button class="filter-btn" type="button" data-f="onlya" onclick="setFilter('onlya')" data-i18n="f_onlya">Only A</button>
      <button class="filter-btn" type="button" data-f="onlyb" onclick="setFilter('onlyb')" data-i18n="f_onlyb">Only B</button>
      <button class="filter-btn" type="button" data-f="uncov" onclick="setFilter('uncov')" data-i18n="k_uncov">Uncovered</button>
      <button class="filter-btn" type="button" data-f="miss" onclick="setFilter('miss')" data-i18n="f_miss">Has missing</button>
    </div>

    <div class="grid" id="task-grid" role="list"></div>
    <p class="note" id="detail-hint" style="margin-top:10px" data-i18n="detail_hint"></p>
  </section>

  <section class="card" id="budget-compare">
    <h2 data-i18n="bc_h">Four draws each vs four total draws per task</h2>
    <p class="lead" id="bc-p"></p>
    <div class="table-wrap">
      <table id="bc-table"></table>
    </div>
    <p class="note" id="bc-note" style="margin-top:8px"></p>
  </section>

  <section class="card">
    <h2 data-i18n="lofo_h">Leave-one-family-out check across 52 task groups</h2>
    <p class="lead" id="lofo-p"></p>
    <div class="table-wrap">
      <table id="lofo-table"></table>
    </div>
    <div class="callout" id="filter-228"></div>
  </section>

  <div class="two-col">
    <section class="card">
      <h2 data-i18n="bound_h">Strict majority (&gt;50%) and the two 3/6 boundary tasks</h2>
      <p class="lead" id="bound-p"></p>
      <div class="table-wrap">
        <table id="bound-table"></table>
      </div>
    </section>

    <section class="card">
      <h2 data-i18n="flip_h">Single-run flip check across 4,333 system-task pairs</h2>
      <p class="lead" id="flip-p"></p>
      <div class="table-wrap">
        <table id="flip-table"></table>
      </div>
    </section>
  </div>

  <div class="two-col">
    <section class="card">
      <h2 data-i18n="resamp_h">Fixed 4-draw resampling for the winning pair</h2>
      <p data-i18n="resamp_note"></p>
      <div class="table-wrap">
        <table id="budget-table"></table>
      </div>
    </section>

    <section class="card">
      <h2 data-i18n="mb_h">Top 12 of 105 complete pairs under independent resampling</h2>
      <p data-i18n="mb_note"></p>
      <div class="table-wrap">
        <table id="mb-table"></table>
      </div>
    </section>
  </div>

  <section class="card">
    <h2 data-i18n="method_h">Source, method, and interpretation boundaries</h2>
    <div id="method-body" style="font-size:.9rem"></div>
  </section>

  <footer>
    <span data-i18n="footer">Offline interactive report based on public data from</span>
    <a href="https://metr.org/time-horizons/" target="_blank" rel="noopener noreferrer">https://metr.org/time-horizons/</a>
  </footer>
</div>

<script>
const DATA = __DATA_JSON__;

const I18N = {
  en: {
    title: "One pair covered 165 tasks. Choosing before seeing each group covered 164.",
    subtitle: "A post-hoc pair-selection study of 23 public METR TH1.1 systems on the 165 tasks where at least one human attempt succeeded. System names come directly from the public metadata, while individual tasks remain numbered anonymously.",
    hero_half_tag: "Threshold ≥ 50% (165 tasks with human success)",
    hero_strict_tag: "Strict majority > 50% (same 165 tasks)",
    hero_posthoc: "Post-hoc pair",
    hero_lofo: "Held-out (52 groups)",
    hero_single: "Best single system",
    banner: "This report describes historical public benchmark counts only. It does <em>not</em> claim that humans are replaced, represent an official METR conclusion, or predict future success rates. Missing system scores are labeled <strong>Miss</strong> and never imputed. Data source <a href=\"https://metr.org/time-horizons/\" target=\"_blank\" rel=\"noopener noreferrer\">https://metr.org/time-horizons/</a>",
    controls_h: "Compare any two systems and pass threshold",
    lbl_a: "System A",
    lbl_b: "System B",
    lbl_rule: "Pass threshold",
    opt_half: "≥ 50% (at least half of runs)",
    opt_strict: "> 50% (strictly more than half)",
    opt_any: "> 0% (at least one win)",
    opt_23: "≥ 2/3",
    opt_34: "≥ 3/4",
    opt_all: "= 100% (all runs pass)",
    pre_half: "Unique full pair (≥50%)",
    pre_strict: "Same pair under >50%",
    pre_best_strict: "One of five tied pairs (>50%)",
    pre_runner: "Second by ≥2/4 resampling",
    k_cov: "Combined coverage",
    k_shared: "Shared",
    k_uncov: "Uncovered",
    k_miss: "Missing scores (A / B)",
    f_all: "All 165",
    f_onlya: "Only A",
    f_onlyb: "Only B",
    f_miss: "Has missing",
    detail_hint: "Select any task cell (click or press Enter) to open its raw wins/runs counts right next to that cell.",
    only_prefix: "Only ",
    miss_total_note: "Total missing in the 23 × 165 grid is 18 cells.",
    lofo_h: "Leave-one-family-out check across 52 task groups",
    lofo_p: "Each of the 52 folds hides one entire task family and picks one pair from the remaining tasks alone. It ranks pairs by largest covered union first, then largest sum of the two systems' individual passing counts, and finally smallest system ID numbers. On the hidden family, each task counts as covered if either selected system passes it.",
    filter_228: "<strong>All 228 tasks reminder.</strong> The 165 tasks are filtered from 228 public tasks by requiring at least one human success. On all 228 tasks at ≥50%, the best pair (GPT-5.1-Codex-Max (Inspect) and Claude Mythos Preview (early)) covers <strong>211/228</strong>, and the best single system (Claude Mythos Preview (early)) covers <strong>208/228</strong>.",
    bound_h: "Strict majority (>50%) and the two 3/6 boundary tasks",
    bound_p: "At ≥50%, GPT-5.1-Codex-Max (Inspect) and Claude Mythos Preview (early) form the unique full-coverage pair among 253 pairs (151 shared, 2 only GPT-5.1-Codex-Max (Inspect), 12 only Claude Mythos Preview (early)). Raising the bar to strictly >50% drops that pair to 163/165 (147 shared, 1 only GPT-5.1-Codex-Max (Inspect), 15 only Claude Mythos Preview (early), 2 uncovered). Five pairs tie at 163/165 rather than a single runner-up, and covering all 165 tasks requires at least <strong>4 systems</strong> (4 minimal groups of four).",
    flip_h: "Single-run flip check across 4,333 system-task pairs",
    flip_p: "Flipping a single run outcome across all 20,193 runs (4,333 system-task cells) leaves 4,329 cells unchanged. Four cells change whether a unique full-coverage pair exists at ≥50%. Two win-to-fail flips remove the full pair completely, and two fail-to-win flips turn it into a tie with additional full pairs.",
    resamp_h: "Fixed 4-draw resampling for the winning pair",
    resamp_note: "Exact without-replacement resampling of 4 runs per system from the winning pair's historical pool (1,320 runs per panel).",
    mb_h: "Top 12 of 105 complete pairs under independent resampling",
    mb_note: "Historical independent without-replacement resampling across 105 complete pairs. Only two pairs exceed 0% full-coverage probability at ≥2/4, and only one exceeds 0% at ≥3/4. Tied ranks share the same rank number and are never called a unique runner-up.",
    method_h: "Source, method, and interpretation boundaries",
    hero_note: "The 165 tasks are those with at least one successful human attempt among 228 public tasks. When hiding one group at a time, each fold may pick a different pair rather than keeping one fixed pair across all folds.",
    bc_h: "Four draws each vs four total draws per task",
    bc_p: "Drawing 4 runs from each of two systems spends 8 runs per task. Keeping the total budget at 4 runs per task (at least 1 success) compares spending all 4 runs on one system against splitting 4 runs across two systems. Under 52-group holdout on 165 tasks (15 complete systems), mixing trails a single system by 2.07 tasks (49 groups tied). Expanding to all 228 tasks leaves 13 complete systems and flips the gap to +0.62 tasks for mixing.",
    bc_note: "Post-hoc figures optimize after seeing every task, whereas holdout figures pick before seeing each hidden group. Neither strategy wins in every setting, so avoid treating one as universally better.",
    th_set: "Task set (systems)", th_mode: "Evaluation", th_mix: "Mixed (4 split)", th_sgl: "Single (4 same)", th_diff: "Mixed − Single", th_folds: "Holdout wins (M/S/Tie)",
    th_wr: "Wins / runs",
    footer: "Offline interactive report based on public data from",
    th_rule: "Rule", th_held: "Held-out pair", th_hsingle: "Held-out single", th_sel: "Pairs picked across 52 folds", th_fail: "Missed tasks",
    th_task: "Task", th_src: "Source / time", th_hum: "Human", th_pass: "Strict >50% passers",
    th_dir: "Flip", th_sys: "System", th_res: "Outcome", th_new: "Full pairs",
    th_mean: "Mean", th_guar: "Guaranteed", th_never: "Never", th_allp: "All-165 %",
    th_rank: "Rank", th_pair: "Pair", th_exp2: "Exp ≥2/4", th_p2: "All % ≥2/4", th_exp3: "Exp ≥3/4", th_p3: "All % ≥3/4",
    close: "Close",
    method_html: "<ul><li>All system names and scores come from the public METR Time Horizons 1.1 summary (<a href='https://metr.org/time-horizons/' target='_blank' rel='noopener noreferrer'>metr.org/time-horizons</a>). Individual tasks are numbered anonymously.</li><li>Threshold checks use exact integer comparison (for example, twice wins at least runs for ≥50%, and strictly greater for >50%).</li><li>Among 3,795 system-task cells in the 23 × 165 grid, 18 cells lack scores (GPT-4 0314 has 7, Claude 3.5 Sonnet (Old) (Inspect) has 2, o1-preview has 8, and Claude 3.5 Sonnet (New) (Inspect) has 1). They appear as Miss and count as non-passing.</li><li>These numbers summarize historical benchmark logs after the fact. They do not imply human replacement, official METR endorsements, or future task success rates.</li></ul>",
  },
  zh: {
    title: "看过全部成绩，能选出覆盖 165 题的组合。先隐藏一类再选，合计覆盖 164 题。",
    subtitle: "基于 METR TH1.1 公开 23 个系统的事后选对研究，限定在至少有一次人类成功的 165 道题。系统名称直接取自公开元数据，具体题目保留匿名编号。",
    hero_half_tag: "门槛 ≥ 50%（165 道有人类成功记录的题）",
    hero_strict_tag: "严格过半 > 50%（同一批 165 题）",
    hero_posthoc: "事后选对",
    hero_lofo: "整类留出（52 组）",
    hero_single: "最佳单系统",
    banner: "本报告仅描述历史公开评测记录，<strong>不能</strong>据此声称人类被取代、代表官方结论或预测未来成功率。缺少成绩的任务单元格明示为<strong>缺测（Miss）</strong>，不做填补。数据来源 <a href=\"https://metr.org/time-horizons/\" target=\"_blank\" rel=\"noopener noreferrer\">https://metr.org/time-horizons/</a>",
    controls_h: "比较任意两个系统与通过门槛",
    lbl_a: "系统 A",
    lbl_b: "系统 B",
    lbl_rule: "通过门槛",
    opt_half: "≥ 50%（至少达到一半）",
    opt_strict: "> 50%（严格超过一半）",
    opt_any: "> 0%（至少成功一次）",
    opt_23: "≥ 2/3",
    opt_34: "≥ 3/4",
    opt_all: "= 100%（全部通过）",
    pre_half: "唯一全覆盖对（≥50%）",
    pre_strict: "同一组合在 >50% 下",
    pre_best_strict: "五个并列最高对之一（>50%）",
    pre_runner: "≥2/4 重抽样期望第二名",
    k_cov: "合并覆盖",
    k_shared: "共有",
    k_uncov: "未覆盖",
    k_miss: "缺测格数（A / B）",
    f_all: "全部 165 题",
    f_onlya: "仅 A",
    f_onlyb: "仅 B",
    f_miss: "含缺测",
    detail_hint: "点击或按回车选中任意任务格，详情会就近展开在该格所在行下方。",
    only_prefix: "仅 ",
    miss_total_note: "23 × 165 矩阵共有 18 个缺测格。",
    lofo_h: "52 组整类留出检验",
    lofo_p: "全部 165 题分属 52 个任务类别。每一折留出一整个类别做测试，只用其余训练题选出一对系统。选对顺序依次为训练题并集覆盖最多、两系统各自达标数之和最大、系统编号较小者优先。在留出的测试类别中，每题只要两个选中系统里有一个达标就算覆盖。",
    filter_228: "<strong>全部 228 题对照提醒。</strong>这 165 题是从公开 228 题中筛出至少有一次人类成功的任务所得。若放回全部 228 题并按 ≥50% 计算，最佳组合（GPT-5.1-Codex-Max (Inspect) 与 Claude Mythos Preview (early)）覆盖 <strong>211/228</strong>，最佳单系统（Claude Mythos Preview (early)）覆盖 <strong>208/228</strong>。",
    bound_h: "严格超过一半（>50%）与两个 3/6 临界题",
    bound_p: "在 ≥50% 下，GPT-5.1-Codex-Max (Inspect) 与 Claude Mythos Preview (early) 是 253 对中唯一的全覆盖组合（共有 151，前者独有 2，后者独有 12）。改为严格 >50% 后，该组合降至 163/165（共有 147，前者独有 1，后者独有 15，未覆盖 2）。此时共有 5 组并列 163/165，不存在唯一次优对，实现 165 题全覆盖最少需要 <strong>4 个系统</strong>（共 4 组极小四系统集合）。",
    flip_h: "4,333 个系统题对的逐条单次翻转检验",
    flip_p: "在全部 20,193 次历史运行（4,333 个系统题对）中逐次翻转单条结果，有 4,329 个系统题对不改变 ≥50% 下唯一全覆盖对的结论，仅 4 个临界位置发生改变。两次由胜转败会使全覆盖对完全消失，两次由败转胜会使其不再唯一。",
    resamp_h: "获胜组合的固定四次无放回重抽样",
    resamp_note: "对获胜组合的历史运行池每系统固定无放回抽取 4 次（每组 1,320 次运行）的精确结果。",
    mb_h: "独立无放回重抽样下 105 组完整对（前 12 名）",
    mb_note: "源自历史独立无放回重抽样汇总。在 ≥2/4 下仅 2 组全覆盖概率大于 0%，在 ≥3/4 下仅 1 组大于 0%。期望相同的组合并列同一名次，不把其中之一称为唯一次优。",
    method_h: "来源、方法与解释边界",
    hero_note: "这 165 题是从公开 228 题中筛出至少有一次人类成功的任务。先隐藏一类再选时，每一折都可以选择不同的双系统组合，并不要求 52 折固定同一对。",
    bc_h: "各抽 4 次与每题一共 4 次的对照",
    bc_p: "两个系统各抽 4 次相当于每题合计跑 8 次。若改为每题一共只跑 4 次并按至少 1 次成功计分，则在 165 题（15 个可用系统）的 52 组先隐藏再选中，混合分配比单一系统少 2.07 题（其中 49 组持平）。若放回全部 228 题，可用完整系统由 15 个减为 13 个，混合分配反而多 0.62 题。",
    bc_note: "事后数值是在看过全部题目后选出的最好结果，先隐藏再选则是在看不到当前类别时决定。不同题集与可用系统数下结果会反转，不宜泛称哪种策略更好。",
    th_set: "题集（可用系统）", th_mode: "口径", th_mix: "混合（共 4 次）", th_sgl: "单一（共 4 次）", th_diff: "混合减单一", th_folds: "胜负（混/单/平）",
    th_wr: "赢次 / 总次",
    footer: "基于公开数据生成的离线交互报告，来源",
    th_rule: "规则", th_held: "留出选对覆盖", th_hsingle: "留出单系统", th_sel: "52 折实际选出的组合", th_fail: "未覆盖题号",
    th_task: "题号", th_src: "来源 / 时长", th_hum: "人类", th_pass: "严格 >50% 通过系统",
    th_dir: "方向", th_sys: "系统", th_res: "影响", th_new: "全覆盖对数",
    th_mean: "期望", th_guar: "保底", th_never: "永不命中", th_allp: "全165概率%",
    th_rank: "排名", th_pair: "系统对", th_exp2: "≥2/4期望", th_p2: "≥2/4全覆盖%", th_exp3: "≥3/4期望", th_p3: "≥3/4全覆盖%",
    close: "收起",
    method_html: "<ul><li>全部系统名称与成绩均取自 METR Time Horizons 1.1 公开汇总（<a href='https://metr.org/time-horizons/' target='_blank' rel='noopener noreferrer'>metr.org/time-horizons</a>），仅任务编号保持匿名。</li><li>门槛比较采用精确整数交叉相乘（≥50% 为赢次两倍不少于总次，>50% 为严格大于总次）。</li><li>23 × 165 矩阵共 3,795 格，其中 18 格缺测（GPT-4 0314 缺 7 题，Claude 3.5 Sonnet (Old) (Inspect) 缺 2 题，o1-preview 缺 8 题，Claude 3.5 Sonnet (New) (Inspect) 缺 1 题），均明示为 Miss 并按未通过计算。</li><li>本页仅是对历史评测日志的事后描述性分析，不代表人类被取代、官方结论或未来成功率。</li></ul>",
  }
};

let lang = (location.hash === "#zh") ? "zh" : "en";
let filterMode = "all";
let selectedIdx = null;
const codeToIdx = Object.fromEntries(DATA.systems.map((s, idx) => [s.code, idx]));
const codeToName = Object.fromEntries(DATA.systems.map(s => [s.code, s.name]));

function t(k){ return I18N[lang][k] || k; }

function passes(cell, rule){
  if(!cell) return false;
  const [w, n] = cell;
  if(rule === "any") return w > 0;
  if(rule === "half") return 2 * w >= n;
  if(rule === "strict") return 2 * w > n;
  if(rule === "two_thirds") return 3 * w >= 2 * n;
  if(rule === "three_quarters") return 4 * w >= 3 * n;
  if(rule === "all") return w === n;
  return false;
}

function fmtCell(cell){ return cell ? `${cell[0]}/${cell[1]}` : "Miss"; }

function syncDistinctOptions(changedId){
  const selA = document.getElementById("sel-a");
  const selB = document.getElementById("sel-b");
  if(selA.value === selB.value){
    const other = changedId === "sel-a" ? selB : selA;
    const alt = DATA.systems.find(s => s.code !== selA.value);
    if(alt) other.value = alt.code;
  }
  Array.from(selA.options).forEach(opt => { opt.disabled = (opt.value === selB.value); });
  Array.from(selB.options).forEach(opt => { opt.disabled = (opt.value === selA.value); });
}

function initSelectors(){
  const selA = document.getElementById("sel-a");
  const selB = document.getElementById("sel-b");
  DATA.systems.forEach(s => {
    selA.add(new Option(`${s.name} (${s.year})`, s.code));
    selB.add(new Option(`${s.name} (${s.year})`, s.code));
  });
  selA.value = "S16";
  selB.value = "S23";
  syncDistinctOptions("sel-a");
  selA.addEventListener("change", () => { syncDistinctOptions("sel-a"); render(); });
  selB.addEventListener("change", () => { syncDistinctOptions("sel-b"); render(); });
  document.getElementById("sel-rule").addEventListener("change", render);
}

function applyPreset(a, b, rule){
  const selA = document.getElementById("sel-a");
  const selB = document.getElementById("sel-b");
  selA.value = a;
  selB.value = b;
  syncDistinctOptions("sel-a");
  document.getElementById("sel-rule").value = rule;
  render();
}

function setFilter(f){
  filterMode = f;
  document.querySelectorAll(".filter-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.f === f);
  });
  render();
}

function setLang(l){
  lang = l;
  document.documentElement.lang = (l === "zh") ? "zh-CN" : "en";
  if(l === "zh" && location.hash !== "#zh") history.replaceState(null, "", "#zh");
  if(l === "en" && location.hash === "#zh") history.replaceState(null, "", location.pathname + location.search);
  document.getElementById("btn-en").classList.toggle("active", l === "en");
  document.getElementById("btn-zh").classList.toggle("active", l === "zh");
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const k = el.dataset.i18n;
    if(I18N[l][k] !== undefined) el.textContent = I18N[l][k];
  });
  document.getElementById("hero-note").textContent = t("hero_note");
  document.getElementById("bc-p").textContent = t("bc_p");
  document.getElementById("bc-note").textContent = t("bc_note");
  document.getElementById("banner-text").innerHTML = t("banner");
  document.getElementById("lofo-p").textContent = t("lofo_p");
  document.getElementById("filter-228").innerHTML = t("filter_228");
  document.getElementById("bound-p").innerHTML = t("bound_p");
  document.getElementById("flip-p").textContent = t("flip_p");
  document.getElementById("method-body").innerHTML = t("method_html");
  document.getElementById("miss-note").textContent = t("miss_total_note");
  renderStaticTables();
  render();
}

function renderStaticTables(){
  // Equal-budget 4 total draws table (165 vs 228 tasks)
  const b165 = DATA.budgetshift_b4["pos_gt_0"];
  const b228 = DATA.budgetshift_b4["all_228"];
  const mHold = lang === "zh" ? "先隐藏再选" : "Holdout";
  const mPost = lang === "zh" ? "事后最优" : "Post-hoc";
  const l165 = lang === "zh" ? "165 题（15 系统）" : "165 tasks (15 sys)";
  const l228 = lang === "zh" ? "228 题（13 系统）" : "228 tasks (13 sys)";
  const fmtSigned = v => (v > 0 ? "+" : "") + v.toFixed(2);
  document.getElementById("bc-table").innerHTML = `<thead><tr>
    <th>${t("th_set")}</th><th>${t("th_mode")}</th><th>${t("th_mix")}</th>
    <th>${t("th_sgl")}</th><th>${t("th_diff")}</th><th>${t("th_folds")}</th>
  </tr></thead><tbody>
    <tr><td>${l165}</td><td>${mPost}</td><td>${b165.full_mixed_exp.toFixed(2)} (${b165.full_mixed_all_pct.toFixed(0)}%)</td><td>${b165.full_single_exp.toFixed(2)} (${b165.full_single_all_pct.toFixed(0)}%)</td><td><strong>${fmtSigned(b165.full_diff)}</strong></td><td>—</td></tr>
    <tr><td>${l165}</td><td>${mHold} (52)</td><td>${b165.lofo_mixed_exp.toFixed(2)}</td><td>${b165.lofo_single_exp.toFixed(2)}</td><td><strong>${fmtSigned(b165.lofo_diff)}</strong></td><td>${b165.lofo_m_beats_s} / ${b165.lofo_s_beats_m} / ${b165.lofo_ties}</td></tr>
    <tr><td>${l228}</td><td>${mPost}</td><td>${b228.full_mixed_exp.toFixed(2)} (${b228.full_mixed_all_pct.toFixed(0)}%)</td><td>${b228.full_single_exp.toFixed(2)} (${b228.full_single_all_pct.toFixed(0)}%)</td><td><strong>${fmtSigned(b228.full_diff)}</strong></td><td>—</td></tr>
    <tr><td>${l228}</td><td>${mHold} (79)</td><td>${b228.lofo_mixed_exp.toFixed(2)}</td><td>${b228.lofo_single_exp.toFixed(2)}</td><td><strong>${fmtSigned(b228.lofo_diff)}</strong></td><td>${b228.lofo_m_beats_s} / ${b228.lofo_s_beats_m} / ${b228.lofo_ties}</td></tr>
  </tbody>`;

  // LOFO 52 groups table
  const lofoHalf = DATA.blindpick["ge_half_LOFO"];
  const lofoStrict = DATA.blindpick["gt_half_LOFO"];
  document.getElementById("lofo-table").innerHTML = `<thead><tr>
    <th>${t("th_rule")}</th><th>${t("th_held")}</th><th>${t("th_hsingle")}</th>
    <th>${t("th_sel")}</th><th>${t("th_fail")}</th>
  </tr></thead><tbody>
    <tr><td>≥ 50%</td><td><strong>${lofoHalf.blind_pair_cov}/165</strong></td><td>${lofoHalf.blind_single_cov}/165</td><td>${lofoHalf.selected_pairs.join(" , ")}</td><td>#${lofoHalf.blind_pair_fail_items.replace(/;/g, ", #")}</td></tr>
    <tr><td>&gt; 50%</td><td><strong>${lofoStrict.blind_pair_cov}/165</strong></td><td>${lofoStrict.blind_single_cov}/165</td><td>${lofoStrict.selected_pairs.join(" , ")}</td><td>#${lofoStrict.blind_pair_fail_items.replace(/;/g, ", #")}</td></tr>
  </tbody>`;

  // Boundary 3/6 tasks table
  document.getElementById("bound-table").innerHTML = `<thead><tr>
    <th>${t("th_task")}</th><th>${t("th_src")}</th><th>${t("th_hum")}</th>
    <th>${codeToName["S16"]}</th><th>${codeToName["S23"]}</th><th>${t("th_pass")}</th>
  </tr></thead><tbody>` + DATA.boundary_items.map(b => `<tr>
    <td><strong>#${b.id}</strong></td>
    <td>${b.source} (${b.timing}, ${b.minutes}m)</td>
    <td>${b.hp}/${b.ht}</td>
    <td><strong>${fmtCell(b.s16)}</strong></td>
    <td><strong>${fmtCell(b.s23)}</strong></td>
    <td>${b.strict_passers.join(", ")}</td>
  </tr>`).join("") + `</tbody>`;

  // Single-run flips table
  const dirLabel = d => lang === "zh" ? (d === "win_to_fail" ? "胜转败" : "败转胜") : (d === "win_to_fail" ? "Win → Fail" : "Fail → Win");
  const outLabel = o => lang === "zh" ? (o === "disappear" ? "全覆盖对消失" : "变为不唯一") : (o === "disappear" ? "Disappears" : "Non-unique");
  document.getElementById("flip-table").innerHTML = `<thead><tr>
    <th>${t("th_dir")}</th><th>${t("th_task")}</th><th>${t("th_sys")}</th><th>${t("th_wr")}</th><th>${t("th_res")}</th><th>${t("th_new")}</th>
  </tr></thead><tbody>` + DATA.onemark_flips.map(f => `<tr>
    <td>${dirLabel(f.direction)}</td>
    <td><strong>#${f.item}</strong></td>
    <td>${f.model_name}</td>
    <td>${f.wins}/${f.runs}</td>
    <td>${outLabel(f.outcome)}</td>
    <td>${f.new_full_count}</td>
  </tr>`).join("") + `</tbody>`;

  // Budgets d=4 table
  const ruleMap = lang === "zh" ? {
    any: "≥ 1/4（至少1次）", half: "≥ 2/4（至少一半）", majority: "≥ 3/4（严格过半）",
    four_fifths: "4/4（至少五分之四）", perfect: "4/4（全部通过）"
  } : {
    any: "≥ 1/4 (at least 1)", half: "≥ 2/4 (at least half)", majority: "≥ 3/4 (strict majority)",
    four_fifths: "4/4 (at least 4/5)", perfect: "4/4 (all pass)"
  };
  document.getElementById("budget-table").innerHTML = `<thead><tr>
    <th>${t("th_rule")}</th><th>${t("th_mean")}</th><th>${t("th_guar")}</th><th>${t("th_never")}</th><th>${t("th_allp")}</th>
  </tr></thead><tbody>` + DATA.budgets_d4.map(r => `<tr>
    <td>${ruleMap[r.rule] || r.rule}</td>
    <td>${r.mean_hits.toFixed(2)}</td>
    <td>${r.guaranteed}</td>
    <td>${r.never}</td>
    <td><strong>${r.all_pct.toFixed(2)}%</strong></td>
  </tr>`).join("") + `</tbody>`;

  // Top 12 of 105 complete pairs
  document.getElementById("mb-table").innerHTML = `<thead><tr>
    <th>${t("th_rank")}</th><th>${t("th_pair")}</th>
    <th>${t("th_exp2")}</th><th>${t("th_p2")}</th>
    <th>${t("th_exp3")}</th><th>${t("th_p3")}</th>
  </tr></thead><tbody>` + DATA.mb_top.map(p => `<tr>
    <td>#${p.rank_c2}</td>
    <td><strong>${p.name_a}</strong> + ${p.name_b}</td>
    <td>${p.exp_c2.toFixed(2)}</td>
    <td><strong>${p.all_c2.toFixed(2)}%</strong></td>
    <td>${p.exp_c3.toFixed(2)}</td>
    <td><strong>${p.all_c3.toFixed(2)}%</strong></td>
  </tr>`).join("") + `</tbody>`;
}

function render(){
  const aCode = document.getElementById("sel-a").value;
  const bCode = document.getElementById("sel-b").value;
  const rule = document.getElementById("sel-rule").value;
  const ia = codeToIdx[aCode];
  const ib = codeToIdx[bCode];
  const nameA = codeToName[aCode];
  const nameB = codeToName[bCode];

  let shared = 0, onlyA = 0, onlyB = 0, uncov = 0, missA = 0, missB = 0;
  const grid = document.getElementById("task-grid");
  grid.innerHTML = "";
  const total = DATA.items.length;
  const visibleNodes = [];

  DATA.items.forEach((item, idx) => {
    const ca = DATA.matrix[idx][ia];
    const cb = DATA.matrix[idx][ib];
    if(!ca) missA++;
    if(!cb) missB++;
    const pa = passes(ca, rule);
    const pb = passes(cb, rule);
    let st = "uncov";
    if(pa && pb){ st = "shared"; shared++; }
    else if(pa){ st = "onlya"; onlyA++; }
    else if(pb){ st = "onlyb"; onlyB++; }
    else { uncov++; }

    const hasMiss = (!ca || !cb);
    const show = (filterMode === "all") ||
                 (filterMode === "miss" && hasMiss) ||
                 (filterMode === st);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.setAttribute("role", "listitem");
    btn.dataset.idx = idx;
    btn.className = `cell st-${st}` + (show ? "" : " hidden") + (selectedIdx === idx ? " selected" : "");
    btn.innerHTML = `<span class="tid">#${item.id}</span><span class="cnt">${fmtCell(ca)}·${fmtCell(cb)}</span>` +
                    (hasMiss ? `<span class="miss-tag">Miss</span>` : "");
    btn.onclick = () => {
      selectedIdx = (selectedIdx === idx) ? null : idx;
      render();
    };
    grid.appendChild(btn);
    if(show) visibleNodes.push({btn, idx, ca, cb, st});
  });

  // Render inline detail right after the selected cell so mobile & keyboard users see it immediately nearby
  if(selectedIdx !== null){
    const hit = visibleNodes.find(v => v.idx === selectedIdx);
    if(hit){
      const item = DATA.items[selectedIdx];
      const stLabel = {
        shared: lang === "zh" ? "共有" : "Shared",
        onlya: (lang === "zh" ? "仅 " : "Only ") + nameA,
        onlyb: (lang === "zh" ? "仅 " : "Only ") + nameB,
        uncov: lang === "zh" ? "未覆盖" : "Uncovered",
      }[hit.st];
      const detail = document.createElement("div");
      detail.className = "inline-detail";
      detail.setAttribute("role", "region");
      detail.setAttribute("aria-live", "polite");
      detail.innerHTML = `<div><strong>#${item.id}</strong> &nbsp; ${item.source} (${item.timing}, ${item.minutes} min) &nbsp; ` +
        `${lang === "zh" ? "人类" : "Human"} <strong>${item.hp}/${item.ht}</strong> &nbsp; ` +
        `${nameA} <strong>${fmtCell(hit.ca)}</strong> &nbsp; ${nameB} <strong>${fmtCell(hit.cb)}</strong> &nbsp; ` +
        `<strong>${stLabel}</strong></div>` +
        `<button type="button" class="close-btn">${t("close")}</button>`;
      detail.querySelector(".close-btn").onclick = () => { selectedIdx = null; render(); };
      hit.btn.insertAdjacentElement("afterend", detail);
    }
  }

  const cov = shared + onlyA + onlyB;
  document.getElementById("k-cov").textContent = `${cov}/${total}`;
  document.getElementById("k-shared").textContent = shared;
  document.getElementById("k-onlya").textContent = onlyA;
  document.getElementById("k-onlyb").textContent = onlyB;
  document.getElementById("k-uncov").textContent = uncov;
  document.getElementById("k-miss").textContent = `${missA} / ${missB}`;
  document.getElementById("lbl-onlya").textContent = t("only_prefix") + nameA;
  document.getElementById("lbl-onlyb").textContent = t("only_prefix") + nameB;
  document.getElementById("leg-a").textContent = t("only_prefix") + nameA;
  document.getElementById("leg-b").textContent = t("only_prefix") + nameB;

  document.getElementById("b-shared").style.width = `${shared/total*100}%`;
  document.getElementById("b-onlya").style.width = `${onlyA/total*100}%`;
  document.getElementById("b-onlyb").style.width = `${onlyB/total*100}%`;
  document.getElementById("b-uncov").style.width = `${uncov/total*100}%`;
}

window.addEventListener("hashchange", () => {
  setLang(location.hash === "#zh" ? "zh" : "en");
});

initSelectors();
setLang(lang);
</script>
</body>
</html>
"""


def main():
    payload, summary_path = load_data()
    data_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__DATA_JSON__", data_json)
    out_html = os.path.join(BASE_DIR, "OnePair.html")
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"WROTE: {out_html} ({len(html)} bytes)")
    print(f"WROTE: {summary_path}")
    print(f"MISSING_TOTAL={payload['missing_total']}")
    print("ALL_228_HALF:", payload["all228_half"])
    print("POS_165_STRICT_TIES:", payload["pos165_strict_ties"])


if __name__ == "__main__":
    main()
