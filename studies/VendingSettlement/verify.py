#!/usr/bin/env python3
"""Passive verification script for Research VB01 / 01 (Vending-Bench 3).

Supports two passive data entrypoints (no external script execution):
1. --transcript PATH : reads canonical 120-line UTF-8 space-delimited transcript
2. --js PATH         : statically parses two JSON/JS arrays from 28.rdLJuRPF.js
"""

import argparse
import collections
import decimal
import fractions
import hashlib
import itertools
import json
import math
import pathlib
import re

EXPECTED_JS_SHA256 = "4f9a7059cd16ad1b714beda9831c768fb68ccbcb9ca684592048df6813f4243a"
EXPECTED_TRANSCRIPT_SHA256 = "65876d9e862b3e3ad97d609c36467ca6d3a61b6c986a6713e97351df7c928dea"
MODEL_A = "GPT-6.3_Astra"
MODEL_B = "Claude_Opus_5.6"
OFFICIAL_REF = {
    "GPT-6.3_Astra": decimal.Decimal("73596.19"),
    "Claude_Opus_5.6": decimal.Decimal("55424.09"),
    "Claude_Fable_5.2": decimal.Decimal("12961.11"),
}


def q2(val):
    return val.quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)


def q4(val):
    return val.quantize(decimal.Decimal("0.0001"), rounding=decimal.ROUND_HALF_UP)


def f2d(fr):
    return decimal.Decimal(fr.numerator) / decimal.Decimal(fr.denominator)


def normalize_js_array_literal(raw):
    out = []
    i = 0
    n = len(raw)
    bs, dq, sq = chr(92), chr(34), chr(39)
    while i < n:
        ch = raw[i]
        if ch in (dq, sq):
            quote = ch
            buf = [dq]
            i += 1
            while i < n:
                c = raw[i]
                if c == bs and i + 1 < n:
                    nxt = raw[i + 1]
                    buf.append(sq if nxt == sq else (bs + dq if nxt == dq else bs + nxt))
                    i += 2
                    continue
                if c == quote:
                    i += 1
                    break
                buf.append(bs + dq if (c == dq and quote == sq) else c)
                i += 1
            buf.append(dq)
            out.append("".join(buf))
        else:
            j = i
            while j < n and raw[j] not in (dq, sq):
                j += 1
            seg = raw[i:j]
            seg = re.sub(r"([\{,])\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*:", r'\1"\2":', seg)
            seg = re.sub(r":\s*!0\b", ":true", seg)
            seg = re.sub(r":\s*!1\b", ":false", seg)
            seg = re.sub(r":\s*void\s+0\b", ":null", seg)
            seg = re.sub(r"(?<![0-9A-Za-z_])\.([0-9]+)", r"0.\1", seg)
            out.append(seg)
            i = j
    return re.sub(r",\s*([\]\}])", r"\1", "".join(out))


def extract_balanced_arrays(text):
    found = []
    covered = []
    bs, dq, sq = chr(92), chr(34), chr(39)
    pat = re.compile(r"JSON\.parse\(\s*([" + dq + sq + r"])")
    for m in pat.finditer(text):
        quote = m.group(1)
        i = m.end()
        buf = []
        while i < len(text):
            c = text[i]
            if c == bs and i + 1 < len(text):
                nxt = text[i + 1]
                buf.append(sq if (quote == sq and nxt == sq) else text[i : i + 2])
                i += 2
                continue
            if c == quote:
                break
            buf.append(c)
            i += 1
        raw_s = "".join(buf)
        try:
            wrapped = dq + raw_s.replace(dq, bs + dq) + dq if quote == sq else dq + raw_s + dq
            parsed = json.loads(json.loads(wrapped), parse_float=str, parse_int=str)
            if isinstance(parsed, list):
                found.append((m.start(), parsed))
                covered.append((m.start(), i + 1))
        except Exception:
            pass
    idx, n = 0, len(text)
    while idx < n:
        pos = text.find("[", idx)
        if pos == -1:
            break
        if any(a <= pos < b for a, b in covered):
            idx = pos + 1
            continue
        if text[pos + 1 : pos + 40].lstrip().startswith("{"):
            depth, in_str, j = 0, None, pos
            while j < n:
                c = text[j]
                if in_str is not None:
                    if c == bs:
                        j += 2
                        continue
                    if c == in_str:
                        in_str = None
                else:
                    if c in (dq, sq):
                        in_str = c
                    elif c == "[":
                        depth += 1
                    elif c == "]":
                        depth -= 1
                        if depth == 0:
                            snip = text[pos : j + 1]
                            if "dailyValues" in snip:
                                parsed = None
                                for cand in (snip, normalize_js_array_literal(snip)):
                                    if parsed is None:
                                        try:
                                            parsed = json.loads(cand, parse_float=str, parse_int=str)
                                        except Exception:
                                            parsed = None
                                if isinstance(parsed, list):
                                    found.append((pos, parsed))
                            idx = j + 1
                            break
                j += 1
            else:
                idx = pos + 1
        else:
            idx = pos + 1
    found.sort(key=lambda x: x[0])
    return [arr for _, arr in found]


