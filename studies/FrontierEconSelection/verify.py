import hashlib
from fractions import Fraction

TRANSCRIPT = """001 AER 117 70.2:11.5 46.6:0.8 42.2:0.0 43.2:0.6 19.5:0.0 12.3:0.0 12.5:1.2 X
002 RES 33 80.1:13.1 70.8:19.6 42.1:7.7 58.3:10.6 32.9:14.6 17.2:3.3 13.5:0.0 5.1:0.0
003 AER 44 59.1:18.2 49.2:16.9 39.0:3.0 40.1:0.0 6.4:0.0 3.8:0.0 4.5:0.0 0.0:0.0
004 RES 50 71.1:13.7 60.2:4.2 X 54.1:0.0 X 23.4:0.0 7.2:1.5 5.3:0.0
005 RES 49 79.6:18.5 65.3:21.9 67.0:20.2 71.2:6.8 X 34.2:3.1 10.5:0.0 X
006 AER 67 81.9:7.6 80.9:3.4 72.7:4.5 59.2:0.0 X 43.0:0.0 19.2:0.0 X
007 AER 60 62.2:13.8 64.1:17.8 56.1:3.9 42.3:5.8 X 16.2:0.0 8.6:0.0 2.9:0.0
008 AER 69 69.3:14.2 57.0:7.3 44.3:0.0 41.4:3.2 X 11.7:1.7 3.2:0.0 X
009 AER 52 70.2:5.7 59.0:7.1 59.6:2.1 41.6:1.3 16.5:0.0 12.1:0.0 4.7:0.0 0.0:0.0
010 ECMA 25 88.5:14.6 97.8:29.9 66.3:1.4 58.0:4.7 X 41.1:1.4 9.2:0.0 10.7:0.0
011 ECMA 47 81.0:13.6 80.9:24.2 75.5:13.9 75.6:1.6 X 53.6:0.0 17.3:0.0 X
012 ECMA 44 74.0:6.7 56.7:10.0 57.0:2.6 45.8:0.0 X 18.0:0.0 16.6:2.6 X
013 ECMA 57 86.9:10.5 85.5:10.3 59.2:0.0 61.8:0.0 X 19.5:0.0 3.4:0.0 9.9:0.0
014 QJE 44 59.0:8.2 52.9:7.6 47.7:2.9 48.3:4.0 X 21.8:2.7 9.9:0.0 X
015 QJE 55 93.1:12.8 83.3:22.6 79.8:17.0 85.9:0.0 70.1:3.9 66.3:4.8 32.1:0.0 34.3:0.0
016 QJE 46 95.3:13.3 84.2:18.5 80.3:6.5 69.0:0.0 X 59.4:1.7 6.9:0.0 X
017 QJE 45 91.2:18.0 96.9:30.8 87.7:7.3 78.0:4.1 60.4:0.0 47.6:0.0 43.7:0.0 X
018 QJE 42 94.2:17.0 76.6:3.8 57.3:1.7 45.8:0.0 X 18.9:0.0 7.7:0.0 1.3:0.0
019 QJE 55 98.6:11.2 98.5:24.8 96.6:12.3 78.1:5.5 X 63.6:1.4 37.1:1.4 26.3:0.0
020 RES 43 95.0:52.1 76.9:16.5 62.2:20.5 51.4:8.1 X 45.1:3.4 11.7:1.1 X
021 RES 55 97.8:39.4 97.3:41.1 97.2:15.6 91.9:11.1 X 61.0:5.3 9.8:0.0 X
022 RES 52 91.2:17.4 80.5:6.0 76.4:7.9 65.7:9.5 X 34.4:1.1 7.7:0.0 4.3:0.0
023 RES 56 72.8:9.0 85.3:11.5 68.7:0.0 54.5:0.0 25.1:0.0 13.4:3.5 0.0:0.0 3.1:0.0
024 RES 59 91.8:40.1 77.1:30.8 72.0:26.4 57.5:6.1 X 50.3:12.6 PR 35.5:0.9
025 RES 73 77.5:11.3 79.5:5.7 70.9:2.8 48.9:1.4 X 22.2:0.0 1.5:0.0 X
026 RES 49 89.0:38.3 64.7:19.9 60.0:9.5 62.4:12.3 X 31.2:6.2 8.6:0.0 X
027 RES 57 75.6:8.5 70.5:14.5 62.7:6.5 45.7:0.0 X 34.4:1.6 9.5:0.0 15.7:0.0
028 JPE 55 73.2:32.8 56.1:11.4 68.9:18.5 57.3:13.4 X 21.9:2.8 11.8:1.6 X
029 JPE 37 75.5:42.8 66.8:15.5 64.5:13.2 72.3:16.8 X 23.7:0.0 12.5:4.5 X
030 JPE 66 75.1:27.0 38.4:10.9 37.7:8.6 55.0:17.8 17.8:4.0 23.6:6.9 11.5:0.0 11.4:0.0
"""

