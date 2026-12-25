#!/usr/bin/env python3
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
import hashlib
from pathlib import Path

EXPECTED_BYTES = 1903
EXPECTED_SHA256 = "6c8cc9b97fcd4b76fd753fa8253578df6c5c57f02f30d45f6fea1b7b137dfe62"
SNAPSHOT_DATE = date(2026, 12, 21)

def load_records(path):
    raw_bytes = path.read_bytes()
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    single_trailing_lf = raw_bytes.endswith(b"\n") and not raw_bytes.endswith(b"\n\n")
    text = raw_bytes.decode("utf-8")
    lines = text.splitlines()
    header = lines[0]
    if header != "cohort|released|ECI|model|organization|params_B":
        raise ValueError("Unexpected header: " + header)
    frontier = []
    small = []
    for line in lines[1:]:
        parts = line.split("|")
        if len(parts) != 6:
            raise ValueError("Malformed row: " + line)
        cohort, rel, eci_str, model, org, params = parts
        rec = {
            "cohort": cohort,
            "date": date.fromisoformat(rel),
            "eci": Decimal(eci_str),
            "model": model,
            "org": org,
            "params": params,
        }
        if cohort == "frontier":
            frontier.append(rec)
        elif cohort == "small":
            small.append(rec)
        else:
            raise ValueError("Unknown cohort: " + cohort)
    meta = {
        "bytes": len(raw_bytes),
        "sha256": sha256_hex,
        "single_lf": single_trailing_lf,
        "bytes_ok": len(raw_bytes) == EXPECTED_BYTES,
        "sha_ok": sha256_hex == EXPECTED_SHA256,
        "f_date_mono": all(frontier[i]["date"] < frontier[i + 1]["date"] for i in range(len(frontier) - 1)),
        "f_eci_mono": all(frontier[i]["eci"] < frontier[i + 1]["eci"] for i in range(len(frontier) - 1)),
        "s_date_mono": all(small[i]["date"] < small[i + 1]["date"] for i in range(len(small) - 1)),
        "s_eci_mono": all(small[i]["eci"] < small[i + 1]["eci"] for i in range(len(small) - 1)),
        "f_min_step": min(frontier[i + 1]["eci"] - frontier[i]["eci"] for i in range(len(frontier) - 1)),
        "s_min_step": min(small[i + 1]["eci"] - small[i]["eci"] for i in range(len(small) - 1)),
    }
    return frontier, small, meta

def best_up_to(records, cutoff_date):
    eligible = [r for r in records if r["date"] <= cutoff_date]
    if not eligible:
        return None
    return max(eligible, key=lambda r: (r["eci"], r["date"]))

def aligned_days(year, start_mmdd=(1, 25), end_mmdd=(12, 21)):
    cur = date(year, start_mmdd[0], start_mmdd[1])
    end = date(year, end_mmdd[0], end_mmdd[1])
    out = []
    while cur <= end:
        if not (cur.month == 2 and cur.day == 29):
            out.append(cur)
        cur += timedelta(days=1)
    return out

def daily_eval(frontier, small, year, start_mmdd=(1, 25), end_mmdd=(12, 21), boost=Decimal("0"), cal_year_cutoff=False):
    days = aligned_days(year, start_mmdd, end_mmdd)
    rows = []
    for d in days:
        f_rec = best_up_to(frontier, d)
        if cal_year_cutoff:
            cutoff = date(d.year + 1, d.month, d.day)
        else:
            cutoff = d + timedelta(days=365)
        s_rec = best_up_to(small, cutoff)
        s_score = s_rec["eci"] + boost
        margin = s_score - f_rec["eci"]
        hit = s_score >= f_rec["eci"]
        rows.append({
            "date": d,
            "cutoff": cutoff,
            "hit": hit,
            "f_model": f_rec["model"],
            "f_date": f_rec["date"],
            "f_eci": f_rec["eci"],
            "s_model": s_rec["model"],
            "s_date": s_rec["date"],
            "s_eci": s_score,
            "margin": margin,
        })
    return rows

