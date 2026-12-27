import itertools
import random
from decimal import Decimal
from fractions import Fraction

RESULTS_SHA256 = "759dfa61adfe4634dd55d1a2cfe201750131e0e0cdfc6be0b60736fae72e6e7f"
SONNET_SHA256 = "6f4350fca18f341b1d328cb9e76f5d3a12849df72b206205a17d2ce207c906c8"
GPT_SHA256 = "e314b236fca9f9c59ccca2a76ba026aac4f738b354b46aeb1b71e816264ba885"

RESULTS_LINES = [
    "name\tmax\txhigh\thigh\tmedium\tlow\tprovider-adapter-max\tprovider-adapter-xhigh\tprovider-adapter-high\tprovider-adapter-medium\tprovider-adapter-low",
    "scores\t0.8141677989549532\t0.8656391176999826\t0.808102745242983\t0.7931214766519133\t0.7663845048006752\t1\t1\t0.9868677256999056\t0.9780935924972666\t0.9913124749851829",
    "AR25\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "BP35\t0.6222222222222222\t0.6222222222222222\t0.5438772368700636\t0.5451745386790942\t0.49313726107960515\t1\t1\t1\t1\t0.9557946210724836",
    "CD82\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "CN04\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "DC22\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "FT09\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "G50T\t0.5357142857142857\t0.5357142857142857\t0.49467930029154517\t0.4186852283722809\t0.4510464660327419\t1\t1\t1\t1\t1",
    "KA59\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "LF52\t0.3699453294372702\t0.18181818181818182\t0.2732651529854034\t0.10909090909090909\t0.3029170603568875\t1\t1\t1\t1\t1",
    "LP85\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "LS20\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "M0R0\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "R11L\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "RE86\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "S5I5\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "SB26\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "SC25\t1\t1\t1\t1\t0.9904902789518175\t1\t1\t1\t1\t1",
    "SK48\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "SP80\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "SU15\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "TN36\t1\t0.9783992708614637\t1\t1\t1\t1\t1\t1\t1\t1",
    "TR87\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "TU93\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "VC33\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "WA30\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
]

SONNET_LINES = [
    "name\tmax\txhigh\thigh\tmedium\tlow\tprovider-adapter-max\tprovider-adapter-xhigh\tprovider-adapter-high\tprovider-adapter-medium\tprovider-adapter-low",
    "scores\t0.63725041489134\t0.7069722289548804\t0.6386837119459974\t0.43749307959303635\t0.2120214358296489\t0.9071781099180104\t0.927572990427837\t0.8588627972375655\t0.8259545985112664\t0.6147042942635684",
    "AR25\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "BP35\t0.4666666666666666\t0.46353805878179266\t0.3262038762141907\t0.13333333333333333\t0.029271624651215303\t0.8\t1\t0.33333333333333326\t0.5888401292147019\t0.7551186653650304",
    "CD82\t1\t1\t1\t0.9207992861839016\t0.9807839433293979\t1\t1\t1\t1\t1",
    "CN04\t1\t1\t0.8591482570633944\t1\t0.7703834190132933\t1\t1\t1\t1\t0.7142857142857143",
    "DC22\t1\t1\t1\t0.4761904761904761\t0.4761904761904761\t1\t1\t1\t1\t0.7394697303563771",
    "FT09\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "G50T\t0.10714285714285714\t0.002732328784841234\t0\t0\t0\t1\t1\t1\t0.8886530954400168\t0.49233074503358176",
    "KA59\t1\t1\t1\t0.31496998791959707\t0.2925204641022533\t1\t1\t1\t1\t0.75",
    "LF52\t0.18181818181818182\t0.18181818181818182\t0.07356302937539044\t0.1078061607813674\t0.022661294683900275\t0.509090909090909\t1\t0.904407007631254\t0.2727272727272727\t0.28322921454773303",
    "LP85\t1\t1\t1\t1\t1\t1\t1\t1\t1\t0.41666666666666674",
    "LS20\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "M0R0\t1\t1\t1\t1\t0.6771090093088812\t1\t1\t1\t1\t1",
    "R11L\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "RE86\t0.7777777777777779\t1\t1\t0.9196209544021723\t0.7777777777777779\t1\t1\t1\t1\t1",
    "S5I5\t1\t1\t1\t1\t0.9894611712936567\t1\t1\t1\t1\t1",
    "SB26\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "SC25\t1\t0.8554017326312213\t0.8849997457153029\t0.7142857142857143\t0.2857142857142857\t1\t1\t1\t1\t0.4761904761904761",
    "SK48\t1\t1\t1\t1\t0.9803140978816655\t1\t1\t1\t1\t1",
    "SP80\t1\t1\t1\t0.9152562547210841\t0.9357142857142857\t1\t0.9369740139823242\t1\t1\t1",
    "SU15\t1\t1\t1\t0.2222222222222222\t0.41112103933383787\t1\t1\t1\t1\t0.9802530354045504",
    "TN36\t1\t1\t1\t1\t0.7401564344746164\t1\t1\t1\t1\t1",
    "TR87\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "TU93\t0.8\t1\t0.5861245957834541\t0.5082594721921374\t0.09528820581730635\t1\t1\t1\t1\t0.765408671703958",
    "VC33\t1\t1\t1\t1\t0.7728387525300916\t1\t1\t1\t1\t0.21428571428571427",
    "WA30\t0.8\t1\t1\t0.990295918367347\t0.5859286437522386\t1\t1\t1\t0.9776666666666667\t0.9743625792277973",
]