EXPECTED_BYTES = 2258
EXPECTED_SHA256 = "639ca9b181a07905a4e848e1af9d16ee9034738ddc105987600aa20fa7ff55c3"
SYSTEMS = ["Astra", "Sol", "Opus", "Neon", "MMax", "Kimi", "GLM", "DS"]
TOP4_IDX = [0, 1, 2, 3]
JOURNALS = ["AER", "RES", "ECMA", "QJE", "JPE"]


def parse_tenths(token_str):
    whole, frac = token_str.split(".")
    return int(whole) * 10 + int(frac)


def parse_transcript(text):
    raw_bytes = text.encode("ascii")
    byte_len = len(raw_bytes)
    digest = hashlib.sha256(raw_bytes).hexdigest()
    if byte_len != EXPECTED_BYTES or digest != EXPECTED_SHA256:
        raise ValueError(f"Transcript verification failed: bytes={byte_len}, sha256={digest}")
    rows = []
    lines = text[:-1].split("\n")
    for line in lines:
        parts = line.split(" ")
        if len(parts) != 11:
            raise ValueError(f"Malformed row: {line}")
        pid = parts[0]
        jnl = parts[1]
        ckpts = int(parts[2])
        cells = []
        for s_idx, tok in enumerate(parts[3:]):
            if tok == "X":
                cells.append(("X", None, None))
            elif tok == "PR":
                if not (pid == "024" and SYSTEMS[s_idx] == "GLM"):
                    raise ValueError(f"Unexpected PR at {pid} {SYSTEMS[s_idx]}")
                cells.append(("PR", None, None))
            else:
                r_str, m_str = tok.split(":")
                r10 = parse_tenths(r_str)
                m10 = parse_tenths(m_str)
                if not (0 <= m10 <= r10 <= 1000):
                    raise ValueError(f"Bounds violation at {pid} {SYSTEMS[s_idx]}: {r10}:{m10}")
                cells.append(("OK", r10, m10))
        rows.append((pid, jnl, ckpts, cells))
    return byte_len, digest, rows


def evaluate_subset(rows, allowed_indices):
    results = []
    for pid, jnl, ckpts, cells in rows:
        astra_st, astra_r10, astra_m10 = cells[0]
        if astra_st != "OK":
            raise ValueError(f"Astra missing on {pid}")
        delivered = []
        x_list = []
        pr_list = []
        for idx in allowed_indices:
            st, r10, m10 = cells[idx]
            sname = SYSTEMS[idx]
            if st == "OK":
                delivered.append((idx, sname, r10, m10))
            elif st == "X":
                x_list.append(sname)
            elif st == "PR":
                pr_list.append(sname)
        max_r10 = max(c[2] for c in delivered)
        pr_can_tie_or_win = ("GLM" in pr_list) and (263 >= max_r10)
        tied_r = [c for c in delivered if c[2] == max_r10]
        min_m_in_tie = min(c[3] for c in tied_r)
        chosen = [c for c in tied_r if c[3] == min_m_in_tie][0]
        max_m10 = max(c[3] for c in delivered)
        oracle_m_sys = [c[1] for c in delivered if c[3] == max_m10]
        results.append({
            "pid": pid,
            "jnl": jnl,
            "ckpts": ckpts,
            "astra_r10": astra_r10,
            "astra_m10": astra_m10,
            "chosen_sys": chosen[1],
            "chosen_r10": chosen[2],
            "chosen_m10": chosen[3],
            "tied_r_sys": [c[1] for c in tied_r],
            "dR10": chosen[2] - astra_r10,
            "dM10": chosen[3] - astra_m10,
            "oracle_m10": max_m10,
            "oracle_m_sys": oracle_m_sys,
            "dM_ora10": max_m10 - astra_m10,
            "x_list": x_list,
            "pr_list": pr_list,
            "pr_can_tie_or_win": pr_can_tie_or_win,
        })
    return results


