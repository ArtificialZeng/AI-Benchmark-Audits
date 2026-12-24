#!/usr/bin/env python3
"""HL01 offline exact rational minimax audit for HLE-Verified v4 Table 2."""

from decimal import Decimal
from fractions import Fraction
import math
import sys

HL01_RAW_BLOCK = (
    "BEGIN HL01",
    "model raw_full corrected_full printed_full_delta raw_edited corrected_edited printed_edited_delta",
    "Gemini3-pro 40.42 48.2 7.78 18.99 48.93 29.94",
    "GPT-5.2-High 33.35 43.3 9.95 14.44 52.48 38.04",
    "Claude-Opus4.5 30.00 38.8 8.80 14.20 48.16 33.96",
    "Grok-4.1-fast-reasoning 19.94 29.0 9.06 8.25 43.07 34.82",
    "Claude-Opus4.6 38.95 46.8 7.85 20.03 50.16 30.13",
    "Deepseek-V3.2 24.90 36.4 11.50 7.87 47.45 39.58",
    "Qwen3-Max-Thinking 30.00 38.2 8.20 14.2 48.48 34.28",
    "END HL01",
)

BODY_PAIRED_DELTAS = (
    ("Gemini3-pro", "7.58", "29.94"),
    ("GPT-5.2-High", "9.95", "38.04"),
    ("Claude-Opus4.5", "8.68", "32.94"),
    ("Grok-4.1-fast-reasoning", "9.26", "34.82"),
    ("Claude-Opus4.6", "7.75", "30.13"),
    ("Deepseek-V3.2", "10.79", "39.58"),
)

BODY_FULL_ONLY_QWEN = ("Qwen3-Max-Thinking", "8.92", None)
THRESHOLD = Fraction(1, 2)


def parse_hl01_block(lines):
    cleaned = [ln.strip() for ln in lines if ln.strip()]
    assert cleaned[0] == "BEGIN HL01" and cleaned[-1] == "END HL01"
    expected = [
        "model", "raw_full", "corrected_full", "printed_full_delta",
        "raw_edited", "corrected_edited", "printed_edited_delta",
    ]
    assert cleaned[1].split() == expected
    rows = [tuple(ln.split()) for ln in cleaned[2:-1]]
    assert len(rows) == 7 and all(len(r) == 7 for r in rows)
    return tuple(rows)


def parse_cell(token, fixed_half=None):
    dec = Decimal(token)
    val = Fraction(dec)
    exp_val = dec.as_tuple().exponent
    places = -exp_val if exp_val < 0 else 0
    half = Fraction(1, 2 * (10 ** places)) if fixed_half is None else fixed_half
    return {"str": token, "places": places, "val": val, "half": half, "lo": val - half, "hi": val + half}


def build_4col_models(rows, fixed_half=None):
    models = []
    for row in rows:
        rf, cf = parse_cell(row[1], fixed_half), parse_cell(row[2], fixed_half)
        pfd = parse_cell(row[3], fixed_half)
        re, ce = parse_cell(row[4], fixed_half), parse_cell(row[5], fixed_half)
        ped = parse_cell(row[6], fixed_half)
        assert cf["val"] - rf["val"] == pfd["val"]
        assert ce["val"] - re["val"] == ped["val"]
        models.append({
            "model": row[0], "mode": "4col", "rf": rf, "cf": cf, "re": re, "ce": ce,
            "LF": cf["lo"] - rf["hi"], "UF": cf["hi"] - rf["lo"],
            "LE": ce["lo"] - re["hi"], "UE": ce["hi"] - re["lo"],
        })
    return models


def build_2col_models(pairs, fixed_half=None):
    models = []
    for name, fd_s, ed_s in pairs:
        fd, ed = parse_cell(fd_s, fixed_half), parse_cell(ed_s, fixed_half)
        models.append({
            "model": name, "mode": "2col", "fd": fd, "ed": ed,
            "LF": fd["lo"], "UF": fd["hi"], "LE": ed["lo"], "UE": ed["hi"],
        })
    return models