GPT_LINES = [
    "name\tastra-max\tastra-xhigh\tastra-high\tastra-medium\tastra-low\tastra-provider-adapter-max\tastra-provider-adapter-xhigh\tastra-provider-adapter-high\tastra-provider-adapter-medium\tastra-provider-adapter-low\tsol-max\tsol-xhigh\tsol-high\tsol-medium\tsol-low\tsol-provider-adapter-max\tsol-provider-adapter-xhigh\tsol-provider-adapter-high\tsol-provider-adapter-medium\tsol-provider-adapter-low",
    "scores\t0.7030613806710849\t0.5651331665739736\t0.5799685677649193\t0.4400424706195825\t0.38734558170278127\t0.9980414425292128\t1\t0.9979754933183766\t0.9779171387477072\t0.9509489790948221\t0.5492668909755776\t0.40122897675400504\t0.31106769205634743\t0.22051606320371117\t0.08167696285954355\t0.9820880465421105\t0.973711845954669\t0.9006104570787179\t0.8475988070307785\t0.5441425541900783",
    "AR25\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "BP35\t0.022222222222222223\t0.022222222222222223\t0.022222222222222223\t0.022222222222222223\t0.0125\t1\t1\t0.97872531928683\t0.33333333333333326\t0.5285971173128986",
    "CD82\t1\t0.7418393349075165\t0.7437254156773676\t0.7999892560736381\t0.7911318286958645\t1\t1\t1\t1\t1",
    "CN04\t1\t1\t1\t1\t0.7434146798231669\t1\t1\t1\t1\t1",
    "DC22\t0.9523162089593932\t0.4761904761904761\t0.4761904761904761\t0.4761904761904761\t0.4761904761904761\t1\t1\t1\t1\t1",
    "FT09\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "G50T\t0.004408849003443598\t0\t0\t0\t0\t1\t1\t1\t1\t0.9183649857464689",
    "KA59\t0.75\t0.5934632977800902\t0.75\t0.7445617405880357\t0.6780424768197143\t1\t1\t1\t1\t1",
    "LF52\t0.09734900966081311\t0.10909090909090909\t0.10909090909090909\t0.10909090909090909\t0.07866458596188326\t1\t1\t1\t1\t0.9416362407548644",
    "LP85\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "LS20\t1\t1\t1\t1\t0.13936877546401086\t1\t1\t1\t1\t0.9788212815990593",
    "M0R0\t0.21179830467827623\t0.24444529816937596\t0.2857142857142857\t0.14285714285714285\t0.14285714285714285\t1\t1\t1\t1\t1",
    "R11L\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "RE86\t0.7777777777777779\t0.5833333333333334\t0.6797139662099664\t0.5833333333333334\t0.5833333333333334\t1\t1\t1\t1\t1",
    "S5I5\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "SB26\t1\t1\t1\t1\t1\t1\t1\t1\t1\t1",
    "SC25\t0.4761904761904761\t0.7142857142857143\t0.6518754386037429\t0.7142857142857143\t0.7113330218590701\t1\t1\t1\t1\t1",
    "SK48\t1\t0.9442353762383007\t0.21537069807244152\t0.21037712805264114\t0.16666666666666663\t1\t1\t1\t1\t1",
    "SP80\t1\t1\t1\t1\t0.7079145925299771\t1\t1\t1\t1\t1",
    "SU15\t0.4601526838337091\t0.7015832874405455\t0.5634985666630552\t0.2222222222222222\t0.167026626855163\t1\t1\t1\t1\t1",
    "TN36\t0.8808253561144906\t0.75\t0.75\t0.5373043334981051\t0.2523182214729279\t1\t1\t1\t1\t1",
    "TR87\t1\t1\t1\t1\t0.6022696052425196\t1\t1\t1\t1\t1",
    "TU93\t0.04626803166675742\t0.06666666666666667\t0.06666666666666667\t0.06666666666666667\t0.06666666666666667\t1\t1\t1\t1\t0.8292235920644149",
    "VC33\t1\t0.9104843370964757\t0.8345232191906494\t0.35714285714285715\t0.35714285714285715\t1\t1\t1\t1\t1",
    "WA30\t0.4666666666666666\t0.4666666666666666\t0.4666666666666666\t0.4666666666666666\t0.4666666666666666\t1\t1\t1\t1\t0.4666666666666666",
]

