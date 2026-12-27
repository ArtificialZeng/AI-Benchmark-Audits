#!/usr/bin/env python3
"""Standalone exact verification for Research AX02 / 01.

Tests whether the pre-locked 6 public demonstration environments
(BP35, G50T, LF52, M0R0, TU93, WA30) explain at least half of the
Provider Adapter minus Standard net score gain at Medium effort on at
least 7 of 9 held-out models with at least 1 passing model per vendor.
Requires Python 3.10+ standard library only.
"""

from collections import Counter
from decimal import Decimal, getcontext
import hashlib
from itertools import combinations

getcontext().prec = 50

LOCKED_SIX = ("BP35", "G50T", "LF52", "M0R0", "TU93", "WA30")
REQUIRED_SUCCESSES = 7
REQUIRED_VENDORS = ("anthropic", "google", "openai")
EXPECTED_INPUT_SHA256 = "623dcc3997631f8a2925f4fe2b1021201db0057a06bf954b4d94417ab6c977a1"

FROZEN_INPUT_RECORDS = (
    (
        "anthropic-claude-fable-5-2",
        "930e716554a91914b5a759c3c4d4517a905ad20819c5955ada8e7da1a7da7f53",
        "0.733178737634262 0.9678799198029345",
    ),
    (
        "AR25=1,1 BP35=0.014497041420118347,1 CD82=1,1 CN04=1,1 DC22=1,1 FT09=1,1",
        "G50T=0,0.8241623514987247 KA59=0.8987157379686528,1",
        "LF52=0.0484939929997162,1 LP85=1,1 LS20=1,1 M0R0=1,1 R11L=1,1 RE86=1,1",
        "S5I5=1,1 SB26=1,1 SC25=0.7467889950073363,1 SK48=1,1 SP80=1,1",
        "SU15=0.9548742191839834,1 TN36=1,1 TR87=1,1 TU93=0.022222222222222223,1",
        "VC33=1,1 WA30=1,0.8467543009953507",
    ),
    (
        "anthropic-claude-sonnet-5-5",
        "a8ef1e5777e69c3ae44e725629dfb3b242176a3a09f75d98ea5a5e2ce408d009",
        "0.003961083341784243 0.048875549092493316",
    ),
    (
        "AR25=0,0.3592022985127849 BP35=0,0 CD82=0,0 CN04=0,0",
        "DC22=0,0.3552337294537218 FT09=0.047619047619047616,1 G50T=0,0",
        "KA59=0,0.010765090349865438",
        "LF52=0.0009104690605008469,0.0010368780250713866 LP85=0,0.2219493827160494",
        "LS20=0,0.008064057206356738 M0R0=0,0.1306878306878307",
        "R11L=0,0.003427664938670293 RE86=0,0.16666666666666663",
        "S5I5=0.010850694444444444,0.16192637042914768",
        "SB26=0.020408163265306117,0.027777777777777776 SC25=0,0.034985422740524776",
        "SK48=0,0.014648683547493073 SP80=0.047619047619047616,0.07021237507348618",
        "SU15=0,0.00639830788551788 TN36=0.03571428571428571,0",
        "TR87=0,0.018345507049430953 TU93=0,0.026038645833333332 VC33=0,0",
        "WA30=0.006056564782775856,0.09421326749634869",
    ),
    (
        "google-gemini-4-argon",
        "f246b67a3c45e4e35858f8f6484fc52e3a5031fdfd1afbe812b89d17995104cd",
        "0.46265668402958576 0.9734489041681531",
    ),
    (
        "AR25=1,1 BP35=0.005829863176680547,0.788522985292352",
        "CD82=0.6715995972465258,1 CN04=0.4761904761904761,1",
        "DC22=0.4761904761904761,1 FT09=1,1 G50T=0,1 KA59=0.32902431388917874,1",
        "LF52=0.01818181818181818,1 LP85=1,1 LS20=0.16598630338894227,1",
        "M0R0=0.7142857142857143,0.849882928272417 R11L=0.7802723662851198,1",
        "RE86=0.7777777777777779,1 S5I5=0.993855163570401,1",
        "SB26=0.6846615604584235,1 SC25=0.4761904761904761,1",
        "SK48=0.7777777777777779,1 SP80=1,1 SU15=0.24115591210406,1",
        "TN36=0.28399783976707055,1 TR87=1,1 TU93=0,1 VC33=0.35714285714285715,1",
        "WA30=0.4666666666666666,1",
    ),
    (
        "google-gemini-4-carbon",
        "db4a4de084302eb9083dae36eaca1da2b6da905bfdf523cfc4aadccea2d05490",
        "0.6385513762054875 0.9908609363503958",
    ),
    (
        "AR25=1,1 BP35=0.006786703601108035,1 CD82=0.7995250912077726,1 CN04=1,1",
        "DC22=1,1 FT09=1,1 G50T=0,1 KA59=0.6647739114708489,1",
        "LF52=0.03241477272727273,1 LP85=1,1 LS20=0.263783644516156,1 M0R0=1,1",
        "R11L=1,1 RE86=1,1 S5I5=0.9920440710981251,1 SB26=1,1",
        "SC25=0.7336274572070203,1 SK48=0.7777777777777779,1 SP80=1,1",
        "SU15=0.4666666666666666,1 TN36=0.9059259319081808,1 TR87=1,1",
        "TU93=0.04555945956208676,1 VC33=1,1 WA30=0.8,1",
    ),
    (
        "openai-gpt-6-1-sol",
        "41c419124fb7aa7b047e65b8d1947f8a49d2037fe4a94d4f3893aca7f7d20cbd",
        "0.10568764673656195 0.9102346102095301",
    ),
    (
        "AR25=1,1 BP35=0.006786703601108035,0.4593804841692534 CD82=0,1",
        "CN04=0.3810130320842645,1 DC22=0.3920653183864469,1",
        "FT09=0.9652345970527789,1 G50T=0,1 KA59=0.0917914085535284,1",
        "LF52=0.038639606529023894,1 LP85=0.8360670219911499,1",
        "LS20=0.03571428571428571,1 M0R0=0.14285714285714285,1",
        "R11L=0.05675119331028371,1 RE86=0.5833333333333334,1",
        "S5I5=0.970285934495284,1 SB26=0.5884290747992968,1",
        "SC25=0.06662547371889933,0.98173413591498 SK48=0.01957585071434724,1",
        "SP80=0.14285714285714285,0.9834957583209332 SU15=0.011533767551804318,1",
        "TN36=0.16935542964739292,0.5357142857142857 TR87=0.047619047619047616,1",
        "TU93=0.0011930729063388196,1 VC33=0.17889046125117633,1",
        "WA30=0.13333333333333333,1",
    ),
    (
        "openai-gpt-6-3-astra",
        "7da434a5abbab2ad1cc30d5d3cbff85d316f679809bbe84f6d1dbba4c86524d1",
        "0.613780402654342 0.9875231222437353",
    ),
    (
        "AR25=1,1 BP35=0.022222222222222223,0.840563166966456",
        "CD82=0.7696347586653709,1 CN04=0.9272862166925192,1",
        "DC22=0.8536485396145325,1 FT09=1,1 G50T=0.10714285714285714,1",
        "KA59=0.5622389842024801,1 LF52=0.10909090909090909,1 LP85=1,1 LS20=1,1",
        "M0R0=0.20920955665926821,1 R11L=1,1 RE86=0.6928867453952056,1 S5I5=1,1",
        "SB26=1,1 SC25=0.5250765107710105,1 SK48=0.18302558301692906,1 SP80=1,1",
        "SU15=0.1896159122085048,1 TN36=0.5357142857142857,1 TR87=1,1",
        "TU93=0.06666666666666667,1 VC33=0.7293385234457164,1",
        "WA30=0.4666666666666666,1",
    ),
    (
        "openai-gpt-6-astra",
        "6aff6b3407324d429320199dd27a40a0f0062ddca3b1b72324c503c5b112c953",
        "0.38587574497337834 0.9843861309255745",
    ),
    (
        "AR25=1,1 BP35=0.022222222222222223,1 CD82=0.3842293242672031,1 CN04=1,1",
        "DC22=0.5643842732294821,1 FT09=1,1 G50T=0,1 KA59=0.5357142857142857,1",
        "LF52=0.029262503541065216,1 LP85=1,1 LS20=0.18159792194353014,1",
        "M0R0=0.6764632467668856,1 R11L=1,1 RE86=0.5833333333333334,1 S5I5=1,1",
        "SB26=1,1 SC25=0.3826950471181241,1 SK48=0.10319299991488727,1",
        "SP80=0.8595731191885038,1 SU15=0.3287372064692292,1",
        "TN36=0.03571428571428571,1 TR87=1,1 TU93=0.026954732510288067,1",
        "VC33=0.41630381344541184,1 WA30=0.4666666666666666,1",
    ),
    (
        "openai-gpt-6-luna",
        "d19feebd649fea5cb8be40a253132e4a75d982b96425535bca7854c9650483ad",
        "0.0019415284639354709 0.003161200923817726",
    ),
    (
        "AR25=0,0.014046639231824419 BP35=0,0 CD82=0,0 CN04=0,0 DC22=0,0 FT09=0,0",
        "G50T=0,0 KA59=0,0 LF52=0,0 LP85=0,0.00835356688634524 LS20=0,0 M0R0=0,0",
        "R11L=0,0 RE86=0,0 S5I5=0,0 SB26=0,0 SC25=0,0 SK48=0,0",
        "SP80=0.009792938267789536,0.047619047619047616 SU15=0,0",
        "TN36=0,0.0025825456232913334 TR87=0,0 TU93=0,0 VC33=0,0 WA30=0,0",
    ),
    (
        "openai-gpt-6-sol",
        "d64c6e003983932c6bf6c979c853ec70c1b0710473267842c27f85785c8ca77f",
        "0.00418612306617149 0.04930246053628116",
    ),
    (
        "AR25=0,0.027777777777777776 BP35=0,0 CD82=0,0.017783656672545566",
        "CN04=0,0.43010925650497683 DC22=0,0.1787547666740855",
        "FT09=0.14285714285714285,0.14755102040816326 G50T=0,0",
        "KA59=0.024221453287197228,0.03571428571428571 LF52=0,0.017096585691627017",
        "LP85=0.020069444444444442,0.3685807291666666 LS20=0,0.03571428571428571",
        "M0R0=0.034985422740524776,0.12369146005509642 R11L=0,0.043568277972814845",
        "RE86=0.0015804879873560962,0.045701284329201675 S5I5=0,0",
        "SB26=0,0.027777777777777776 SC25=0.0022395952139020797,0.15547225317271687",
        "SK48=0,0.005932111519232731 SP80=0,0.08555592171509126",
        "SU15=0,0.0025456936226167 TN36=0.03571428571428571,0.16929065743944638",
        "TR87=0,0.0050390892312796795 TU93=0,0.0558422090729783 VC33=0,0",
        "WA30=0,0.001459972399252202",
    ),
)