def solve_minimax(models):
    lines = [(Fraction(0), Fraction(0), "ZERO", "zero")]
    for item in models:
        lines.append((-item["UE"], item["LF"], item["model"], "down"))
        lines.append((item["LE"], -item["UF"], item["model"], "up"))
    cands = {Fraction(0), Fraction(1)}
    for i in range(len(lines)):
        a1, b1 = lines[i][0], lines[i][1]
        for j in range(i + 1, len(lines)):
            a2, b2 = lines[j][0], lines[j][1]
            if a1 != a2:
                p_int = (b2 - b1) / (a1 - a2)
                if Fraction(0) <= p_int <= Fraction(1):
                    cands.add(p_int)
    best_r = min(max(a * p + b for a, b, _, _ in lines) for p in cands)
    opt_ps = sorted(p for p in cands if max(a * p + b for a, b, _, _ in lines) == best_r)
    p_lo, p_hi = opt_ps[0], opt_ps[-1]
    p_mid = (p_lo + p_hi) / 2
    active = [e for e in lines if e[0] * p_mid + e[1] == best_r]
    down_act = [e for e in active if e[3] == "down"]
    up_act = [e for e in active if e[3] == "up"]
    dual = None
    if down_act and up_act:
        da, ua = down_act[0], up_act[0]
        ue_a, lf_a, le_b, uf_b = -da[0], da[1], ua[0], -ua[1]
        lam_a = le_b / (ue_a + le_b)
        lam_b = ue_a / (ue_a + le_b)
        dual_val = lam_a * lf_a - lam_b * uf_b
        assert lam_a > 0 and lam_b > 0 and lam_a + lam_b == 1 and dual_val == best_r
        dual = {"down": da[2], "up": ua[2], "w_down": lam_a, "w_up": lam_b, "val": dual_val}
    return {"R_star": best_r, "p_lo": p_lo, "p_hi": p_hi, "active": active, "dual": dual}


def construct_witness(models, p_val):
    out = []
    for item in models:
        lf, uf, le, ue = item["LF"], item["UF"], item["LE"], item["UE"]
        lo_gap, hi_gap = lf - p_val * ue, uf - p_val * le
        if lo_gap > 0:
            min_res, df_c, de_c = lo_gap, lf, ue
        elif hi_gap < 0:
            min_res, df_c, de_c = -hi_gap, uf, le
        else:
            min_res = Fraction(0)
            de_mid = (le + ue) / 2
            if p_val == 0:
                df_c, de_c = Fraction(0), de_mid
            else:
                target = p_val * de_mid
                if lf <= target <= uf:
                    df_c, de_c = target, de_mid
                elif target < lf:
                    df_c, de_c = lf, lf / p_val
                else:
                    df_c, de_c = uf, uf / p_val
        if item["mode"] == "4col":
            rf_c = max(item["rf"]["lo"], min(item["rf"]["hi"], item["cf"]["hi"] - df_c))
            cf_c = rf_c + df_c
            re_c = max(item["re"]["lo"], min(item["re"]["hi"], item["ce"]["hi"] - de_c))
            ce_c = re_c + de_c
            assert item["rf"]["lo"] <= rf_c <= item["rf"]["hi"]
            assert item["cf"]["lo"] <= cf_c <= item["cf"]["hi"]
            assert item["re"]["lo"] <= re_c <= item["re"]["hi"]
            assert item["ce"]["lo"] <= ce_c <= item["ce"]["hi"]
            res = abs((cf_c - rf_c) - p_val * (ce_c - re_c))
            assert res == min_res
            out.append({"model": item["model"], "rf": rf_c, "cf": cf_c, "re": re_c, "ce": ce_c, "res": res})
        else:
            assert lf <= df_c <= uf and le <= de_c <= ue
            res = abs(df_c - p_val * de_c)
            assert res == min_res
            out.append({"model": item["model"], "df": df_c, "de": de_c, "res": res})
    return out


def fmt_f(val, d=8):
    return f"{val} ({float(val):.{d}f})"


def verdict(r_val):
    return "SUPPORTED (> 0.5 pp)" if r_val > THRESHOLD else "REFUTED / NOT SUPPORTED (<= 0.5 pp)"