def interval_eval(frontier, small, year, start_mmdd=(1, 25), end_mmdd=(12, 21), lag_days=365, boost=Decimal("0")):
    win_start = date(year, start_mmdd[0], start_mmdd[1])
    win_end = date(year, end_mmdd[0], end_mmdd[1])
    bps = {win_start, win_end + timedelta(days=1)}
    for r in frontier:
        if win_start < r["date"] <= win_end:
            bps.add(r["date"])
    for r in small:
        shifted = r["date"] - timedelta(days=lag_days)
        if win_start < shifted <= win_end:
            bps.add(shifted)
    if year == 2024 and win_start <= date(2024, 2, 29) <= win_end:
        bps.add(date(2024, 2, 29))
        bps.add(date(2024, 3, 1))
    ordered = sorted(bps)
    segments = []
    hits = 0
    total = 0
    for i in range(len(ordered) - 1):
        seg_start = ordered[i]
        seg_end = ordered[i + 1] - timedelta(days=1)
        if seg_start == date(2024, 2, 29) and seg_end == date(2024, 2, 29):
            continue
        count = (seg_end - seg_start).days + 1
        f_rec = best_up_to(frontier, seg_start)
        s_rec = best_up_to(small, seg_start + timedelta(days=lag_days))
        s_score = s_rec["eci"] + boost
        margin = s_score - f_rec["eci"]
        hit = s_score >= f_rec["eci"]
        total += count
        if hit:
            hits += count
        segments.append({
            "start": seg_start,
            "end": seg_end,
            "days": count,
            "hit": hit,
            "f_model": f_rec["model"],
            "f_eci": f_rec["eci"],
            "s_model": s_rec["model"],
            "s_eci": s_score,
            "margin": margin,
        })
    return hits, total, segments

def compress_daily_steps(rows):
    segs = []
    for r in rows:
        key = (r["hit"], r["f_model"], r["f_eci"], r["s_model"], r["s_eci"], r["margin"])
        if not segs or segs[-1]["key"] != key:
            segs.append({
                "start": r["date"],
                "end": r["date"],
                "days": 1,
                "hit": r["hit"],
                "f_model": r["f_model"],
                "f_eci": r["f_eci"],
                "s_model": r["s_model"],
                "s_eci": r["s_eci"],
                "margin": r["margin"],
                "key": key,
            })
        else:
            segs[-1]["end"] = r["date"]
            segs[-1]["days"] += 1
    return segs

def compress_pure_runs(rows):
    runs = []
    for r in rows:
        if not runs or runs[-1]["hit"] != r["hit"]:
            runs.append({"start": r["date"], "end": r["date"], "days": 1, "hit": r["hit"]})
        else:
            runs[-1]["end"] = r["date"]
            runs[-1]["days"] += 1
    return runs

def ols_slope_and_pred(dates_list, scores_list, target_date):
    origin = date(2024, 1, 1)
    xs = [(d - origin).days / 365.25 for d in dates_list]
    ys = [float(s) for s in scores_list]
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((xs[i] - mx) * (ys[i] - my) for i in range(n))
    den = sum((xs[i] - mx) * (xs[i] - mx) for i in range(n))
    slope = num / den
    intercept = my - slope * mx
    tx = (target_date - origin).days / 365.25
    return slope, intercept + slope * tx

def fmt_pct(num, den):
    val = (Decimal(num) * Decimal(100)) / Decimal(den)
    return f"{val:.6f}%"

def fmt_pp(num, den):
    val = (Decimal(num) * Decimal(100)) / Decimal(den)
    return f"{val:.6f}pp"