SCALE = 10 ** 20
TOL = Fraction(1, 10 ** 8)


def dec_to_int(s):
    d = Decimal(s)
    scaled = d * Decimal(SCALE)
    iv = int(scaled)
    assert Decimal(iv) == scaled
    return iv


def parse_extract(lines):
    rows = [line.split("\t") for line in lines]
    header = rows[0]
    assert header[0] == "name"
    variants = header[1:]
    scores_row = rows[1]
    assert scores_row[0] == "scores"
    assert len(scores_row) == len(header)
    scores = {variants[i]: Fraction(Decimal(scores_row[i + 1])) for i in range(len(variants))}
    scores_int = {variants[i]: dec_to_int(scores_row[i + 1]) for i in range(len(variants))}
    task_rows = rows[2:]
    envs = []
    present_counts = set()
    for r in task_rows:
        envs.append(r[0])
        present_counts.add(len(r) - 1)
    assert len(present_counts) == 1
    n_pop = next(iter(present_counts))
    populated_variants = variants[:n_pop]
    missing_variants = variants[n_pop:]
    tasks_frac = {v: {} for v in populated_variants}
    tasks_int = {v: {} for v in populated_variants}
    for r in task_rows:
        env = r[0]
        for i in range(n_pop):
            v = populated_variants[i]
            tasks_frac[v][env] = Fraction(Decimal(r[i + 1]))
            tasks_int[v][env] = dec_to_int(r[i + 1])
    return {
        "variants": variants,
        "populated": populated_variants,
        "missing": missing_variants,
        "scores": scores,
        "scores_int": scores_int,
        "envs": envs,
        "tasks_frac": tasks_frac,
        "tasks_int": tasks_int,
    }


def frac_gt(a_num, a_den, b_num, b_den):
    assert a_den > 0 and b_den > 0
    return a_num * b_den > b_num * a_den


def fast_max_min_3model(op_vec, op_tot, so_vec, so_tot, as_vec, as_tot):
    nz_union = [i for i in range(25) if op_vec[i] != 0 or so_vec[i] != 0]
    nz_set = set(nz_union)
    outside = sorted([i for i in range(25) if i not in nz_set], key=lambda idx: as_vec[idx], reverse=True)
    outside_prefix = [0]
    for idx in outside:
        outside_prefix.append(outside_prefix[-1] + as_vec[idx])
    best_num = -10 ** 30
    best_den = 1
    max_r = min(6, len(nz_union))
    for r in range(max_r + 1):
        rem = 6 - r
        if rem > len(outside):
            continue
        as_extra = outside_prefix[rem]
        for comb_a in itertools.combinations(nz_union, r):
            op_s = sum(op_vec[i] for i in comb_a)
            so_s = sum(so_vec[i] for i in comb_a)
            as_s = sum(as_vec[i] for i in comb_a) + as_extra
            m_num, m_den = op_s, op_tot
            if frac_gt(m_num, m_den, so_s, so_tot):
                m_num, m_den = so_s, so_tot
            if frac_gt(m_num, m_den, as_s, as_tot):
                m_num, m_den = as_s, as_tot
            if frac_gt(m_num, m_den, best_num, best_den):
                best_num, best_den = m_num, m_den
    return Fraction(best_num, best_den)