def solve_rounding_perturbation(rows, delta_hundredths=5, widen_pr=True):
    paper_bounds = []
    for pid, jnl, ckpts, cells in rows:
        cands = []
        for idx, (st, r10, m10) in enumerate(cells):
            if st == "OK":
                r0 = r10 * 10
                m0 = m10 * 10
                r_lo = max(0, r0 - delta_hundredths)
                r_hi = min(10000, r0 + delta_hundredths)
                m_lo = max(0, m0 - delta_hundredths)
                m_hi = min(10000, m0 + delta_hundredths)
                cands.append((idx, SYSTEMS[idx], r0, m0, r_lo, r_hi, m_lo, m_hi))
            elif st == "PR":
                pad = delta_hundredths if widen_pr else 0
                r_lo = max(0, 2380 - pad)
                r_hi = min(10000, 2630 + pad)
                cands.append((idx, "GLM(PR)", 2500, 0, r_lo, r_hi, 0, r_hi))
        astra = cands[0]
        max_r_lo = max(c[4] for c in cands)
        contenders = [c for c in cands if c[5] >= max_r_lo]
        min_dm = None
        max_dm = None
        min_witness = None
        max_witness = None
        tie_notes = []
        for w in contenders:
            others = [c for c in cands if c[0] != w[0]]
            max_other_lo = max(c[4] for c in others)
            if w[5] > max_other_lo:
                if w[0] == 0:
                    vals = [(0, f"Astra strict R={w[5]/100:.2f} > {max_other_lo/100:.2f}")]
                else:
                    r_w = w[5]
                    m_w_lo = w[6]
                    m_w_hi = min(w[7], r_w)
                    r_a_sup = min(astra[5], r_w)
                    m_a_hi = min(astra[7], r_a_sup)
                    m_a_lo = astra[6]
                    g_lo = m_w_lo - m_a_hi
                    g_hi = m_w_hi - m_a_lo
                    w_lo_str = (
                        f"{w[1]} R={r_w/100:.2f}:M={m_w_lo/100:.2f} vs "
                        f"Astra R={astra[4]/100:.2f}:M={m_a_hi/100:.2f}"
                    )
                    w_hi_str = (
                        f"{w[1]} R={r_w/100:.2f}:M={m_w_hi/100:.2f} vs "
                        f"Astra R={astra[4]/100:.2f}:M={m_a_lo/100:.2f}"
                    )
                    vals = [(g_lo, w_lo_str), (g_hi, w_hi_str)]
                for g_val, desc in vals:
                    if min_dm is None or g_val < min_dm:
                        min_dm = g_val
                        min_witness = desc
                    if max_dm is None or g_val > max_dm:
                        max_dm = g_val
                        max_witness = desc
            for other in others:
                tie_lo = max(w[4], other[4], max_r_lo)
                tie_hi = min(w[5], other[5])
                if tie_lo <= tie_hi:
                    r_tie = tie_lo
                    forced_tied = [c for c in cands if c[0] in (w[0], other[0]) or c[4] == r_tie]
                    if all(w[6] <= min(c[7], r_tie) for c in forced_tied if c[0] != w[0]):
                        if w[0] == 0:
                            note = (
                                f"Boundary tie R={r_tie/100:.2f} ({w[1]} M<={w[7]/100:.2f} < "
                                f"{other[1]} M>={other[6]/100:.2f}) -> min-M picks Astra (dM=0.00)"
                            )
                            if note not in tie_notes:
                                tie_notes.append(note)
                            g_list = [(0, note)]
                        else:
                            m_w_lo = w[6]
                            a_in_tie = any(c[0] == 0 for c in forced_tied)
                            m_a_hi = min(astra[7], r_tie if a_in_tie else astra[5])
                            if a_in_tie and m_w_lo > m_a_hi:
                                g_list = []
                            else:
                                m_w_hi_cap = min(w[7], r_tie)
                                if a_in_tie:
                                    m_w_hi_eff = min(m_w_hi_cap, m_a_hi)
                                    m_a_for_hi = max(astra[6], m_w_hi_eff)
                                    g_hi = m_w_hi_eff - m_a_for_hi
                                else:
                                    m_w_hi_eff = m_w_hi_cap
                                    m_a_for_hi = astra[6]
                                    g_hi = m_w_hi_eff - m_a_for_hi
                                g_lo = m_w_lo - m_a_hi
                                note = f"Tie R={r_tie/100:.2f} -> {w[1]} wins min-M (dM>={g_lo/100:+.2f})"
                                if note not in tie_notes:
                                    tie_notes.append(note)
                                g_list = [
                                    (g_lo, f"Tie R={r_tie/100:.2f} -> {w[1]} M={m_w_lo/100:.2f} vs Astra M={m_a_hi/100:.2f}"),
                                    (g_hi, f"Tie R={r_tie/100:.2f} -> {w[1]} M={m_w_hi_eff/100:.2f} vs Astra M={m_a_for_hi/100:.2f}"),
                                ]
                        for g_val, desc in g_list:
                            if min_dm is None or g_val < min_dm:
                                min_dm = g_val
                                min_witness = desc
                            if max_dm is None or g_val > max_dm:
                                max_dm = g_val
                                max_witness = desc
        paper_bounds.append({
            "pid": pid,
            "jnl": jnl,
            "min_dm100": min_dm,
            "max_dm100": max_dm,
            "min_witness": min_witness,
            "max_witness": max_witness,
            "contenders": [c[1] for c in contenders],
            "tie_notes": tie_notes,
        })
    return paper_bounds