def extract_model_key(obj):
    for key in ("model", "name", "modelName", "label", "title"):
        val = obj.get(key)
        if val:
            return str(val).strip().replace(" ", "_")
    return ""


def load_from_js(js_path, write_transcript_path=None):
    raw_bytes = pathlib.Path(js_path).read_bytes()
    sha = hashlib.sha256(raw_bytes).hexdigest()
    arrays = extract_balanced_arrays(raw_bytes.decode("utf-8"))
    records = collections.OrderedDict()
    env_versions = set()
    array_count = 0
    missing_day = False
    for arr in arrays:
        matched = False
        for item in arr:
            if not isinstance(item, dict):
                continue
            for vkey in ("envVersion", "benchmarkVersion", "harnessVersion", "version"):
                if vkey in item and item[vkey] is not None:
                    env_versions.add(f"{vkey}={item[vkey]}")
            if "runs" in item and isinstance(item["runs"], list):
                mname = extract_model_key(item)
                for idx_r, r in enumerate(item["runs"]):
                    if isinstance(r, dict) and "dailyValues" in r:
                        seed = int(r.get("seed", idx_r))
                        records.setdefault(mname, {})[seed] = (str(r["cost"]), [str(v) for v in r["dailyValues"]])
                        matched = True
            elif "dailyValues" in item:
                mname = extract_model_key(item)
                records.setdefault(mname, {})[int(item["seed"])] = (str(item["cost"]), [str(v) for v in item["dailyValues"]])
                matched = True
        if matched:
            array_count += 1
    models, out_lines = {}, []
    for mname, runs in records.items():
        models[mname] = {}
        for seed in sorted(runs.keys()):
            cost_s, dvals = runs[seed]
            if len(dvals) < 366:
                missing_day, sliced = True, []
            else:
                sliced = dvals[276:366] if mname in (MODEL_A, MODEL_B) else [dvals[365]]
            models[mname][seed] = (decimal.Decimal(cost_s), [decimal.Decimal(x) for x in sliced])
            if sliced:
                out_lines.append(" ".join([mname, str(seed), cost_s] + sliced))
    if write_transcript_path is not None and not missing_day:
        nl = chr(10)
        pathlib.Path(write_transcript_path).write_bytes((nl.join(out_lines) + nl).encode("utf-8"))
    return models, {
        "source_mode": "static_js",
        "path": str(js_path),
        "bytes": len(raw_bytes),
        "sha256": sha,
        "expected_sha256": EXPECTED_JS_SHA256,
        "sha256_match": sha == EXPECTED_JS_SHA256,
        "matched_arrays": array_count,
        "env_versions": sorted(env_versions),
    }


def load_from_transcript(transcript_path):
    raw_bytes = pathlib.Path(transcript_path).read_bytes()
    sha = hashlib.sha256(raw_bytes).hexdigest()
    lines = [ln for ln in raw_bytes.decode("utf-8").splitlines() if ln != ""]
    models = {}
    for ln in lines:
        parts = ln.split(" ")
        if len(parts) < 4:
            raise ValueError(f"Malformed line: {ln}")
        models.setdefault(parts[0], {})[int(parts[1])] = (
            decimal.Decimal(parts[2]),
            [decimal.Decimal(x) for x in parts[3:]],
        )
    return models, {
        "source_mode": "transcript",
        "path": str(transcript_path),
        "bytes": len(raw_bytes),
        "sha256": sha,
        "expected_sha256": EXPECTED_TRANSCRIPT_SHA256,
        "sha256_match": sha == EXPECTED_TRANSCRIPT_SHA256,
        "lines": len(lines),
    }