def parse_frozen_input(records):
    lines = tuple(" ".join(parts) for parts in records)
    raw_blob = "\n".join(lines) + "\n"
    digest = hashlib.sha256(raw_blob.encode("utf-8")).hexdigest()
    assert digest == EXPECTED_INPUT_SHA256, f"Input digest mismatch: {digest}"
    assert len(lines) == 18, f"Expected 18 lines, got {len(lines)}"
    models = []
    expected_envs = None
    for idx in range(0, len(lines), 2):
        header_parts = lines[idx].split(" ")
        assert len(header_parts) == 4, f"Malformed header at line {idx + 1}"
        model_id = header_parts[0]
        page_sha256 = header_parts[1]
        assert len(page_sha256) == 64
        # Header columns 3 and 4 are unrelated semi-private leaderboard scores
        # and are strictly ignored in all primary and diagnostic calculations.
        vendor = model_id.split("-")[0]
        assert vendor in REQUIRED_VENDORS, f"Unexpected vendor: {vendor}"
        pairs = lines[idx + 1].split(" ")
        assert len(pairs) == 25, f"Expected 25 environments for {model_id}"
        envs = {}
        for pair in pairs:
            env_name, values = pair.split("=")
            std_str, adp_str = values.split(",")
            std_val = Decimal(std_str)
            adp_val = Decimal(adp_str)
            assert Decimal("0") <= std_val <= Decimal("1")
            assert Decimal("0") <= adp_val <= Decimal("1")
            envs[env_name] = (std_val, adp_val, adp_val - std_val)
        env_names = tuple(sorted(envs.keys()))
        if expected_envs is None:
            expected_envs = env_names
        else:
            assert env_names == expected_envs
        models.append({
            "id": model_id,
            "vendor": vendor,
            "page_sha256": page_sha256,
            "envs": envs,
        })
    assert len(models) == 9
    for env_code in LOCKED_SIX:
        assert env_code in expected_envs
    return models, expected_envs, digest


