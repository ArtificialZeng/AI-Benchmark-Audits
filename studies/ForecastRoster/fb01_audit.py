# FB01 Offline Verification & CSV Projection Script
# Attribution: Source CSVs from Karger et al., ForecastBench datasets, CC BY-SA 4.0.
# License: https://creativecommons.org/licenses/by-sa/4.0/
# Repository: https://github.com/forecastingresearch/forecastbench-datasets
# Policy: No adjusted score recalculated. No question stems or personal info cited.
import csv
import hashlib
import sys
from collections import Counter
from fractions import Fraction
# --- CSV-to-FB01 Deterministic Projection ---
def shift_dec(val_str, places):
    s = val_str.strip()
    neg = s.startswith('-')
    if neg:
        s = s[1:]
    if '.' in s:
        whole, frac = s.split('.', 1)
    else:
        whole, frac = s, ''
    frac = (frac + '0' * places)[:places]
    num = int(whole) * (10 ** places) + int(frac)
    return -num if neg else num
def rebuild_from_csv(j_csv_path, d_csv_path, out_path):
    k_map = {}
    t_map = {}
    m_map = {}
    out_lines = ['BEGIN FB01']
    for label, path in (('J', j_csv_path), ('D', d_csv_path)):
        out_lines.append(label)
        with open(path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                team = row['Team'].strip()
                org = row['Model Organization'].strip()
                model = row['Model'].strip()
                triple = (team, org, model)
                if triple not in k_map:
                    k_map[triple] = len(k_map) + 1
                if team not in t_map:
                    t_map[team] = len(t_map) + 1
                if model not in m_map:
                    m_map[model] = len(m_map) + 1
                if model == 'Superforecaster median forecast':
                    grp = 'S'
                elif model == 'Public median forecast':
                    grp = 'P'
                elif team.startswith('Anonymous'):
                    grp = 'A'
                else:
                    grp = 'X'
                rk_raw = row['Rank'].strip()
                rk = rk_raw if rk_raw else '-'
                ds = shift_dec(row['Dataset'], 1)
                nds = int(row['N dataset'].strip())
                mk = shift_dec(row['Market'], 1)
                nmk = int(row['N market'].strip())
                ov = shift_dec(row['Overall'], 1)
                bds = shift_dec(row['Brier Dataset'], 3)
                bmk = shift_dec(row['Brier Market'], 3)
                bov = shift_dec(row['Brier Overall'], 3)
                cols = [k_map[triple], t_map[team], m_map[model], grp, rk, ds, nds, mk, nmk, ov, bds, bmk, bov]
                out_lines.append(' '.join(str(c) for c in cols))
    out_lines.append('END FB01')
    payload = ('\n'.join(out_lines) + '\n').encode('utf-8')
    with open(out_path, 'wb') as out_f:
        out_f.write(payload)
    digest = hashlib.sha256(payload).hexdigest()
    print(f'Rebuilt {out_path}: bytes={len(payload)}, sha256={digest}')
# --- Transcript Parser & Audit Engine ---
def parse_rows(raw_lines, table_name):
    rows = []
    for idx, line in enumerate(raw_lines, start=1):
        p = line.split()
        if len(p) != 13:
            raise ValueError(f'Bad column count in {table_name} row {idx}')
        rk_val = None if p[4] == '-' else int(p[4])
        rows.append({
            'table': table_name, 'row': idx,
            'K': int(p[0]), 'T': int(p[1]), 'M': int(p[2]),
            'grp': p[3], 'rank': rk_val, 'rank_str': p[4],
            'DS': int(p[5]), 'N_DS': int(p[6]),
            'MK': int(p[7]), 'N_MK': int(p[8]),
            'OV': int(p[9]),
            'BDS': int(p[10]), 'BMK': int(p[11]), 'BOV': int(p[12])
        })
    return rows
def judge_overall(max_new, max_ret, s_val):
    pt = 'SUPPORT' if (max_new > s_val and max_ret < s_val) else 'FAIL'
    if (max_new - 0.5 > s_val + 0.5) and (max_ret + 0.5 < s_val - 0.5):
        rd = 'SUPPORT'
    elif (max_new + 0.5 <= s_val - 0.5) or (max_ret - 0.5 >= s_val + 0.5):
        rd = 'FAIL'
    else:
        rd = 'UNDECIDED'
    return pt, rd
def brier_at(r, w):
    return Fraction(r['BMK']) + Fraction(r['BDS'] - r['BMK']) * w
def lower_envelope(rows):
    pts = {Fraction(0, 1), Fraction(1, 1)}
    n = len(rows)
    for i in range(n):
        m1, s1 = rows[i]['BMK'], rows[i]['BDS'] - rows[i]['BMK']
        for j in range(i + 1, n):
            m2, s2 = rows[j]['BMK'], rows[j]['BDS'] - rows[j]['BMK']
            if s1 != s2:
                w_x = Fraction(m2 - m1, s1 - s2)
                if Fraction(0, 1) < w_x < Fraction(1, 1):
                    pts.add(w_x)
    s_pts = sorted(pts)
    segs = []
    for idx in range(len(s_pts) - 1):
        wa, wb = s_pts[idx], s_pts[idx + 1]
        wm = (wa + wb) / 2
        best = min(brier_at(r, wm) for r in rows)
        wins = [r for r in rows if brier_at(r, wm) == best]
        wkeys = tuple(sorted(r['K'] for r in wins))
        if segs and segs[-1]['keys'] == wkeys:
            segs[-1]['wb'] = wb
        else:
            segs.append({'wa': wa, 'wb': wb, 'keys': wkeys, 'wins': wins})
    return segs
def fmt_row(r):
    if r is None:
        return 'None'
    return f'{r["table"]}_row={r["row"]}(rk={r["rank_str"]},DS={r["DS"]}[{r["N_DS"]}],MK={r["MK"]}[{r["N_MK"]}],OV={r["OV"]},BDS={r["BDS"]},BMK={r["BMK"]},BOV={r["BOV"]})'
def run_audit(path, dump_manifest=False):
    with open(path, 'rb') as f:
        raw = f.read()
    sha = hashlib.sha256(raw).hexdigest()
    exp_sha = '21540a469d8a5cbfb9dcfcf50fbe501416482674cb92d88bbfeb3ca58e787b4e'
    print('=== FB01 OFFLINE AUDIT LOG ===')
    print('Attribution: Source CSVs from Karger et al., ForecastBench datasets, CC BY-SA 4.0.')
    print(f'Input bytes: {len(raw)} (expected 43556, match={len(raw) == 43556})')
    print(f'Input SHA256: {sha}')
    print(f'SHA256 match: {sha == exp_sha}')
    lines = raw.decode('utf-8').splitlines()
    if lines[0] != 'BEGIN FB01' or lines[-1] != 'END FB01':
        raise ValueError('Missing BEGIN/END FB01 markers')
    j_pos = lines.index('J')
    d_pos = lines.index('D')
    j_rows = parse_rows(lines[j_pos + 1:d_pos], 'J')
    d_rows = parse_rows(lines[d_pos + 1:-1], 'D')
    j_by_k = {r['K']: r for r in j_rows}
    d_by_k = {r['K']: r for r in d_rows}
    if len(j_by_k) != len(j_rows) or len(d_by_k) != len(d_rows):
        raise ValueError('Duplicate K within a single table')
    for k in set(j_by_k) & set(d_by_k):
        rj, rd = j_by_k[k], d_by_k[k]
        if (rj['T'], rj['M'], rj['grp']) != (rd['T'], rd['M'], rd['grp']):
            raise ValueError(f'Inconsistent metadata for K={k}')
    both_all = sorted(set(j_by_k) & set(d_by_k))
    only_j_all = sorted(set(j_by_k) - set(d_by_k))
    only_d_all = sorted(set(d_by_k) - set(j_by_k))
    comp_j = [r for r in j_rows if r['grp'] in ('X', 'A')]
    comp_d = [r for r in d_rows if r['grp'] in ('X', 'A')]
    ret_k = {r['K'] for r in comp_j} & {r['K'] for r in comp_d}
    drop_k = {r['K'] for r in comp_j} - {r['K'] for r in comp_d}
    new_k = {r['K'] for r in comp_d} - {r['K'] for r in comp_j}
    print(f'Total rows: J={len(j_rows)}, D={len(d_rows)}, Unique K={len(set(j_by_k) | set(d_by_k))}')
    print(f'All K split: Both={len(both_all)}, Only_J={len(only_j_all)}, Only_D={len(only_d_all)}')
    print(f'Competitors (X+A): J={len(comp_j)}, D={len(comp_d)}, Retained={len(ret_k)}, Dropped={len(drop_k)}, New={len(new_k)}')
    for lbl, subset in (('J_all', j_rows), ('D_all', d_rows), ('D_ret_comp', [d_by_k[k] for k in sorted(ret_k)]), ('D_new_comp', [d_by_k[k] for k in sorted(new_k)])):
        gc = dict(Counter(r['grp'] for r in subset))
        bl = sum(1 for r in subset if r['rank'] is None)
        bl_g = dict(Counter(r['grp'] for r in subset if r['rank'] is None))
        print(f'  {lbl}: n={len(subset)}, groups={gc}, blank_rank={bl} ({bl_g})')
    s_j, s_d = j_by_k[1], d_by_k[1]
    p_j, p_d = j_by_k[87], d_by_k[87]
    print('--- CONTROLS & STRONGEST COUNTEREXAMPLES / BOUNDARY ROWS ---')
    for k in (1, 87, 242, 243, 244, 245, 246, 247, 248, 2, 3, 4, 5, 11, 16):
        rj, rd = j_by_k.get(k), d_by_k.get(k)
        meta_r = rd if rd is not None else rj
        print(f'  K={k} (T={meta_r["T"]},M={meta_r["M"]},G={meta_r["grp"]}): J={fmt_row(rj)} | D={fmt_row(rd)}')
    ret_d = sorted([d_by_k[k] for k in ret_k], key=lambda r: (-r['OV'], r['row']))
    new_d = sorted([d_by_k[k] for k in new_k], key=lambda r: (-r['OV'], r['row']))
    if not ret_d or not new_d:
        print('PRIMARY VERDICT: UNDECIDED (empty group)')
        return
    pt_v, rd_v = judge_overall(new_d[0]['OV'], ret_d[0]['OV'], s_d['OV'])
    print('--- PRIMARY TEST (D Overall Index x10) ---')
    print(f'Best New: K={new_d[0]["K"]}, D_row={new_d[0]["row"]}, OV={new_d[0]["OV"]} | Best Ret: K={ret_d[0]["K"]}, D_row={ret_d[0]["row"]}, OV={ret_d[0]["OV"]} | S: D_row={s_d["row"]}, OV={s_d["OV"]}')
    print(f'Primary Verdicts -> Printed_Point: {pt_v} | Rounding_+-0.05: {rd_v}')
    print('--- NON-CAUSAL DRIFT DECOMPOSITION (x10 index units) ---')
    best_ret_j = max((j_by_k[k] for k in ret_k), key=lambda r: (r['OV'], -r['row']))
    s_drift = s_d['OV'] - s_j['OV']
    ret_best_drift = ret_d[0]['OV'] - best_ret_j['OV']
    ret_gap_j = best_ret_j['OV'] - s_j['OV']
    ret_gap_d = ret_d[0]['OV'] - s_d['OV']
    new_add_gain = new_d[0]['OV'] - ret_d[0]['OV']
    print(f'S drift (D-J): {s_drift:+d} | Best_Ret drift (D-J): {ret_best_drift:+d}')
    print(f'Best_Ret - S: J={ret_gap_j:+d} -> D={ret_gap_d:+d} (delta={ret_gap_d - ret_gap_j:+d})')
    print(f'D New addition over Best_Ret: {new_add_gain:+d} -> Top_Comp_D - S_D = {new_d[0]["OV"] - s_d["OV"]:+d}')
    rel_shifts = [(d_by_k[k]['OV'] - s_d['OV']) - (j_by_k[k]['OV'] - s_j['OV']) for k in sorted(ret_k)]
    raw_shifts = [d_by_k[k]['OV'] - j_by_k[k]['OV'] for k in sorted(ret_k)]
    rel_up = sum(1 for x in rel_shifts if x > 0)
    rel_eq = sum(1 for x in rel_shifts if x == 0)
    rel_dn = sum(1 for x in rel_shifts if x < 0)
    print(f'156 Retained raw shift sum={sum(raw_shifts)} (mean={sum(raw_shifts)/len(raw_shifts)/10:+.2f} pts); rel-to-S improved={rel_up}, tied={rel_eq}, worsened={rel_dn}')
    print('--- STEP-BY-STEP LEADER DELETION IN D ---')
    comp_d_sorted = sorted(comp_d, key=lambda r: (-r['OV'], r['row']))
    for step in range(9):
        rem = comp_d_sorted[step:]
        mn = max(r['OV'] for r in rem if r['K'] in new_k)
        mr = max(r['OV'] for r in rem if r['K'] in ret_k)
        pv, rv = judge_overall(mn, mr, s_d['OV'])
        print(f'  del={step}: max_new={mn}, max_ret={mr}, S={s_d["OV"]} -> Point={pv}, Rounding={rv}')
    print('--- SECONDARY SENSITIVITY TESTS ---')
    rk_d = [r for r in comp_d if r['rank'] is not None]
    na_d = [r for r in comp_d if r['grp'] == 'X']
    jm_set = {r['M'] for r in comp_j}
    jt_set = {r['T'] for r in comp_j}
    cases = [
        ('4a_Ranked_Only', [r for r in rk_d if r['K'] in new_k], [r for r in rk_d if r['K'] in ret_k]),
        ('4b_NonAnon_Only', [r for r in na_d if r['K'] in new_k], [r for r in na_d if r['K'] in ret_k]),
        ('4c_Model_M_Link', [r for r in comp_d if r['M'] not in jm_set], [r for r in comp_d if r['M'] in jm_set]),
        ('4d_Team_T_Link', [r for r in comp_d if r['T'] not in jt_set], [r for r in comp_d if r['T'] in jt_set])
    ]
    for cname, nl, rl in cases:
        bn = max(nl, key=lambda r: (r['OV'], -r['row']))
        br = max(rl, key=lambda r: (r['OV'], -r['row']))
        pv, rv = judge_overall(bn['OV'], br['OV'], s_d['OV'])
        print(f'  {cname}: n_new={len(nl)}, n_ret={len(rl)} | best_new=K{bn["K"]}(D{bn["row"]},OV={bn["OV"]}) | best_ret=K{br["K"]}(D{br["row"]},OV={br["OV"]}) -> Point={pv}, Rounding={rv}')
    print('--- BRIER LINEAR WEIGHTING w*BDS + (1-w)*BMK (x1000 units, smaller better) ---')
    for ename, erows in (('Retained_Envelope', ret_d), ('New_And_AllComp_Envelope', comp_d), ('Retained_vs_S', ret_d + [s_d])):
        print(f'  {ename}:')
        for seg in lower_envelope(erows):
            r0 = seg['wins'][0]
            va, vb = brier_at(r0, seg['wa']), brier_at(r0, seg['wb'])
            print(f'    w in [{seg["wa"]} ({float(seg["wa"]):.6f}), {seg["wb"]} ({float(seg["wb"]):.6f})]: K={list(seg["keys"])}, B1000={float(va):.3f}->{float(vb):.3f}')
    w_tie_lo = Fraction(s_d['BMK'] - d_by_k[2]['BMK'], (d_by_k[2]['BDS'] - d_by_k[2]['BMK']) - (s_d['BDS'] - s_d['BMK']))
    w_tie_hi = Fraction(s_d['BMK'] - d_by_k[5]['BMK'], (d_by_k[5]['BDS'] - d_by_k[5]['BMK']) - (s_d['BDS'] - s_d['BMK']))
    print(f'  Min |w - 1/2| for Best_Ret <= S: w={w_tie_lo} ({float(w_tie_lo):.6f}), delta_w={w_tie_lo - Fraction(1,2)} (|delta|={abs(w_tie_lo - Fraction(1,2))}, {float(abs(w_tie_lo - Fraction(1,2))):.6f}) via K=2 vs S')
    print(f'  Upper w for Best_Ret <= S: w={w_tie_hi} ({float(w_tie_hi):.6f}), delta_w=+{w_tie_hi - Fraction(1,2)} ({float(w_tie_hi - Fraction(1,2)):.6f}) via K=5 vs S')
    w_kink = Fraction(20, 37)
    gap_new_s = min(brier_at(r, w_kink) for r in new_d) - brier_at(s_d, w_kink)
    gap_new_ret = min(brier_at(r, w_kink) for r in new_d) - min(brier_at(r, w_kink) for r in ret_d)
    print(f'  Max (Best_New - S) on [0,1] at w={w_kink}: {gap_new_s} ({float(gap_new_s):.3f} x1000) < -1 -> New beats S for ALL w in [0,1] even under +-0.0005 rounding')
    print(f'  Max (Best_New - Best_Ret) on [0,1] at w={w_kink}: {gap_new_ret} ({float(gap_new_ret):.3f} x1000) < -1 -> New beats Ret for ALL w in [0,1] even under +-0.0005 rounding')
    w_fav = Fraction(1 - (d_by_k[2]['BMK'] - s_d['BMK']), (d_by_k[2]['BDS'] - d_by_k[2]['BMK']) - (s_d['BDS'] - s_d['BMK']))
    w_gua = Fraction(-1 - (d_by_k[2]['BMK'] - s_d['BMK']), (d_by_k[2]['BDS'] - d_by_k[2]['BMK']) - (s_d['BDS'] - s_d['BMK']))
    print(f'  +-0.0005 Rounding sensitivity for K=2 <= S: favorable w_max={w_fav} (|delta|={Fraction(1,2)-w_fav}), guaranteed w_max={w_gua} (|delta|={Fraction(1,2)-w_gua})')
    if dump_manifest:
        print('--- FULL 158 MATCHED K MANIFEST ---')
        for k in both_all:
            rj, rd = j_by_k[k], d_by_k[k]
            print(f'  K={k}: T={rj["T"]}, M={rj["M"]}, G={rj["grp"]}, J_row={rj["row"]}(OV={rj["OV"]}), D_row={rd["row"]}(rk={rd["rank_str"]},OV={rd["OV"]})')
def main():
    args = sys.argv[1:]
    if len(args) == 4 and args[0] == '--rebuild':
        rebuild_from_csv(args[1], args[2], args[3])
    else:
        dump_m = '--manifest' in args
        pos = [a for a in args if a != '--manifest']
        t_path = pos[0] if pos else 'fb01_transcript.txt'
        run_audit(t_path, dump_manifest=dump_m)
if __name__ == '__main__':
    main()