def main():
    op = parse_extract(RESULTS_LINES)
    so = parse_extract(SONNET_LINES)
    gp = parse_extract(GPT_LINES)

    print("AX01 VERIFICATION TRANSCRIPT")
    print("Source SHA256 digests recorded:")
    print("  results (Opus 5.6):   " + RESULTS_SHA256)
    print("  sonnet  (Sonnet 5.6): " + SONNET_SHA256)
    print("  gpt     (GPT-6.2):    " + GPT_SHA256)

    envs = op["envs"]
    aligned = (op["envs"] == so["envs"] == gp["envs"]) and (len(envs) == 25)
    print("\n[1] ADMISSIBILITY GATE CHECKS")
    print(f"  25-environment alignment across 3 extracts: {aligned} (count={len(envs)})")
    assert aligned

    missing_total = len(op["missing"]) + len(so["missing"]) + len(gp["missing"])
    msg_pop = (
        f"  Populated variant columns: results={len(op['populated'])}/{len(op['variants'])}, "
        f"sonnet={len(so['populated'])}/{len(so['variants'])}, "
        f"gpt={len(gp['populated'])}/{len(gp['variants'])}"
    )
    print(msg_pop)
    print("  Missing per-environment columns in gpt: " + ", ".join(gp["missing"]))

    pass_1e8 = 0
    fail_1e8 = 0
    print("\n  Reconciliation of 25-environment arithmetic mean vs official scores.v3 (tolerance 1e-8):")
    for tag, tbl in [("results", op), ("sonnet", so), ("gpt", gp)]:
        for v in tbl["populated"]:
            mean_val = sum(tbl["tasks_frac"][v][e] for e in envs) / Fraction(25, 1)
            off_val = tbl["scores"][v]
            diff = abs(mean_val - off_val)
            ok = diff <= TOL
            if ok:
                pass_1e8 += 1
            else:
                fail_1e8 += 1
            print(
                f"    {tag:7s}:{v:29s} official={float(off_val):.12f} "
                f"mean25={float(mean_val):.12f} abs_diff={float(diff):.12f} pass={ok}"
            )
    print(f"  Summary across 30 populated columns: pass_1e-8={pass_1e8}/30, fail_1e-8={fail_1e8}/30")

    verdict = "UNRESOLVED" if (missing_total > 0 or fail_1e8 > 0) else "PROCEED"
    print(
        f"  PRE-FROZEN GATE VERDICT: {verdict} "
        f"(missing_columns={missing_total}, score_mismatch_columns={fail_1e8}/30)"
    )

    print("\n[2] OFFICIAL SEMI-PRIVATE (scores.v3) VS PUBLIC-25 (tasks.v3) XHIGH NET GAINS")
    off_gains = {
        "Opus-5.6": op["scores"]["provider-adapter-xhigh"] - op["scores"]["xhigh"],
        "Sonnet-5.6": so["scores"]["provider-adapter-xhigh"] - so["scores"]["xhigh"],
        "GPT-6.2-Astra": gp["scores"]["astra-provider-adapter-xhigh"] - gp["scores"]["astra-xhigh"],
        "GPT-6.2-Sol": gp["scores"]["sol-provider-adapter-xhigh"] - gp["scores"]["sol-xhigh"],
    }
    for m_name, g_val in off_gains.items():
        print(f"  Official scores.v3 XHigh gain {m_name:14s}: {float(g_val):+.12f} (positive={g_val > 0})")

    op_d = [op["tasks_int"]["provider-adapter-xhigh"][e] - op["tasks_int"]["xhigh"][e] for e in envs]
    so_d = [so["tasks_int"]["provider-adapter-xhigh"][e] - so["tasks_int"]["xhigh"][e] for e in envs]
    as_d = [gp["tasks_int"]["astra-provider-adapter-xhigh"][e] - gp["tasks_int"]["astra-xhigh"][e] for e in envs]
    op_tot, so_tot, as_tot = sum(op_d), sum(so_d), sum(as_d)

    print("\n  Per-environment XHigh differences (provider-adapter-xhigh minus xhigh) on 25 Public Demo games:")
    for idx, e in enumerate(envs):
        print(
            f"    {e}: Opus={op_d[idx]/SCALE:+.12f}, Sonnet={so_d[idx]/SCALE:+.12f}, "
            f"Astra={as_d[idx]/SCALE:+.12f}, Sol=MISSING"
        )
    print(f"  25-env sum / mean Opus-5.6:      sum={op_tot/SCALE:+.12f}, mean={op_tot/(25*SCALE):+.12f}")
    print(f"  25-env sum / mean Sonnet-5.6:    sum={so_tot/SCALE:+.12f}, mean={so_tot/(25*SCALE):+.12f}")
    print(f"  25-env sum / mean GPT-6.2-Astra: sum={as_tot/SCALE:+.12f}, mean={as_tot/(25*SCALE):+.12f}")
    print("  25-env sum / mean GPT-6.2-Sol:   MISSING")

    print("\n[3] REGIME A (25-ENV SELF-DENOMINATOR) EXACT ENUMERATION ON 3 OBSERVED MODELS + 4-MODEL BOUNDS")
    models_tri = [("Opus-5.6", op_d, op_tot), ("Sonnet-5.6", so_d, so_tot), ("GPT-6.2-Astra", as_d, as_tot)]
    for m_label, vec, tot in models_tri:
        top6 = sorted(range(25), key=lambda i: vec[i], reverse=True)[:6]
        ub = Fraction(sum(vec[i] for i in top6), tot)
        tied_ub = sum(1 for c in itertools.combinations(range(25), 6) if Fraction(sum(vec[i] for i in c), tot) == ub)
        print(f"  Single-model k=6 upper bound {m_label:14s}: {float(ub):.12f} (tied_sets={tied_ub})")
    print("  Single-model k=6 upper bound GPT-6.2-Sol   : MISSING")

    best_3 = Fraction(-1, 1)
    best_3_sets = []
    for comb in itertools.combinations(range(25), 6):
        sh_op = Fraction(sum(op_d[i] for i in comb), op_tot)
        sh_so = Fraction(sum(so_d[i] for i in comb), so_tot)
        sh_as = Fraction(sum(as_d[i] for i in comb), as_tot)
        cur = min(sh_op, sh_so, sh_as)
        if cur > best_3:
            best_3 = cur
            best_3_sets = [comb]
        elif cur == best_3:
            best_3_sets.append(comb)

    assert best_3 == fast_max_min_3model(op_d, op_tot, so_d, so_tot, as_d, as_tot)
    opt_idx = best_3_sets[0]
    opt_names = tuple(envs[i] for i in opt_idx)
    print(f"  3-model exact max_S min_m (k=6): {float(best_3):.12f} (exact={best_3.numerator}/{best_3.denominator})")
    print(f"  Tied optimal k=6 subsets (count={len(best_3_sets)}): {opt_names}")
    for m_label, vec, tot in models_tri:
        sh = Fraction(sum(vec[i] for i in opt_idx), tot)
        rem_sum = sum(vec[i] for i in range(25) if i not in opt_idx)
        rem_mean = Fraction(rem_sum, 19 * SCALE)
        print(f"    {m_label:14s}: optimal_set_share={float(sh):.12f}, remaining_19_env_mean={float(rem_mean):+.12f}")
    print("    GPT-6.2-Sol   : optimal_set_share=MISSING, remaining_19_env_mean=MISSING")

    for k in range(1, 7):
        best_k = Fraction(-1, 1)
        best_k_set = None
        for c in itertools.combinations(range(25), k):
            val = min(
                Fraction(sum(op_d[i] for i in c), op_tot),
                Fraction(sum(so_d[i] for i in c), so_tot),
                Fraction(sum(as_d[i] for i in c), as_tot),
            )
            if val > best_k:
                best_k = val
                best_k_set = tuple(envs[i] for i in c)
        print(f"  Subset size k={k}: 3-model max_S min_m = {float(best_k):.12f} at {best_k_set}")
        if k == 4:
            assert best_k < Fraction(1, 2)
        if k == 5:
            assert best_k >= Fraction(1, 2)

    excl_3 = {"G50T", "LF52", "TN36"}
    sol_std_nn = [Fraction(1, 1) if envs[i] in excl_3 else Fraction(0, 1) for i in range(25)]
    sol_adp_nn = [Fraction(1, 1) if envs[i] in excl_3 else Fraction(1, 2) for i in range(25)]
    for i in range(25):
        assert Fraction(0, 1) <= sol_std_nn[i] <= Fraction(1, 1)
        assert Fraction(0, 1) <= sol_adp_nn[i] <= Fraction(1, 1)
    sol_nn_d = [sol_adp_nn[i] - sol_std_nn[i] for i in range(25)]
    sol_nn_tot = sum(sol_nn_d)
    assert sol_nn_tot > 0
    m4_nonneg_lb = max(
        min(
            Fraction(sum(op_d[i] for i in c), op_tot),
            Fraction(sum(so_d[i] for i in c), so_tot),
            Fraction(sum(as_d[i] for i in c), as_tot),
            sum(sol_nn_d[i] for i in c) / sol_nn_tot,
        )
        for c in itertools.combinations(range(25), 6)
    )

    excl_4 = {"BP35", "G50T", "LF52", "TN36"}
    sol_std_sg = [Fraction(1, 1) if envs[i] in excl_4 else Fraction(0, 1) for i in range(25)]
    sol_adp_sg = [Fraction(0, 1) if envs[i] in excl_4 else Fraction(195, 1000) for i in range(25)]
    for i in range(25):
        assert Fraction(0, 1) <= sol_std_sg[i] <= Fraction(1, 1)
        assert Fraction(0, 1) <= sol_adp_sg[i] <= Fraction(1, 1)
    sol_sg_d = [sol_adp_sg[i] - sol_std_sg[i] for i in range(25)]
    sol_sg_tot = sum(sol_sg_d)
    assert sol_sg_tot > 0
    m4_signed_lb = max(
        min(
            Fraction(sum(op_d[i] for i in c), op_tot),
            Fraction(sum(so_d[i] for i in c), so_tot),
            Fraction(sum(as_d[i] for i in c), as_tot),
            sum(sol_sg_d[i] for i in c) / sol_sg_tot,
        )
        for c in itertools.combinations(range(25), 6)
    )
    print(f"  4-model Regime A exact upper bound (with missing Sol):        {float(best_3):.12f}")
    print(f"  4-model Regime A non-negative Sol witness bound (exact=5/22): {float(m4_nonneg_lb):.12f} ({m4_nonneg_lb})")
    print(f"  4-model Regime A signed [0,1]^25 Sol witness bound (exact=0): {float(m4_signed_lb):.12f} ({m4_signed_lb})")

    print("\n[4] REGIME B (OFFICIAL scores.v3 GAIN DENOMINATOR) CONFLICT CHECK")
    off25_op = 25 * (op["scores_int"]["provider-adapter-xhigh"] - op["scores_int"]["xhigh"])
    off25_so = 25 * (so["scores_int"]["provider-adapter-xhigh"] - so["scores_int"]["xhigh"])
    off25_as = 25 * (gp["scores_int"]["astra-provider-adapter-xhigh"] - gp["scores_int"]["astra-xhigh"])
    for m_label, vec, den25 in [("Opus-5.6", op_d, off25_op), ("Sonnet-5.6", so_d, off25_so), ("GPT-6.2-Astra", as_d, off25_as)]:
        top6 = sorted(range(25), key=lambda i: vec[i], reverse=True)[:6]
        ub25 = Fraction(sum(vec[i] for i in top6), den25)
        ub55 = ub25 * Fraction(25, 55)
        print(f"  Single-model k=6 bound {m_label:14s}: B1(25*off)={float(ub25):.12f}, B2(55*off)={float(ub55):.12f}")
    best_off25 = Fraction(-1, 1)
    best_off25_sets = []
    for comb in itertools.combinations(range(25), 6):
        cur = min(
            Fraction(sum(op_d[i] for i in comb), off25_op),
            Fraction(sum(so_d[i] for i in comb), off25_so),
            Fraction(sum(as_d[i] for i in comb), off25_as),
        )
        if cur > best_off25:
            best_off25 = cur
            best_off25_sets = [tuple(envs[i] for i in comb)]
        elif cur == best_off25:
            best_off25_sets.append(tuple(envs[i] for i in comb))
    best_off55 = best_off25 * Fraction(25, 55)
    print(f"  Regime B1 (25 * official_gain): 3-model max_S min_m = {float(best_off25):.12f}, sets={best_off25_sets}")
    print(f"  Regime B2 (55 * official_gain): 3-model max_S min_m = {float(best_off55):.12f}")

    print("\n[5] CROSS-TIER TRANSFER OF XHIGH 3-MODEL OPTIMAL SET " + str(opt_names))
    for tier in ["max", "xhigh", "high", "medium", "low"]:
        t_op = [op["tasks_int"]["provider-adapter-" + tier][e] - op["tasks_int"][tier][e] for e in envs]
        t_so = [so["tasks_int"]["provider-adapter-" + tier][e] - so["tasks_int"][tier][e] for e in envs]
        t_as = [gp["tasks_int"]["astra-provider-adapter-" + tier][e] - gp["tasks_int"]["astra-" + tier][e] for e in envs]
        sh_op = Fraction(sum(t_op[i] for i in opt_idx), sum(t_op))
        sh_so = Fraction(sum(t_so[i] for i in opt_idx), sum(t_so))
        sh_as = Fraction(sum(t_as[i] for i in opt_idx), sum(t_as))
        m_sh = min(sh_op, sh_so, sh_as)
        negs_so = [envs[i] for i in range(25) if t_so[i] < 0]
        print(
            f"  Tier {tier:6s}: min3={float(m_sh):.12f} "
            f"(Opus={float(sh_op):.12f}, Sonnet={float(sh_so):.12f}, Astra={float(sh_as):.12f}, "
            f"Sonnet_neg_envs={negs_so})"
        )

    print("\n[6] LEAVE-ONE-PROVIDER-OUT BLIND CROSS-EVALUATION (XHIGH)")
    best_anth = Fraction(-1, 1)
    anth_sets = []
    for comb in itertools.combinations(range(25), 6):
        val = min(Fraction(sum(op_d[i] for i in comb), op_tot), Fraction(sum(so_d[i] for i in comb), so_tot))
        if val > best_anth:
            best_anth = val
            anth_sets = [comb]
        elif val == best_anth:
            anth_sets.append(comb)
    as_on_anth = sorted(
        [(Fraction(sum(as_d[i] for i in c), as_tot), tuple(envs[i] for i in c)) for c in anth_sets],
        key=lambda x: (x[0], x[1]),
    )
    n_below_half = sum(1 for v, _ in as_on_anth if v < Fraction(1, 2))
    print(
        f"  Anthropic->OpenAI(Astra): anth_opt={float(best_anth):.12f}, tied_sets={len(anth_sets)}, "
        f"below_50pct={n_below_half}/{len(anth_sets)}"
    )
    print(f"    worst={float(as_on_anth[0][0]):.12f} on {as_on_anth[0][1]}")
    print(f"    best ={float(as_on_anth[-1][0]):.12f} on {as_on_anth[-1][1]}")
    for val, s_names in as_on_anth:
        print(f"      tied_set {s_names}: Astra_share={float(val):.12f}")

    best_oai = Fraction(-1, 1)
    oai_sets = []
    for comb in itertools.combinations(range(25), 6):
        val = Fraction(sum(as_d[i] for i in comb), as_tot)
        if val > best_oai:
            best_oai = val
            oai_sets = [comb]
        elif val == best_oai:
            oai_sets.append(comb)
    anth_on_oai = sorted(
        [
            (
                min(Fraction(sum(op_d[i] for i in c), op_tot), Fraction(sum(so_d[i] for i in c), so_tot)),
                tuple(envs[i] for i in c),
            )
            for c in oai_sets
        ],
        key=lambda x: (x[0], x[1]),
    )
    print(f"  OpenAI(Astra)->Anthropic: oai_opt={float(best_oai):.12f}, tied_sets={len(oai_sets)}")
    print(f"    worst={float(anth_on_oai[0][0]):.12f} on {anth_on_oai[0][1]}")
    print(f"    best ={float(anth_on_oai[-1][0]):.12f} on {anth_on_oai[-1][1]}")

    print("\n[7] INDEPENDENT PERMUTATION NULL MODELS & SEARCH-BIAS AUDIT")
    n_as_ge = 0
    n_op_ge = 0
    n_so_ge = 0
    n_anth_ge = 0
    for comb in itertools.combinations(range(25), 6):
        sh_op = Fraction(sum(op_d[i] for i in comb), op_tot)
        sh_so = Fraction(sum(so_d[i] for i in comb), so_tot)
        sh_as = Fraction(sum(as_d[i] for i in comb), as_tot)
        if sh_as >= best_3:
            n_as_ge += 1
        if sh_op >= best_3:
            n_op_ge += 1
        if sh_so >= best_3:
            n_so_ge += 1
        if sh_op >= best_3 and sh_so >= best_3:
            n_anth_ge += 1
    assert n_as_ge == 1
    total_c = 177100
    p_exact_ind = Fraction(n_op_ge, total_c) * Fraction(n_so_ge, total_c)
    p_exact_prov = Fraction(n_anth_ge, total_c)
    print(f"  Exact closed-form p-value H0_ind  (all 3 independent): {p_exact_ind} = {float(p_exact_ind):.12f}")
    print(f"  Exact closed-form p-value H0_prov (vendor-block ind.): {p_exact_prov} = {float(p_exact_prov):.12f}")

    rng = random.Random(20261227)
    n_mc = 2000
    ind_vals = []
    prov_vals = []
    idx_base = list(range(25))
    for b in range(n_mc):
        p1 = idx_base[:]
        p2 = idx_base[:]
        p_pr = idx_base[:]
        rng.shuffle(p1)
        rng.shuffle(p2)
        rng.shuffle(p_pr)
        op_p1 = [op_d[j] for j in p1]
        so_p2 = [so_d[j] for j in p2]
        v_ind = fast_max_min_3model(op_p1, op_tot, so_p2, so_tot, as_d, as_tot)
        if b < 5:
            bf = max(
                min(
                    Fraction(sum(op_p1[i] for i in c), op_tot),
                    Fraction(sum(so_p2[i] for i in c), so_tot),
                    Fraction(sum(as_d[i] for i in c), as_tot),
                )
                for c in itertools.combinations(range(25), 6)
            )
            assert v_ind == bf
        ind_vals.append(v_ind)
        op_pr = [op_d[j] for j in p_pr]
        so_pr = [so_d[j] for j in p_pr]
        prov_vals.append(fast_max_min_3model(op_pr, op_tot, so_pr, so_tot, as_d, as_tot))

    ind_mean = sum(float(x) for x in ind_vals) / n_mc
    ind_ge50 = sum(1 for x in ind_vals if x >= Fraction(1, 2))
    ind_ge_obs = sum(1 for x in ind_vals if x >= best_3)
    prov_mean = sum(float(x) for x in prov_vals) / n_mc
    prov_ge50 = sum(1 for x in prov_vals if x >= Fraction(1, 2))
    prov_ge_obs = sum(1 for x in prov_vals if x >= best_3)
    print(f"  Monte Carlo search-adjusted null (B={n_mc}, seed=20261227, fixed-subset naive baseline=0.240000):")
    print(
        f"    H0_ind : mean={ind_mean:.6f}, P(max_min>=0.50)={ind_ge50}/{n_mc} ({ind_ge50/n_mc:.6f}), "
        f"MC_P(>=obs)={ind_ge_obs}/{n_mc} ({ind_ge_obs/n_mc:.6f})"
    )
    print(
        f"    H0_prov: mean={prov_mean:.6f}, P(max_min>=0.50)={prov_ge50}/{n_mc} ({prov_ge50/n_mc:.6f}), "
        f"MC_P(>=obs)={prov_ge_obs}/{n_mc} ({prov_ge_obs/n_mc:.6f})"
    )


if __name__ == "__main__":
    main()