def run_audit():
    models, all_envs, input_digest = parse_frozen_input(FROZEN_INPUT_RECORDS)
    locked_set = set(LOCKED_SIX)
    rem_envs = tuple(e for e in all_envs if e not in locked_set)

    print("AX02 / 01 EXACT DECIMAL AUDIT")
    print(f"Input block SHA256 (18 lines + LF): {input_digest}")
    print(f"Models evaluated: {len(models)} | Public demo environments: {len(all_envs)}")
    print(f"Locked 6 environments: {' '.join(LOCKED_SIX)}")
    print("")

    print("1. PRIMARY PER-MODEL HOLDOUT RESULTS (MEDIUM EFFORT)")
    header = (
        f"{'Model':28s} | {'Vendor':9s} | {'StdMean':8s} | {'AdpMean':8s} | "
        f"{'TotalNet':10s} | {'Locked6Net':10s} | {'Share6':9s} | "
        f"{'Rem19Mean':10s} | {'Pos/0/Neg':9s} | {'Pass':4s} | NegativeEnvsExact"
    )
    print(header)
    print("-" * len(header))

    model_summaries = []
    vendor_passes = {v: 0 for v in REQUIRED_VENDORS}
    total_passes = 0

    for m in models:
        diffs = {e: m["envs"][e][2] for e in all_envs}
        std_mean = sum(m["envs"][e][0] for e in all_envs) / Decimal(25)
        adp_mean = sum(m["envs"][e][1] for e in all_envs) / Decimal(25)
        total_net = sum(diffs.values())
        locked_net = sum(diffs[e] for e in LOCKED_SIX)
        rem_net = sum(diffs[e] for e in rem_envs)
        assert locked_net + rem_net == total_net
        rem_mean = rem_net / Decimal(19)
        share = locked_net / total_net if total_net != 0 else Decimal("NaN")
        passed = (total_net > 0) and (2 * locked_net >= total_net)
        pos_count = sum(1 for d in diffs.values() if d > 0)
        zero_count = sum(1 for d in diffs.values() if d == 0)
        neg_items = [(e, diffs[e]) for e in all_envs if diffs[e] < 0]
        neg_str = (
            "none"
            if not neg_items
            else ",".join(f"{e}={d}" for e, d in neg_items)
        )
        if passed:
            total_passes += 1
            vendor_passes[m["vendor"]] += 1
        model_summaries.append({
            "id": m["id"],
            "vendor": m["vendor"],
            "std_mean": std_mean,
            "adp_mean": adp_mean,
            "total_net": total_net,
            "locked_net": locked_net,
            "share": share,
            "rem_mean": rem_mean,
            "pos_count": pos_count,
            "zero_count": zero_count,
            "neg_items": neg_items,
            "passed": passed,
            "diffs": diffs,
        })
        pzn = f"{pos_count:2d}/{zero_count:2d}/{len(neg_items):1d}"
        print(
            f"{m['id']:28s} | {m['vendor']:9s} | {std_mean:8.5f} | "
            f"{adp_mean:8.5f} | {total_net:10.6f} | {locked_net:10.6f} | "
            f"{share * 100:8.4f}% | {rem_mean:10.6f} | {pzn:9s} | "
            f"{'YES' if passed else 'NO':4s} | {neg_str}"
        )

    all_vendors_covered = all(vendor_passes[v] >= 1 for v in REQUIRED_VENDORS)
    verdict = (
        "SUPPORTED"
        if (total_passes >= REQUIRED_SUCCESSES and all_vendors_covered)
        else "REFUTED"
    )
    print("")
    print("1b. PER-ENVIRONMENT NET GAINS ON LOCKED 6 ENVIRONMENTS")
    l6_hdr = (
        f"{'Model':28s} | "
        + " | ".join(f"{e:9s}" for e in LOCKED_SIX)
    ).rstrip()
    print(l6_hdr)
    print("-" * len(l6_hdr))
    for ms in model_summaries:
        vals_s = " | ".join(f"{ms['diffs'][e]:9.6f}" for e in LOCKED_SIX)
        print(f"{ms['id']:28s} | {vals_s}")

    print("")
    print(
        f"Total passing models: {total_passes} / {len(models)} "
        f"(threshold >= {REQUIRED_SUCCESSES})"
    )
    print(
        "Vendor coverage: "
        + ", ".join(f"{v}={vendor_passes[v]}" for v in REQUIRED_VENDORS)
        + f" (all 3 >= 1: {all_vendors_covered})"
    )
    print(f"PRIMARY VERDICT: {verdict}")
    print("")

    print("2. EXACT ENUMERATION OF ALL C(25, 6) = 177,100 COMMON SUBSETS")
    max_exp = 0
    for ms in model_summaries:
        for val in ms["diffs"].values():
            exp = val.as_tuple().exponent
            if exp < 0 and (-exp) > max_exp:
                max_exp = -exp
    scale = 10 ** max_exp
    diff_int = []
    tot_int = []
    v_bit_map = {"anthropic": 1, "google": 2, "openai": 4}
    v_bits = [v_bit_map[ms["vendor"]] for ms in model_summaries]

    for ms in model_summaries:
        row = [
            int((ms["diffs"][e] * scale).to_integral_exact())
            for e in all_envs
        ]
        tot = sum(row)
        assert Decimal(tot) / Decimal(scale) == ms["total_net"]
        diff_int.append(row)
        tot_int.append(tot)

    joint_counts = Counter()
    max_succ = -1
    best_sets = []

    for comb in combinations(range(len(all_envs)), 6):
        c0, c1, c2, c3, c4, c5 = comb
        succ = 0
        vmask = 0
        for m_i in range(len(models)):
            tot = tot_int[m_i]
            if tot > 0:
                row = diff_int[m_i]
                sub = (
                    row[c0] + row[c1] + row[c2]
                    + row[c3] + row[c4] + row[c5]
                )
                if 2 * sub >= tot:
                    succ += 1
                    vmask |= v_bits[m_i]
        vcnt = (vmask & 1) + ((vmask >> 1) & 1) + ((vmask >> 2) & 1)
        joint_counts[(succ, vcnt)] += 1
        if succ > max_succ:
            max_succ = succ
            best_sets = [(comb, vmask)]
        elif succ == max_succ:
            best_sets.append((comb, vmask))

    total_combos = sum(joint_counts.values())
    assert total_combos == 177100
    at_or_above_locked = sum(
        cnt for (s, v), cnt in joint_counts.items()
        if s >= total_passes and v == 3
    )
    meeting_hypothesis = sum(
        cnt for (s, v), cnt in joint_counts.items()
        if s >= REQUIRED_SUCCESSES and v == 3
    )

    for (s, v) in sorted(joint_counts.keys(), reverse=True):
        cnt = joint_counts[(s, v)]
        pct = Decimal(cnt * 100) / Decimal(total_combos)
        print(
            f"  successes={s}, vendors={v}: "
            f"{cnt:6d} / {total_combos} ({pct:8.4f}%)"
        )
    pct_locked = Decimal(at_or_above_locked * 100) / Decimal(total_combos)
    print(
        f"Subsets >= locked performance (succ>={total_passes}, vendors=3): "
        f"{at_or_above_locked} / {total_combos} ({pct_locked:.6f}%)"
    )
    print(
        f"Subsets meeting hypothesis (succ>=7, vendors=3): "
        f"{meeting_hypothesis} / {total_combos} (0.000000%)"
    )
    best_names = " ".join(all_envs[i] for i in best_sets[0][0])
    print(
        f"Global hindsight maximum across all 177,100 subsets: "
        f"{max_succ} / 9 models (count={len(best_sets)}, set={best_names})"
    )
    print("")

    print("3. PER-MODEL ORACLE TOP-6 UPPER BOUNDS")
    for ms in model_summaries:
        ranked = sorted(
            all_envs,
            key=lambda e: ms["diffs"][e],
            reverse=True,
        )[:6]
        top6_sum = sum(ms["diffs"][e] for e in ranked)
        max_share = top6_sum / ms["total_net"]
        feasible = 2 * top6_sum >= ms["total_net"]
        print(
            f"  {ms['id']:28s}: oracle_top6_share={max_share * 100:8.4f}% "
            f"(feasible>=50%: {str(feasible):5s}) | top6={' '.join(ranked)}"
        )
    print("")

    print("4. DIAGNOSTIC CHECKS (DO NOT ALTER PRIMARY VERDICT)")
    print("4a. Equal-Vendor Weighting:")
    unw_pass = Decimal(total_passes) / Decimal(9)
    unw_mean_share = sum(ms["share"] for ms in model_summaries) / Decimal(9)
    unw_pool = (
        sum(ms["locked_net"] for ms in model_summaries)
        / sum(ms["total_net"] for ms in model_summaries)
    )
    v_pass_rates = []
    v_mean_shares = []
    v_mean_num = Decimal(0)
    v_mean_den = Decimal(0)
    for v in REQUIRED_VENDORS:
        sub = [ms for ms in model_summaries if ms["vendor"] == v]
        n_v = Decimal(len(sub))
        vp = sum(Decimal(1) for ms in sub if ms["passed"]) / n_v
        vs = sum(ms["share"] for ms in sub) / n_v
        vn = sum(ms["locked_net"] for ms in sub) / n_v
        vd = sum(ms["total_net"] for ms in sub) / n_v
        v_pass_rates.append(vp)
        v_mean_shares.append(vs)
        v_mean_num += vn / Decimal(3)
        v_mean_den += vd / Decimal(3)
        print(
            f"  vendor={v:9s} (n={len(sub)}): "
            f"pass_rate={vp * 100:6.2f}%, mean_share={vs * 100:7.4f}%"
        )
    eq_pass = sum(v_pass_rates) / Decimal(3)
    eq_share = sum(v_mean_shares) / Decimal(3)
    eq_pool = v_mean_num / v_mean_den
    print(
        f"  Model-equal (1/9 each) : pass_rate={unw_pass * 100:6.2f}%, "
        f"mean_share={unw_mean_share * 100:7.4f}%, "
        f"pooled_share={unw_pool * 100:7.4f}%"
    )
    print(
        f"  Vendor-equal (1/3 each): pass_rate={eq_pass * 100:6.2f}%, "
        f"mean_share={eq_share * 100:7.4f}%, "
        f"pooled_share={eq_pool * 100:7.4f}%"
    )

    print("4b. Positive-Gain Denominator:")
    pos_b1_passes = 0
    pos_b2_passes = 0
    for ms in model_summaries:
        pos_den = sum(d for d in ms["diffs"].values() if d > 0)
        pos_num = sum(
            ms["diffs"][e] for e in LOCKED_SIX if ms["diffs"][e] > 0
        )
        b1_share = ms["locked_net"] / pos_den
        b2_share = pos_num / pos_den
        if 2 * ms["locked_net"] >= pos_den:
            pos_b1_passes += 1
        if 2 * pos_num >= pos_den:
            pos_b2_passes += 1
        if pos_den != ms["total_net"]:
            print(
                f"  {ms['id']:28s}: net/net={ms['share'] * 100:7.4f}%, "
                f"net/pos={b1_share * 100:7.4f}%, "
                f"pos/pos={b2_share * 100:7.4f}%"
            )
    print(
        f"  Models without negative diffs: 7 / 9 identical; "
        f"passes (net/pos)={pos_b1_passes}/9, "
        f"passes (pos/pos)={pos_b2_passes}/9"
    )

    print("4c. Leave-One-Environment-Out Sensitivity (5/25 and 5/24 denoms):")
    for drop_e in LOCKED_SIX:
        kept = tuple(e for e in LOCKED_SIX if e != drop_e)
        p25_models = []
        p25_vendors = set()
        p24_models = []
        p24_vendors = set()
        for ms in model_summaries:
            s5 = sum(ms["diffs"][e] for e in kept)
            tot24 = ms["total_net"] - ms["diffs"][drop_e]
            if ms["total_net"] > 0 and 2 * s5 >= ms["total_net"]:
                p25_models.append(ms["id"])
                p25_vendors.add(ms["vendor"])
            if tot24 > 0 and 2 * s5 >= tot24:
                p24_models.append(ms["id"])
                p24_vendors.add(ms["vendor"])
        print(
            f"  drop {drop_e}: 5/25={len(p25_models)}/9 "
            f"({len(p25_vendors)}v: {','.join(p25_models)}) | "
            f"5/24={len(p24_models)}/9 ({len(p24_vendors)}v)"
        )

    print("4d. Leave-One-Model-Out Sensitivity:")
    for drop_m in model_summaries:
        rem_m = [ms for ms in model_summaries if ms["id"] != drop_m["id"]]
        p_cnt = sum(1 for ms in rem_m if ms["passed"])
        v_cov = sorted(set(ms["vendor"] for ms in rem_m if ms["passed"]))
        print(
            f"  drop {drop_m['id']:28s}: passes={p_cnt}/8, "
            f"vendors={len(v_cov)}/3 ({','.join(v_cov)})"
        )

    print("")
    print("5. ALL 25 ENVIRONMENTS RANKED BY MEAN NET GAIN ACROSS 9 MODELS")
    env_means = []
    for e in all_envs:
        vals = [ms["diffs"][e] for ms in model_summaries]
        mean_v = sum(vals) / Decimal(9)
        pos_c = sum(1 for v in vals if v > 0)
        neg_c = sum(1 for v in vals if v < 0)
        env_means.append((mean_v, e, e in locked_set, pos_c, neg_c))
    for rank, (mv, e, is_l6, pc, nc) in enumerate(
        sorted(env_means, reverse=True), 1
    ):
        tag = "LOCKED" if is_l6 else "OTHER "
        print(
            f"  {rank:2d}. {e} ({tag}): "
            f"mean_gain={mv:.6f}, pos={pc}/9, neg={nc}/9"
        )


if __name__ == "__main__":
    run_audit()