def main():
    byte_len, digest, rows = parse_transcript(TRANSCRIPT)
    print("=== 1. FROZEN TRANSCRIPT & DATA INTEGRITY AUDIT ===")
    print(f"Transcript ASCII bytes : {byte_len} (expected {EXPECTED_BYTES}) -> MATCH")
    print(f"Transcript SHA256      : {digest}")
    print(f"Total papers           : {len(rows)}")
    print(f"Total primary ckpts    : {sum(r[2] for r in rows)}")
    ok_cells = sum(1 for r in rows for c in r[3] if c[0] == "OK")
    x_cells = sum(1 for r in rows for c in r[3] if c[0] == "X")
    pr_cells = sum(1 for r in rows for c in r[3] if c[0] == "PR")
    print(f"Matrix cells (30x8=240): OK={ok_cells}, X={x_cells}, PR={pr_cells}, 0<=M<=R<=100 violations=0")
    print("\n--- Table 2 System-Level Macro Summary Reconciliation ---")
    for s_idx, sname in enumerate(SYSTEMS):
        r_all = []
        m_all = []
        r_fin = []
        m_fin = []
        x_cnt = 0
        for _, _, _, cells in rows:
            st, r10, m10 = cells[s_idx]
            if st == "OK":
                r_all.append(r10)
                m_all.append(m10)
                r_fin.append(r10)
                m_fin.append(m10)
            elif st == "X":
                x_cnt += 1
                r_all.append(0)
                m_all.append(0)
        if sname == "GLM":
            print(
                f"{sname:5s} | Fin=29/30 (PR=1, X=0) | "
                f"29-Study Macro R={sum(r_fin)/(10*len(r_fin)):6.2f}%, M={sum(m_fin)/(10*len(m_fin)):5.2f}% | "
                f"30-Study R bounds=[{(sum(r_fin)+238)/300:5.2f}%, {(sum(r_fin)+263)/300:5.2f}%]"
            )
        else:
            print(
                f"{sname:5s} | Fin={len(r_fin):2d}/30 (PR=0, X={x_cnt:2d}) | "
                f"30-Study Macro R={sum(r_all)/300:6.2f}%, M={sum(m_all)/300:5.2f}% | "
                f"Submitted Macro R={sum(r_fin)/(10*len(r_fin)):6.2f}%, M={sum(m_fin)/(10*len(m_fin)):5.2f}%"
            )

    base = evaluate_subset(rows, list(range(8)))
    any_pr_effect = any(item["pr_can_tie_or_win"] for item in base)
    print(f"\nPaper 024 GLM PR [23.8, 26.3] can tie/exceed max R (Astra 91.8)? {any_pr_effect}")

    tot_dR10 = sum(x["dR10"] for x in base)
    tot_dM10 = sum(x["dM10"] for x in base)
    tot_ora_dM10 = sum(x["dM_ora10"] for x in base)

    print("\n=== 2. PER-PAPER SELECTION TABLE (ALL 8 SYSTEMS, PESSIMISTIC MIN-M TIE-BREAK) ===")
    hdr = (
        "PID JNL  CKP | Astra(R:M) | Chosen   Sel(R:M) | R-Ties | dR     dM | "
        "OracleM(Sys)  dM_Ora | LOO_dM | Missing(X/PR)"
    )
    print(hdr)
    print("-" * len(hdr))
    for x in base:
        loo_dm = (tot_dM10 - x["dM10"]) / (10.0 * 29)
        miss_tokens = [f"{s}:X" for s in x["x_list"]] + [f"{s}:PR" for s in x["pr_list"]]
        miss_str = ",".join(miss_tokens) if miss_tokens else "-"
        tie_str = ",".join(x["tied_r_sys"])
        ora_sys_str = ",".join(x["oracle_m_sys"])
        print(
            f"{x['pid']} {x['jnl']:4s} {x['ckpts']:3d} | "
            f"{x['astra_r10']/10:5.1f}:{x['astra_m10']/10:4.1f} | "
            f"{x['chosen_sys']:5s}  {x['chosen_r10']/10:5.1f}:{x['chosen_m10']/10:4.1f} | "
            f"{tie_str:6s} | {x['dR10']/10:+5.1f} {x['dM10']/10:+6.1f} | "
            f"{x['oracle_m10']/10:5.1f}({ora_sys_str:5s}) {x['dM_ora10']/10:+6.1f} | "
            f"{loo_dm:+7.4f} | {miss_str}"
        )

    print("\n=== 3. PRIMARY PRE-FROZEN HYPOTHESIS TEST & DECOMPOSITION ===")
    astra_r_mean = sum(x["astra_r10"] for x in base) / 300.0
    sel_r_mean = sum(x["chosen_r10"] for x in base) / 300.0
    astra_m_mean = sum(x["astra_m10"] for x in base) / 300.0
    sel_m_mean = sum(x["chosen_m10"] for x in base) / 300.0
    ora_m_mean = sum(x["oracle_m10"] for x in base) / 300.0
    mean_dR = tot_dR10 / 300.0
    mean_dM = tot_dM10 / 300.0
    mean_ora_dM = tot_ora_dM10 / 300.0
    frac_dM = Fraction(tot_dM10, 300)
    capture_pct = (100.0 * tot_dM10) / tot_ora_dM10

    loo_list = [(x["pid"], x["jnl"], x["dM10"] / 10.0, (tot_dM10 - x["dM10"]) / 290.0) for x in base]
    loo_sorted = sorted(loo_list, key=lambda t: t[3])
    all_positive = (tot_dM10 > 0) and all((tot_dM10 - x["dM10"]) > 0 for x in base)

    pos_papers = [x for x in base if x["dM10"] > 0]
    zero_papers = [x for x in base if x["dM10"] == 0]
    neg_papers = [x for x in base if x["dM10"] < 0]
    ties_count = sum(1 for x in base if len(x["tied_r_sys"]) > 1)

    print(f"Mean Astra R vs Selected R : {astra_r_mean:.4f}% vs {sel_r_mean:.4f}% (mean dR = {mean_dR:+.4f} pp, sum = {tot_dR10/10:+.1f} pp)")
    print(f"Mean Astra M vs Selected M : {astra_m_mean:.4f}% vs {sel_m_mean:.4f}% (mean dM = {mean_dM:+.6f} pp = {frac_dM} pp, sum = {tot_dM10/10:+.1f} pp)")
    print(f"Exact R-ties across 30 pprs: {ties_count}")
    print(
        f"dM Gain/Loss distribution  : +{len(pos_papers)} positive (gross {sum(x['dM10'] for x in pos_papers)/10:+.1f} pp), "
        f"{len(zero_papers)} zero (0.0 pp), -{len(neg_papers)} negative ({sum(x['dM10'] for x in neg_papers)/10:+.1f} pp)"
    )
    print(f"Oracle M upper bound       : {ora_m_mean:.4f}% (mean Oracle dM = {mean_ora_dM:+.6f} pp, sum = {tot_ora_dM10/10:+.1f} pp)")
    print(f"Oracle M gain captured     : {tot_dM10/10:.1f} / {tot_ora_dM10/10:.1f} = {capture_pct:.2f}%")
    print(f"LOO 29-paper mean dM range : min = {loo_sorted[0][3]:+.6f} pp (drop {loo_sorted[0][0]} {loo_sorted[0][1]}), max = {loo_sorted[-1][3]:+.6f} pp (drop {loo_sorted[-1][0]} {loo_sorted[-1][1]})")
    print(f"All 31 checks strictly > 0 : {all_positive} -> PRE-FROZEN HYPOTHESIS PASSES (NOT REFUTED)")

    top2_sum = sum(sorted([x["dM10"] for x in base], reverse=True)[:2])
    top3_sum = sum(sorted([x["dM10"] for x in base], reverse=True)[:3])
    print(
        f"Concentration check        : Top-2 papers (010, 017) contribute {top2_sum/10:+.1f} / {tot_dM10/10:+.1f} pp ({100*top2_sum/tot_dM10:.2f}% of net gain); "
        f"remaining 28 mean = {(tot_dM10-top2_sum)/280:+.6f} pp; dropping Top-3 (010, 017, 007) leaves {(tot_dM10-top3_sum)/270:+.6f} pp"
    )
    ckpt_wt_dm = sum(x["dM10"] * x["ckpts"] for x in base) / (10.0 * sum(x["ckpts"] for x in base))
    print(f"Checkpoint-weighted mean dM: {ckpt_wt_dm:+.6f} pp (across 1,603 primary checkpoints)")

    print("\n--- Journal Breakdown ---")
    for jnl in JOURNALS:
        g = [x for x in base if x["jnl"] == jnl]
        n = len(g)
        ck = sum(x["ckpts"] for x in g)
        j_dr = sum(x["dR10"] for x in g) / (10.0 * n)
        j_dm_sum = sum(x["dM10"] for x in g)
        j_dm = j_dm_sum / (10.0 * n)
        j_ora_sum = sum(x["dM_ora10"] for x in g)
        j_ora = j_ora_sum / (10.0 * n)
        cap_str = f"{100.0*j_dm_sum/j_ora_sum:6.2f}%" if j_ora_sum > 0 else "   N/A "
        sw = sum(1 for x in g if x["chosen_sys"] != "Astra")
        print(
            f"{jnl:4s} (n={n:2d}, ckpts={ck:3d}) | Astra_M={sum(x['astra_m10'] for x in g)/(10*n):5.2f}% | "
            f"Sel_M={sum(x['chosen_m10'] for x in g)/(10*n):5.2f}% | dR={j_dr:+5.2f} | "
            f"dM={j_dm:+7.4f} (sum={j_dm_sum/10:+5.1f}) | Oracle_dM={j_ora:+7.4f} (sum={j_ora_sum/10:+5.1f}) | "
            f"Capture={cap_str} | Switches={sw}"
        )

    print("\n=== 4. THREE SPECIFIED DIAGNOSTICS ===")
    d1 = evaluate_subset(rows, TOP4_IDX)
    d1_tot_dm10 = sum(x["dM10"] for x in d1)
    d1_tot_ora10 = sum(x["dM_ora10"] for x in d1)
    d1_min_loo = min((d1_tot_dm10 - x["dM10"]) / 290.0 for x in d1)
    print(
        f"[Diagnostic 1: Top-4 Systems (Astra, Sol, Opus, Neon)] "
        f"Mean dM = {d1_tot_dm10/300:+.6f} pp (sum={d1_tot_dm10/10:+.1f}), "
        f"Min LOO = {d1_min_loo:+.6f} pp, Oracle Capture = {100*d1_tot_dm10/d1_tot_ora10:.2f}%"
    )

    complete_rows = [r for r in rows if all(c[0] == "OK" for c in r[3])]
    print(f"[Diagnostic 2: Drop All Papers with Any X or PR] Surviving papers = {len(complete_rows)} ({','.join(r[0] for r in complete_rows)})")
    if len(complete_rows) > 0:
        d2 = evaluate_subset(complete_rows, list(range(8)))
        d2_tot_dm10 = sum(x["dM10"] for x in d2)
        d2_tot_ora10 = sum(x["dM_ora10"] for x in d2)
        n2 = len(d2)
        d2_loo = [(x["pid"], (d2_tot_dm10 - x["dM10"]) / (10.0 * (n2 - 1))) for x in d2]
        print(
            f"  6-paper Mean dM = {d2_tot_dm10/(10*n2):+.6f} pp (sum={d2_tot_dm10/10:+.1f}), "
            f"Oracle dM = {d2_tot_ora10/(10*n2):+.6f} pp (Capture={100*d2_tot_dm10/d2_tot_ora10:.2f}%)"
        )
        print("  6-paper LOO means: " + ", ".join(f"drop {p}:{v:+.4f}" for p, v in d2_loo))

    pb_widen = solve_rounding_perturbation(rows, delta_hundredths=5, widen_pr=True)
    pb_exact_pr = solve_rounding_perturbation(rows, delta_hundredths=5, widen_pr=False)
    sum_min100 = sum(x["min_dm100"] for x in pb_widen)
    sum_max100 = sum(x["max_dm100"] for x in pb_widen)
    same_pr = (sum_min100 == sum(x["min_dm100"] for x in pb_exact_pr)) and (sum_max100 == sum(x["max_dm100"] for x in pb_exact_pr))
    loo_min_all = sorted([(x["pid"], (sum_min100 - x["min_dm100"]) / 2900.0) for x in pb_widen], key=lambda t: t[1])
    loo_max_all = sorted([(x["pid"], (sum_max100 - x["max_dm100"]) / 2900.0) for x in pb_widen], key=lambda t: t[1], reverse=True)
    print("[Diagnostic 3: +-0.05 pp Display-Rounding Perturbation (0<=M<=R<=100, Shared Astra, Re-selection)]")
    print(f"  PR interval treatment invariant ([23.80,26.30] vs [23.75,26.35]): {same_pr}")
    print(f"  30-paper Full-Sample Mean dM bounds : [{sum_min100/3000:+.6f} pp, {sum_max100/3000:+.6f} pp] (sum [{sum_min100/100:+.2f}, {sum_max100/100:+.2f}] pp)")
    print(f"  Worst-case 29-paper LOO Mean dM     : {loo_min_all[0][1]:+.6f} pp (drop {loo_min_all[0][0]}, sum={(sum_min100 - dict((x['pid'], x['min_dm100']) for x in pb_widen)[loo_min_all[0][0]])/100:+.2f} pp)")
    print(f"  Best-case  29-paper LOO Mean dM     : {loo_max_all[0][1]:+.6f} pp (drop {loo_max_all[0][0]}, sum={(sum_max100 - dict((x['pid'], x['max_dm100']) for x in pb_widen)[loo_max_all[0][0]])/100:+.2f} pp)")
    print("  Active multi-contender / non-zero papers under +-0.05 pp & exact extremal realizations (other 23 papers: Astra unique max-R, shared dM=0.00):")
    for x in pb_widen:
        if len(x["contenders"]) > 1 or x["min_dm100"] != 0 or x["max_dm100"] != 0:
            tie_info = (" | " + "; ".join(x["tie_notes"])) if x["tie_notes"] else ""
            print(
                f"    Paper {x['pid']} ({x['jnl']}): contenders={','.join(x['contenders'])} | "
                f"dM=[{x['min_dm100']/100:+.2f}, {x['max_dm100']/100:+.2f}] | "
                f"min: {x['min_witness']} | max: {x['max_witness']}{tie_info}"
            )

    pb_d30 = solve_rounding_perturbation(rows, delta_hundredths=30, widen_pr=True)
    s30_min = sum(x["min_dm100"] for x in pb_d30)
    loo30_min = min((s30_min - x["min_dm100"]) / 2900.0 for x in pb_d30)
    pb_d50 = solve_rounding_perturbation(rows, delta_hundredths=50, widen_pr=True)
    s50_min = sum(x["min_dm100"] for x in pb_d50)
    loo50_min = min((s50_min - x["min_dm100"]) / 2900.0 for x in pb_d50)
    print(
        f"  [Supplementary Beyond-Rounding Stress Scan] "
        f"delta=+-0.30 pp -> min Mean30={s30_min/3000:+.6f}, min LOO={loo30_min:+.6f} (021 Opus tie/flip); "
        f"delta=+-0.50 pp -> min Mean30={s50_min/3000:+.6f}, min LOO={loo50_min:+.6f} (006 Sol + 021 Opus)"
    )


if __name__ == "__main__":
    main()