def validate_dataset(models, meta):
    if len(meta.get("env_versions", [])) > 1:
        return False, f"INCONCLUSIVE: mixed environment versions {meta['env_versions']}"
    if len(models) != 20:
        return False, f"INCONCLUSIVE: expected 20 models, got {len(models)}"
    for mname, runs in models.items():
        if set(runs.keys()) != {0, 1, 2, 3, 4, 5}:
            return False, f"INCONCLUSIVE: model {mname} seeds {sorted(runs.keys())} != 0..5"
        exp_len = 90 if mname in (MODEL_A, MODEL_B) else 1
        for s in range(6):
            if len(runs[s][1]) != exp_len:
                return False, f"INCONCLUSIVE: model {mname} seed {s} len {len(runs[s][1])} != {exp_len}"
    return True, "OK (20 models x 6 seeds; 90 final days for Astra & Opus 5.6; index 365 for all 20)"


def run_verification(models, meta, show_daily=True):
    decimal.getcontext().prec = 50
    print("=== SECTION 1: INPUT INTEGRITY & DATASET SUMMARY ===")
    print(f"Source Mode     : {meta['source_mode']}")
    print(f"Input Path      : {meta['path']}")
    print(f"Byte Count      : {meta['bytes']}")
    print(f"SHA256          : {meta['sha256']}")
    print(f"Expected SHA256 : {meta['expected_sha256']}")
    print(f"SHA256 Match    : {meta['sha256_match']}")
    if "matched_arrays" in meta:
        print(f"Static Arrays   : {meta['matched_arrays']}")
    ok, msg = validate_dataset(models, meta)
    print(f"Schema Check    : {msg}")
    if not ok:
        print("VERDICT: INCONCLUSIVE")
        return

    print("")
    print("=== SECTION 2: 20-MODEL YEAR-END LEADERBOARD RECONCILIATION (INDEX 365) ===")
    board = []
    for mname, runs in models.items():
        end_vals = [runs[s][1][-1] for s in range(6)]
        costs = [runs[s][0] for s in range(6)]
        mv = sum(end_vals) / decimal.Decimal(6)
        mc = sum(costs) / decimal.Decimal(6)
        fv = [float(v) for v in end_vals]
        fm = sum(fv) / 6.0
        se1 = math.sqrt(sum((x - fm) ** 2 for x in fv) / 30.0)
        board.append((mv, mname, se1, mc, min(end_vals), max(end_vals), sum(1 for v in end_vals if v == 0)))
    board.sort(reverse=True)
    print("Rank | Model | Mean(0.01) | Exact Mean | SE(ddof=1) | Cost | Min | Max | Zeros")
    for rank, (mv, mname, se1, mc, mn, mx, zr) in enumerate(board, 1):
        print(
            f"{rank:4d} | {mname:20s} | {str(q2(mv)):>10s} | {mv:13.6f} | "
            f"{se1:10.2f} | {str(q2(mc)):>6s} | {str(mn):>8s} | {str(mx):>9s} | {zr:5d}"
        )

    reconcile_ok = True
    for ref_m, ref_v in OFFICIAL_REF.items():
        calc_v = sum(models[ref_m][s][1][-1] for s in range(6)) / decimal.Decimal(6)
        q_err, raw_err = abs(q2(calc_v) - ref_v), abs(calc_v - ref_v)
        print(f"Ref Check {ref_m:18s}: official={ref_v}, calc_q2={q2(calc_v)}, q2_err={q_err}, raw_err={raw_err:.6f}")
        if raw_err > decimal.Decimal("0.01"):
            reconcile_ok = False
    if not reconcile_ok:
        print("VERDICT: INCONCLUSIVE (leaderboard reconciliation error > 0.01)")
        return

    astra = {s: [fractions.Fraction(str(v)) for v in models[MODEL_A][s][1]] for s in range(6)}
    opus = {s: [fractions.Fraction(str(v)) for v in models[MODEL_B][s][1]] for s in range(6)}
    choices = [None, 0, 1, 2, 3, 4, 5]
    counterexamples, daily_records = [], []

    for k in range(90):
        day_idx = 276 + k
        w_diff, w_tup = None, None
        for da in choices:
            sa = [astra[s][k] for s in range(6) if s != da]
            ma = sum(sa) / len(sa)
            for db in choices:
                sb = [opus[s][k] for s in range(6) if s != db]
                mb = sum(sb) / len(sb)
                diff = ma - mb
                if w_diff is None or diff < w_diff:
                    w_diff, w_tup = diff, (da, db, ma, mb)
                if diff <= 0:
                    counterexamples.append((day_idx, da, db, ma, mb, diff))
        no_drop = (sum(astra[s][k] for s in range(6)) - sum(opus[s][k] for s in range(6))) / 6
        p_min, p_s = min(
            (((sum(astra[r][k] for r in range(6) if r != s) - sum(opus[r][k] for r in range(6) if r != s)) / 5, s) for s in range(6)),
            key=lambda x: x[0],
        )
        best_a = max(range(6), key=lambda s: astra[s][k])
        drop_a_best = (sum(astra[s][k] for s in range(6) if s != best_a) / 5) - (sum(opus[s][k] for s in range(6)) / 6)
        drop_a_s1 = (sum(astra[s][k] for s in range(6) if s != 1) / 5) - (sum(opus[s][k] for s in range(6)) / 6)
        sa_s, sb_s = sorted(astra[s][k] for s in range(6)), sorted(opus[s][k] for s in range(6))
        med_diff = ((sa_s[2] + sa_s[3]) - (sb_s[2] + sb_s[3])) / 2
        daily_records.append(
            {
                "day_idx": day_idx,
                "w_diff": w_diff,
                "w_tup": w_tup,
                "no_drop": no_drop,
                "p_min": p_min,
                "p_s": p_s,
                "drop_a_best": drop_a_best,
                "best_a": best_a,
                "drop_a_s1": drop_a_s1,
                "med_diff": med_diff,
            }
        )

    tail_len = 0
    for rec in reversed(daily_records):
        if rec["w_diff"] > 0:
            tail_len += 1
        else:
            break

    gmin = min(daily_records, key=lambda r: r["w_diff"])
    end_r = daily_records[-1]
    ce_days = sorted({c[0] for c in counterexamples})

    print("")
    print("=== SECTION 3: PRIMARY 7x7 INDEPENDENT LEAVE-AT-MOST-ONE-OUT TEST (INDICES 276..365) ===")
    print(f"Total Evaluations (90 x 49)         : {90 * 49}")
    print(f"Counterexample Combinations (<= 0)  : {len(counterexamples)}")
    print(f"Counterexample Days                 : {len(ce_days)}")
    print(f"First Reversal Day Index            : {ce_days[0] if ce_days else 'None'}")
    print(f"Last Reversal Day Index             : {ce_days[-1] if ce_days else 'None'}")
    tail_msg = f"{tail_len} days (indices {366 - tail_len}..365)" if tail_len > 0 else "0 days"
    print(f"Longest Robust-Win Tail to Idx 365  : {tail_msg}")
    g_da, g_db, g_ma, g_mb = gmin["w_tup"]
    print(
        f"Global Min 7x7 Difference           : {q4(f2d(gmin['w_diff']))} (exact {gmin['w_diff']}) "
        f"at index {gmin['day_idx']} (drop_Astra={g_da}, drop_Opus={g_db}, Astra_mean={q4(f2d(g_ma))}, Opus_mean={q4(f2d(g_mb))})"
    )
    e_da, e_db, e_ma, e_mb = end_r["w_tup"]
    print(
        f"Final Day (Index 365) Worst 7x7     : {q4(f2d(end_r['w_diff']))} (exact {end_r['w_diff']}) "
        f"(drop_Astra={e_da}, drop_Opus={e_db}, Astra_mean={q4(f2d(e_ma))}, Opus_mean={q4(f2d(e_mb))}), Robust Win = {end_r['w_diff'] > 0}"
    )
    print(f"PRE-FROZEN HYPOTHESIS VERDICT       : {'SUPPORTED (NOT REFUTED)' if not counterexamples else 'REFUTED'}")

    print("")
    print("--- ALL COUNTEREXAMPLES (DIFF <= 0) ---")
    if not counterexamples:
        print("NONE (0 counterexamples across all 4,410 day-combination cells).")
    else:
        for d_i, da, db, ma, mb, df in counterexamples:
            print(f"idx={d_i} drop_A={da} drop_B={db} A_mean={q4(f2d(ma))} B_mean={q4(f2d(mb))} diff={q4(f2d(df))}")

    print("")
    print("--- THREE CONTROL BENCHMARKS & MEDIAN SUMMARY ACROSS 90 DAYS ---")
    c1_min, c1_max = min(daily_records, key=lambda r: r["no_drop"]), max(daily_records, key=lambda r: r["no_drop"])
    c2_min, c2_max = min(daily_records, key=lambda r: r["p_min"]), max(daily_records, key=lambda r: r["p_min"])
    c3a_min, c3b_min = min(daily_records, key=lambda r: r["drop_a_best"]), min(daily_records, key=lambda r: r["drop_a_s1"])
    m_min, m_max = min(daily_records, key=lambda r: r["med_diff"]), max(daily_records, key=lambda r: r["med_diff"])
    print(f"Control 1 (No drop 6v6)             : min={q4(f2d(c1_min['no_drop']))} (idx {c1_min['day_idx']}), max={q4(f2d(c1_max['no_drop']))} (idx {c1_max['day_idx']}), end(365)={q4(f2d(end_r['no_drop']))}")
    print(f"Control 2 (Same-seed paired 5v5 min): min={q4(f2d(c2_min['p_min']))} (idx {c2_min['day_idx']}, s={c2_min['p_s']}), max={q4(f2d(c2_max['p_min']))} (idx {c2_max['day_idx']}, s={c2_max['p_s']}), end(365)={q4(f2d(end_r['p_min']))} (s={end_r['p_s']})")
    print(f"Control 3a (Drop Astra day-max 5v6) : min={q4(f2d(c3a_min['drop_a_best']))} (idx {c3a_min['day_idx']}, s={c3a_min['best_a']}), end(365)={q4(f2d(end_r['drop_a_best']))} (s={end_r['best_a']})")
    print(f"Control 3b (Drop Astra seed-1 5v6)  : min={q4(f2d(c3b_min['drop_a_s1']))} (idx {c3b_min['day_idx']}), end(365)={q4(f2d(end_r['drop_a_s1']))}")
    print(f"Full-Sample 6v6 Median Difference   : min={q4(f2d(m_min['med_diff']))} (idx {m_min['day_idx']}), max={q4(f2d(m_max['med_diff']))} (idx {m_max['day_idx']}), end(365)={q4(f2d(end_r['med_diff']))}")

    if show_daily:
        print("")
        print("--- DAILY 90-DAY WORST-CASE 7x7 & CONTROLS TABLE (INDICES 276..365) ---")
        print("Idx | Drop(A,B) | Astra_5_Mean | Opus_5_Mean | Worst_7x7 | NoDrop_6v6 | Paired_Min(s) | DropABest_5v6 | Median_6v6")
        for rec in daily_records:
            da, db, ma, mb = rec["w_tup"]
            print(
                f"{rec['day_idx']:3d} | ({da},{db}) | "
                f"{str(q4(f2d(ma))):>12s} | {str(q4(f2d(mb))):>11s} | "
                f"{str(q4(f2d(rec['w_diff']))):>10s} | {str(q4(f2d(rec['no_drop']))):>11s} | "
                f"{str(q4(f2d(rec['p_min']))):>10s}({rec['p_s']}) | "
                f"{str(q4(f2d(rec['drop_a_best']))):>13s} | {str(q4(f2d(rec['med_diff']))):>10s}"
            )

    print("")
    print("=== SECTION 4: ALL 720 ONE-TO-ONE FIXED PAIRINGS & PER-RUN TIME MEANS ===")
    win90 = [[sum(1 for k in range(90) if astra[i][k] > opus[j][k]) for j in range(6)] for i in range(6)]
    tie90 = [[sum(1 for k in range(90) if astra[i][k] == opus[j][k]) for j in range(6)] for i in range(6)]
    win_e = [[1 if astra[i][89] > opus[j][89] else 0 for j in range(6)] for i in range(6)]
    tie_e = [[1 if astra[i][89] == opus[j][89] else 0 for j in range(6)] for i in range(6)]

    perms = list(itertools.permutations(range(6)))
    p90 = [(sum(win90[i][p[i]] for i in range(6)), sum(tie90[i][p[i]] for i in range(6)), p) for p in perms]
    pe = [(sum(win_e[i][p[i]] for i in range(6)), sum(tie_e[i][p[i]] for i in range(6)), p) for p in perms]

    min_w90, max_w90 = min(x[0] for x in p90), max(x[0] for x in p90)
    min_we, max_we = min(x[0] for x in pe), max(x[0] for x in pe)
    dist90 = collections.Counter(x[0] for x in p90)
    dist_e = collections.Counter(x[0] for x in pe)

    print(f"90-Day 540-Cell Strict Win Lower Bound : {min_w90}/540 = {min_w90 / 540:.6f} ({min_w90 * 100 / 540:.4f}%), count={dist90[min_w90]}/720, example={[x[2] for x in p90 if x[0] == min_w90][0]}")
    print(f"90-Day 540-Cell Strict Win Upper Bound : {max_w90}/540 = {max_w90 / 540:.6f} ({max_w90 * 100 / 540:.4f}%), count={dist90[max_w90]}/720, example={[x[2] for x in p90 if x[0] == max_w90][0]}")
    print(f"90-Day 540-Cell Ties (Separate)        : min={min(x[1] for x in p90)}, max={max(x[1] for x in p90)}, total_across_720={sum(x[1] for x in p90)}")
    id90 = [x for x in p90 if x[2] == (0, 1, 2, 3, 4, 5)][0]
    print(f"90-Day Identity Pairing (0,1,2,3,4,5)  : {id90[0]}/540 = {id90[0] / 540:.6f}, ties={id90[1]}")
    print(f"90-Day Win Count Distribution          : {dict(sorted(dist90.items()))}")
    print(f"Year-End (Idx 365) 6-Cell Lower Bound  : {min_we}/6 = {min_we / 6:.6f} ({min_we * 100 / 6:.4f}%), count={dist_e[min_we]}/720, example={[x[2] for x in pe if x[0] == min_we][0]}")
    print(f"Year-End (Idx 365) 6-Cell Upper Bound  : {max_we}/6 = {max_we / 6:.6f} ({max_we * 100 / 6:.4f}%), count={dist_e[max_we]}/720, example={[x[2] for x in pe if x[0] == max_we][0]}")
    print(f"Year-End (Idx 365) Ties (Separate)     : min={min(x[1] for x in pe)}, max={max(x[1] for x in pe)}, total_across_720={sum(x[1] for x in pe)}")
    print(f"Year-End Win Count Distribution        : {dict(sorted(dist_e.items()))}")

    print("")
    print("--- PER-RUN 90-DAY TIME MEANS (INDICES 276..365) ---")
    for s in range(6):
        am, om = sum(astra[s]) / 90, sum(opus[s]) / 90
        print(f"Run {s}: Astra_90d_Mean={q4(f2d(am))} | Opus_90d_Mean={q4(f2d(om))} | Diff={q4(f2d(am - om))}")
    g_am = sum(sum(astra[s]) for s in range(6)) / 540
    g_om = sum(sum(opus[s]) for s in range(6)) / 540
    print(f"Grand 90-Day Mean: Astra={q4(f2d(g_am))} | Opus={q4(f2d(g_om))} | Diff={q4(f2d(g_am - g_om))}")


def main():
    parser = argparse.ArgumentParser(description="Verify VB01 / 01 Vending-Bench 3 settlement robustness.")
    parser.add_argument("--transcript", help="Path to 120-line UTF-8 space-delimited transcript")
    parser.add_argument("--js", help="Path to locally downloaded 28.rdLJuRPF.js bundle")
    parser.add_argument("--write-transcript", help="Optional path to emit extracted transcript when using --js")
    parser.add_argument("--no-daily", action="store_true", help="Omit 90-row daily table")
    args = parser.parse_args()
    if bool(args.transcript) == bool(args.js):
        parser.error("Provide exactly one of --transcript or --js.")
    models, meta = load_from_js(args.js, args.write_transcript) if args.js else load_from_transcript(args.transcript)
    run_verification(models, meta, show_daily=not args.no_daily)


if __name__ == "__main__":
    main()