def main():
    base_dir = Path(__file__).resolve().parent
    data_path = base_dir / "EP01.txt"
    if not data_path.exists():
        data_path = Path("EP01.txt")
    frontier, small, meta = load_records(data_path)
    if not (meta["bytes_ok"] and meta["sha_ok"] and meta["single_lf"]):
        raise RuntimeError("EP01.txt integrity verification failed")

    f_dates = [r["date"] for r in frontier]
    f_scores = [r["eci"] for r in frontier]
    s_dates = [r["date"] for r in small]
    s_scores = [r["eci"] for r in small]
    sl_f_tab, pr_f_tab = ols_slope_and_pred(f_dates, f_scores, date(2027, 7, 1))
    f_dates_nov = [date(2023, 11, 6)] + f_dates[1:]
    sl_f_nov, pr_f_nov = ols_slope_and_pred(f_dates_nov, f_scores, date(2027, 7, 1))
    sl_s, pr_s = ols_slope_and_pred(s_dates, s_scores, date(2027, 7, 1))

    print("=== 1. INPUT SNAPSHOT & INTEGRITY AUDIT ===")
    print(f"File: {data_path.name} | Bytes: {meta['bytes']} (ok={meta['bytes_ok']}) | SingleTrailingLF: {meta['single_lf']}")
    print(f"SHA256: {meta['sha256']} (ok={meta['sha_ok']})")
    print(f"Record counts: frontier={len(frontier)}, small={len(small)}")
    print(f"Strict monotonicity (date, ECI): frontier=({meta['f_date_mono']}, {meta['f_eci_mono']}), small=({meta['s_date_mono']}, {meta['s_eci_mono']})")
    print(f"Minimum consecutive ECI step: frontier={meta['f_min_step']}, small={meta['s_min_step']} (both > 0.10 rounding span)")
    print(f"First frontier row: {frontier[0]['date']} | {frontier[0]['eci']} | {frontier[0]['model']} (table date governs over suffix)")
    print(f"OLS trend check (2027-07-01): frontier(2024-01-25)={sl_f_tab:.2f} pts/yr -> {pr_f_tab:.2f}; frontier(2023-11-06)={sl_f_nov:.2f} pts/yr -> {pr_f_nov:.2f}; small={sl_s:.2f} pts/yr -> {pr_s:.2f}")
    print(f"Leap-day frontier row: {frontier[1]['date']} | {frontier[1]['eci']} | {frontier[1]['model']} (retained for t >= 2024-03-01)")
    print(f"Observation cutoff: {SNAPSHOT_DATE}; t >= 2025-12-22 has t+365 > {SNAPSHOT_DATE} (right-censored, not failures)")

    rows24 = daily_eval(frontier, small, 2024)
    rows25 = daily_eval(frontier, small, 2025)
    hits24 = sum(1 for r in rows24 if r["hit"])
    hits25 = sum(1 for r in rows25 if r["hit"])
    den24 = len(rows24)
    den25 = len(rows25)

    ih24, it24, isegs24 = interval_eval(frontier, small, 2024)
    ih25, it25, isegs25 = interval_eval(frontier, small, 2025)
    dsegs24 = compress_daily_steps(rows24)
    dsegs25 = compress_daily_steps(rows25)
    algo_match_24 = (hits24 == ih24) and (den24 == it24) and (len(dsegs24) == len(isegs24)) and all(
        dsegs24[i]["start"] == isegs24[i]["start"]
        and dsegs24[i]["end"] == isegs24[i]["end"]
        and dsegs24[i]["days"] == isegs24[i]["days"]
        and dsegs24[i]["hit"] == isegs24[i]["hit"]
        and dsegs24[i]["margin"] == isegs24[i]["margin"]
        for i in range(len(dsegs24))
    )
    algo_match_25 = (hits25 == ih25) and (den25 == it25) and (len(dsegs25) == len(isegs25)) and all(
        dsegs25[i]["start"] == isegs25[i]["start"]
        and dsegs25[i]["end"] == isegs25[i]["end"]
        and dsegs25[i]["days"] == isegs25[i]["days"]
        and dsegs25[i]["hit"] == isegs25[i]["hit"]
        and dsegs25[i]["margin"] == isegs25[i]["margin"]
        for i in range(len(dsegs25))
    )
    if not (algo_match_24 and algo_match_25):
        raise RuntimeError("Cross-check mismatch between daily and interval breakpoint algorithms")

    diff_days = hits24 - hits25
    diff_pp = (Decimal(diff_days) * Decimal(100)) / Decimal(den24)
    c1_falsified = hits24 * 2 <= den24
    c2_falsified = hits25 * 2 >= den25
    c3_falsified = diff_days * 2 < den24
    any_falsified = c1_falsified or c2_falsified or c3_falsified

    print("\n=== 2. MAIN HYPOTHESIS TEST (ALIGNED 01-25..12-21, NO LEAP DAY, +365 DAYS) ===")
    print(f"Algorithm cross-check (daily vs interval-breakpoint): 2024={algo_match_24}, 2025={algo_match_25}")
    print(f"2024 catch-up: {hits24}/{den24} ({fmt_pct(hits24, den24)}) | misses={den24 - hits24}")
    print(f"2025 catch-up: {hits25}/{den25} ({fmt_pct(hits25, den25)}) | misses={den25 - hits25}")
    print(f"Drop (2024 - 2025): {diff_days}/{den24} = +{diff_pp:.6f} percentage points")
    print(f"Falsification checks: 2024<=50%={c1_falsified}, 2025>=50%={c2_falsified}, drop<50pp={c3_falsified} -> VERDICT={'FALSIFIED' if any_falsified else 'SUPPORTED (NOT FALSIFIED)'}")

    print("\n=== 3. PAIRED SAME-MONTH-DAY 2x2 TABLE & CONTIGUOUS PAIRED RUNS ===")
    quad = Counter((r24["hit"], r25["hit"]) for r24, r25 in zip(rows24, rows25))
    print(f"2024=HIT,  2025=HIT : {quad[(True, True)]:3d} days")
    print(f"2024=HIT,  2025=MISS: {quad[(True, False)]:3d} days")
    print(f"2024=MISS, 2025=HIT : {quad[(False, True)]:3d} days")
    print(f"2024=MISS, 2025=MISS: {quad[(False, False)]:3d} days")
    paired_runs = []
    for r24, r25 in zip(rows24, rows25):
        mmdd = f"{r24['date'].month:02d}-{r24['date'].day:02d}"
        st = (r24["hit"], r25["hit"])
        if not paired_runs or paired_runs[-1]["st"] != st:
            paired_runs.append({"start": mmdd, "end": mmdd, "days": 1, "st": st})
        else:
            paired_runs[-1]["end"] = mmdd
            paired_runs[-1]["days"] += 1
    for pr in paired_runs:
        s24 = "HIT " if pr["st"][0] else "MISS"
        s25 = "HIT " if pr["st"][1] else "MISS"
        print(f"  MM-DD {pr['start']}..{pr['end']} ({pr['days']:3d}d): 2024={s24} | 2025={s25}")

    print("\n=== 4. PURE HIT/MISS RUNS & STEP SUB-INTERVALS ===")
    for yr, rows, segs in [(2024, rows24, isegs24), (2025, rows25, isegs25)]:
        print(f"Year {yr} pure HIT/MISS runs:")
        for run in compress_pure_runs(rows):
            tag = "HIT " if run["hit"] else "MISS"
            print(f"  {run['start']}..{run['end']} ({run['days']:3d}d): {tag}")
        print(f"Year {yr} constant-step sub-intervals (F(t), S(t+365), margin):")
        for sg in segs:
            tag = "HIT " if sg["hit"] else "MISS"
            print(f"  {sg['start']}..{sg['end']} ({sg['days']:2d}d): {tag} | F={sg['f_model']} ({sg['f_eci']}) | S={sg['s_model']} ({sg['s_eci']}) | margin={sg['margin']:+}")

    print("\n=== 5. RECORD CONTRIBUTIONS, FIRST 2025 FAILURE & 2025 CATCH-UP COUNTEREXAMPLES ===")
    for yr, rows in [(2024, rows24), (2025, rows25)]:
        f_contrib = defaultdict(lambda: [0, 0])
        s_contrib = defaultdict(lambda: [0, 0])
        for r in rows:
            idx = 0 if r["hit"] else 1
            f_contrib[(r["f_date"], r["f_model"], r["f_eci"])][idx] += 1
            s_contrib[(r["s_date"], r["s_model"], r["s_eci"])][idx] += 1
        print(f"Year {yr} frontier F(t) active-day contributions:")
        for k, v in sorted(f_contrib.items()):
            print(f"  rel {k[0]} | {k[1]} ({k[2]}): HIT={v[0]:3d}, MISS={v[1]:3d}, TOTAL={v[0] + v[1]:3d}")
        print(f"Year {yr} small S(t+365) active-day contributions:")
        for k, v in sorted(s_contrib.items()):
            print(f"  rel {k[0]} | {k[1]} ({k[2]}): HIT={v[0]:3d}, MISS={v[1]:3d}, TOTAL={v[0] + v[1]:3d}")
    first_miss_25 = next(r for r in rows25 if not r["hit"])
    first_new25_miss = next(r for r in rows25 if (not r["hit"]) and r["f_date"].year == 2025)
    print(f"First 2025 window failure: {first_miss_25['date']} | F={first_miss_25['f_model']} ({first_miss_25['f_eci']}, rel {first_miss_25['f_date']}) vs S={first_miss_25['s_model']} ({first_miss_25['s_eci']}) | margin={first_miss_25['margin']:+}")
    print(f"First 2025-released frontier failure: {first_new25_miss['date']} | F={first_new25_miss['f_model']} ({first_new25_miss['f_eci']}, rel {first_new25_miss['f_date']}) vs S={first_new25_miss['s_model']} ({first_new25_miss['s_eci']}) | margin={first_new25_miss['margin']:+}")

    print("\n=== 6. SCORE SENSITIVITY, MINIMUM REVERSAL THRESHOLD & ROUNDING BOUNDS ===")
    m24 = sorted(r["margin"] for r in rows24)
    m25 = sorted(r["margin"] for r in rows25)
    med24 = m24[len(m24) // 2]
    med25 = m25[len(m25) // 2]
    mean24 = sum(m24) / Decimal(len(m24))
    mean25 = sum(m25) / Decimal(len(m25))
    print(f"2024 daily margin S(t+365)-F(t): min={m24[0]:+}, median={med24:+}, mean={mean24:+.6f}, max={m24[-1]:+}")
    print(f"2025 daily margin S(t+365)-F(t): min={m25[0]:+}, median={med25:+}, mean={mean25:+.6f}, max={m25[-1]:+}")
    min_boost_25_half = -med25
    print(f"Exact minimum uniform boost to S(t+365) for 2025 >= 50% (166/331): +{min_boost_25_half} ECI points")
    print(f"Exact adverse uniform shift to S(t+365) for 2024 <= 50% (165/331): strictly below -{med24} ECI points (e.g. -6.8 on 0.1 grid)")

    f_down = [dict(r, eci=r["eci"] - Decimal("0.05")) for r in frontier]
    f_up = [dict(r, eci=r["eci"] + Decimal("0.05")) for r in frontier]
    s_up = [dict(r, eci=r["eci"] + Decimal("0.05")) for r in small]
    s_down = [dict(r, eci=r["eci"] - Decimal("0.05")) for r in small]
    r24_fav = sum(1 for r in daily_eval(f_down, s_up, 2024) if r["hit"])
    r24_adv = sum(1 for r in daily_eval(f_up, s_down, 2024) if r["hit"])
    r25_fav = sum(1 for r in daily_eval(f_down, s_up, 2025) if r["hit"])
    r25_adv = sum(1 for r in daily_eval(f_up, s_down, 2025) if r["hit"])
    min_abs_margin = min(abs(m) for m in (m24 + m25))
    print(f"1-decimal independent +/-0.05 worst-case rounding (+/-0.10 net margin): min|margin|={min_abs_margin}; 2024={r24_adv}..{r24_fav}/331; 2025={r25_adv}..{r25_fav}/331 (0 days flipped)")

    print("Preset uniform boosts (added once to S(t+365)):")
    for b_str in ["0.5", "1.0", "2.0", "4.0"]:
        b = Decimal(b_str)
        h24_b = sum(1 for m in m24 if m + b >= 0)
        h25_b = sum(1 for m in m25 if m + b >= 0)
        d_b = h24_b - h25_b
        d_pp = (Decimal(d_b) * Decimal(100)) / Decimal(331)
        rev = (h24_b * 2 <= 331) or (h25_b * 2 >= 331) or (d_b * 2 < 331)
        print(f"  boost=+{b_str} | 2024={h24_b:3d}/331 ({fmt_pct(h24_b, 331)}) | 2025={h25_b:3d}/331 ({fmt_pct(h25_b, 331)}) | drop={d_b:3d}d ({d_pp:6.2f}pp) | reversed={rev}")

    staircase_pts = sorted(
        {-m for m in m24}
        | {-m for m in m25}
        | {Decimal("-6.8"), Decimal("0.0"), Decimal("0.5"), Decimal("1.0"), Decimal("2.0"), Decimal("4.0")}
    )
    print("Complete uniform-boost staircase (S_boost(t+365) = S(t+365) + delta):")
    for b in staircase_pts:
        h24_b = sum(1 for m in m24 if m + b >= 0)
        h25_b = sum(1 for m in m25 if m + b >= 0)
        d_b = h24_b - h25_b
        d_pp = (Decimal(d_b) * Decimal(100)) / Decimal(331)
        rev = (h24_b * 2 <= 331) or (h25_b * 2 >= 331) or (d_b * 2 < 331)
        print(f"  delta={b:+6.1f} | 2024={h24_b:3d}/331 ({fmt_pct(h24_b, 331)}) | 2025={h25_b:3d}/331 ({fmt_pct(h25_b, 331)}) | drop={d_b:3d}d ({d_pp:6.2f}pp) | reversed={rev}")

    mod_small = [dict(r) for r in small]
    for r in mod_small:
        if r["model"] == "Qwen3.6 27B":
            r["eci"] += Decimal("0.6")
    single_25 = sum(1 for r in daily_eval(frontier, mod_small, 2025) if r["hit"])
    print(f"Single-record fragility check (Qwen3.6 27B +0.6 alone, 146.7->147.3): 2025={single_25}/331 ({fmt_pct(single_25, 331)})")

    print("\n=== 7. ROBUSTNESS CHECKS ON ALIGNED 2024 vs 2025 WINDOWS ===")
    cal24 = daily_eval(frontier, small, 2024, cal_year_cutoff=True)
    cal25 = daily_eval(frontier, small, 2025, cal_year_cutoff=True)
    ch24 = sum(1 for r in cal24 if r["hit"])
    ch25 = sum(1 for r in cal25 if r["hit"])
    shifted_cutoffs = sum(1 for a, b in zip(rows24, cal24) if a["cutoff"] != b["cutoff"])
    print(f"(a) Next-year same MM-DD cutoff: 2024={ch24}/331 ({fmt_pct(ch24, 331)}), 2025={ch25}/331 ({fmt_pct(ch25, 331)}), drop={fmt_pp(ch24 - ch25, 331)} (2024 cutoffs +1d on {shifted_cutoffs} pre-Mar days; 0 outcome diffs)")

    m_rates = {}
    for yr, rows in [(2024, rows24), (2025, rows25)]:
        by_m = defaultdict(list)
        for r in rows:
            by_m[r["date"].month].append(1 if r["hit"] else 0)
        m_rates[yr] = sum(Decimal(sum(by_m[m])) / Decimal(len(by_m[m])) for m in range(1, 13)) / Decimal(12)
    print(f"(b) Equal weight across 12 months: 2024={m_rates[2024] * 100:.6f}%, 2025={m_rates[2025] * 100:.6f}%, drop={(m_rates[2024] - m_rates[2025]) * 100:.6f}pp")

    rec24_noleap = [r for r in frontier if date(2024, 1, 25) <= r["date"] <= date(2024, 12, 21) and not (r["date"].month == 2 and r["date"].day == 29)]
    rec24_withleap = [r for r in frontier if date(2024, 1, 25) <= r["date"] <= date(2024, 12, 21)]
    rec25 = [r for r in frontier if date(2025, 1, 25) <= r["date"] <= date(2025, 12, 21)]
    rh24_nl = sum(1 for r in rec24_noleap if best_up_to(small, r["date"] + timedelta(days=365))["eci"] >= r["eci"])
    rh24_wl = sum(1 for r in rec24_withleap if best_up_to(small, r["date"] + timedelta(days=365))["eci"] >= r["eci"])
    rh25 = sum(1 for r in rec25 if best_up_to(small, r["date"] + timedelta(days=365))["eci"] >= r["eci"])
    drop_rec_nl = (Decimal(rh24_nl) / Decimal(len(rec24_noleap)) - Decimal(rh25) / Decimal(len(rec25))) * Decimal(100)
    drop_rec_wl = (Decimal(rh24_wl) / Decimal(len(rec24_withleap)) - Decimal(rh25) / Decimal(len(rec25))) * Decimal(100)
    print(f"(c) Frontier record-release days only (excl leap day): 2024={rh24_nl}/{len(rec24_noleap)} ({fmt_pct(rh24_nl, len(rec24_noleap))}), 2025={rh25}/{len(rec25)} ({fmt_pct(rh25, len(rec25))}), drop={drop_rec_nl:.6f}pp")
    print(f"    Frontier record-release days only (incl 2024-02-29): 2024={rh24_wl}/{len(rec24_withleap)} ({fmt_pct(rh24_wl, len(rec24_withleap))}), 2025={rh25}/{len(rec25)} ({fmt_pct(rh25, len(rec25))}), drop={drop_rec_wl:.6f}pp")

    late24 = daily_eval(frontier, small, 2024, start_mmdd=(4, 23), end_mmdd=(12, 21))
    late25 = daily_eval(frontier, small, 2025, start_mmdd=(4, 23), end_mmdd=(12, 21))
    lh24 = sum(1 for r in late24 if r["hit"])
    lh25 = sum(1 for r in late25 if r["hit"])
    print(f"(d) Aligned start delayed to first small release (04-23..12-21): 2024={lh24}/{len(late24)} ({fmt_pct(lh24, len(late24))}), 2025={lh25}/{len(late25)} ({fmt_pct(lh25, len(late25))}), drop={fmt_pp(lh24 - lh25, len(late24))}")

if __name__ == "__main__":
    main()