def print_witness(rows):
    for w in rows:
        print(
            f"    {w['model']:24s} | RF={float(w['rf']):.3f} ({w['rf']}) "
            f"CF={float(w['cf']):.3f} ({w['cf']}) RE={float(w['re']):.3f} ({w['re']}) "
            f"CE={float(w['ce']):.3f} ({w['ce']}) | res={fmt_f(w['res'], 6)}"
        )


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            raw_lines = fh.readlines()
    else:
        raw_lines = list(HL01_RAW_BLOCK)
    rows = parse_hl01_block(raw_lines)

    print("HL01 EXACT RATIONAL MINIMAX AUDIT LOG")
    print("=" * 72)
    main_m = build_4col_models(rows, None)
    print("1. INPUT PRECISION & HALF-ULP INTERVALS (v4 Table 2, 7 models)")
    for m in main_m:
        print(
            f"  {m['model']:24s} | RF={m['rf']['str']}(+-{float(m['rf']['half']):.3f}) "
            f"CF={m['cf']['str']}(+-{float(m['cf']['half']):.3f}) "
            f"RE={m['re']['str']}(+-{float(m['re']['half']):.3f}) "
            f"CE={m['ce']['str']}(+-{float(m['ce']['half']):.3f}) | "
            f"dF=[{float(m['LF']):.3f}, {float(m['UF']):.3f}] "
            f"dE=[{float(m['LE']):.3f}, {float(m['UE']):.3f}]"
        )

    res = solve_minimax(main_m)
    r_star, p_lo, p_hi, dual = res["R_star"], res["p_lo"], res["p_hi"], res["dual"]
    assert dual is not None
    print()
    print("2. MAIN CONDITIONAL HYPOTHESIS TEST (4 accuracy cols, display half-ULP)")
    print(f"  Optimal common proportion p_opt : [{fmt_f(p_lo)}, {fmt_f(p_hi)}]")
    print(f"  Global minimax residual R_star  : {fmt_f(r_star)}")
    print(f"  Excess over 0.5 pp threshold    : {fmt_f(r_star - THRESHOLD)}")
    print(f"  Verdict                         : {verdict(r_star)}")
    print(
        f"  Dual active certificate         : down={dual['down']} (w={dual['w_down']}), "
        f"up={dual['up']} (w={dual['w_up']}), bound={fmt_f(dual['val'])}"
    )

    print()
    print("3. FEASIBLE PROPORTION INTERVAL CERTIFICATE AT TOLERANCE = 0.5 PP")
    p_ints = []
    for m in main_m:
        pmin = max(Fraction(0), (m["LF"] - THRESHOLD) / m["UE"])
        pmax = min(Fraction(1), (m["UF"] + THRESHOLD) / m["LE"])
        p_ints.append((m["model"], pmin, pmax))
        print(f"  {m['model']:24s} : [{fmt_f(pmin)}, {fmt_f(pmax)}]")
    max_lo, min_hi = max(x[1] for x in p_ints), min(x[2] for x in p_ints)
    assert max_lo > min_hi
    print(f"  Intersection check: max(p_min)={fmt_f(max_lo)} > min(p_max)={fmt_f(min_hi)} -> EMPTY")

    print()
    print("4. ALL PAIRWISE CONTRADICTIONS STRICTLY EXCEEDING 0.5 PP (MAIN TEST)")
    p_cnt = 0
    for i in range(len(main_m)):
        for j in range(i + 1, len(main_m)):
            pr = solve_minimax([main_m[i], main_m[j]])
            if pr["R_star"] > THRESHOLD:
                p_cnt += 1
                print(
                    f"  Pair {p_cnt}: ({main_m[i]['model']}, {main_m[j]['model']}) -> "
                    f"R_pair={fmt_f(pr['R_star'])} at p={fmt_f(pr['p_lo'])}"
                )
    assert p_cnt == 4

    print()
    print("5. OPTIMAL ROUNDING WITNESS CONSTRUCTION AT p_star = 3940/14763")
    wit = construct_witness(main_m, p_lo)
    assert max(w["res"] for w in wit) == r_star
    print_witness(wit)

    print()
    print("6. LEAVE-ONE-OUT ROBUSTNESS (DROP EACH MODEL ONE BY ONE)")
    for idx in range(len(main_m)):
        sub = main_m[:idx] + main_m[idx + 1:]
        lr = solve_minimax(sub)
        lw = construct_witness(sub, lr["p_lo"])
        assert max(x["res"] for x in lw) == lr["R_star"]
        ld = lr["dual"]
        print(
            f"  Drop {main_m[idx]['model']:24s} | R_star={fmt_f(lr['R_star'], 6)} | "
            f"p_opt=[{lr['p_lo']}, {lr['p_hi']}] ({float(lr['p_lo']):.6f}) | "
            f"active=({ld['down']} w={ld['w_down']} vs {ld['up']} w={ld['w_up']}) | {verdict(lr['R_star'])}"
        )
        if lr["p_lo"] != p_lo:
            print_witness(lw)

    print()
    print("7. SECONDARY CONTROLS")
    ca_m = build_4col_models(rows, Fraction(5, 100))
    ra = solve_minimax(ca_m)
    assert max(x["res"] for x in construct_witness(ca_m, ra["p_lo"])) == ra["R_star"]
    print(f"  Control A (4 cols +-0.05): R_star={fmt_f(ra['R_star'], 6)}, p={fmt_f(ra['p_lo'], 6)} -> {verdict(ra['R_star'])}")

    p_pairs = tuple((r[0], r[3], r[6]) for r in rows)
    for tag, hv in (("half-ULP +-0.005", None), ("exact +-0", Fraction(0)), ("uniform +-0.05", Fraction(5, 100))):
        cb_m = build_2col_models(p_pairs, hv)
        rb = solve_minimax(cb_m)
        assert max(x["res"] for x in construct_witness(cb_m, rb["p_lo"])) == rb["R_star"]
        print(f"  Control B (printed deltas, {tag}): R_star={fmt_f(rb['R_star'], 6)}, p={fmt_f(rb['p_lo'], 6)} -> {verdict(rb['R_star'])}")

    for tag, hv in (("half-ULP +-0.005", None), ("exact +-0", Fraction(0)), ("uniform +-0.05", Fraction(5, 100))):
        cc_m = build_2col_models(BODY_PAIRED_DELTAS, hv)
        rc = solve_minimax(cc_m)
        assert max(x["res"] for x in construct_witness(cc_m, rc["p_lo"])) == rc["R_star"]
        print(f"  Control C (prose 6 paired, {tag}): R_star={fmt_f(rc['R_star'], 6)}, p={fmt_f(rc['p_lo'], 6)} -> {verdict(rc['R_star'])}")

    cc7_m = build_2col_models(BODY_PAIRED_DELTAS + (("Qwen3-Max-Thinking", "8.92", "34.28"),), None)
    rc7 = solve_minimax(cc7_m)
    print(f"  Control C sensitivity (7 models w/ Table 2 34.28, +-0.005): R_star={fmt_f(rc7['R_star'], 6)}, p={fmt_f(rc7['p_lo'], 6)} -> {verdict(rc7['R_star'])}")

    print()
    print("8. BODY-TEXT (SECTION 5.2) VS TABLE 2 DISCREPANCY AUDIT")
    bmap = {n: (fd, ed) for n, fd, ed in BODY_PAIRED_DELTAS}
    bmap[BODY_FULL_ONLY_QWEN[0]] = (BODY_FULL_ONLY_QWEN[1], BODY_FULL_ONLY_QWEN[2])
    for r in rows:
        bf, be = bmap[r[0]]
        dfd = Fraction(Decimal(bf)) - Fraction(Decimal(r[3]))
        ed_s = "OMITTED in prose (table=34.28)" if be is None else f"prose={be} vs table={r[6]} (diff={float(Fraction(Decimal(be)) - Fraction(Decimal(r[6]))):+.2f} pp)"
        print(f"  {r[0]:24s} | Full: prose={bf} vs table={r[3]} (diff={float(dfd):+.2f} pp) | Edited: {ed_s}")

    print()
    print("9. ILLUSTRATIVE 5-ROLLOUT (AVG5) UNEDITED RESAMPLING SD BENCHMARK")
    for nf in (1500, 1811, 2158):
        nu = round((1.0 - float(p_lo)) * nf)
        sd1 = (100.0 / nf) * math.sqrt(nu * 2.0 * 0.16 / 5.0)
        sd2 = (100.0 / nf) * math.sqrt(nu * 2.0 * 0.25 / 5.0)
        print(f"  N_full={nf:4d} (N_unedit={nu:4d}) -> single-model unedited shift SD: {sd1:.4f} pp (var=0.16) to {sd2:.4f} pp (max var=0.25)")

    print()
    print("ALL SELF-CHECKS PASSED.")


if __name__ == "__main__":
    main()
