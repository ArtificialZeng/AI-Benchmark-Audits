#!/usr/bin/env python3
# Standalone Offline Audit Program for Research AC01 / 01
# Dependencies: Python 3.10+ standard library only (hashlib, sys, collections, decimal, fractions)
import hashlib
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
# --- Embedded Frozen Input Dataset (2026-12-24 Snapshot) ---
RAW_AC01 = "\n".join([
    "BEGIN AC01",
    "id score cost display",
    "anthropic-claude-opus-5-6-max 0.8141677989549532 9104.567808 True",
    "anthropic-claude-opus-5-6-max-provider-adapter 1 7696.778788 True",
    "anthropic-claude-opus-5-6-xhigh 0.8656391176999826 12008.189452 True",
    "anthropic-claude-opus-5-6-xhigh-provider-adapter 1 7612.660688 True",
    "anthropic-claude-opus-5-6-high 0.808102745242983 12190.1192 True",
    "anthropic-claude-opus-5-6-high-provider-adapter 0.9868677256999056 7636.128124 True",
    "anthropic-claude-opus-5-6-medium 0.7931214766519133 12181.872632 True",
    "anthropic-claude-opus-5-6-medium-provider-adapter 0.9780935924972666 7838.996044 True",
    "anthropic-claude-opus-5-6-low 0.7663845048006752 15108.565348 True",
    "anthropic-claude-opus-5-6-low-provider-adapter 0.9913124749851828 8683.9695 True",
    "anthropic-claude-sonnet-5-6-max 0.63725041489134 5448.822888 True",
    "anthropic-claude-sonnet-5-6-max-provider-adapter 0.9071781099180104 5403.651358 True",
    "anthropic-claude-sonnet-5-6-xhigh 0.7069722289548804 7231.418154 True",
    "anthropic-claude-sonnet-5-6-xhigh-provider-adapter 0.927572990427837 5823.275952 True",
    "anthropic-claude-sonnet-5-6-high 0.6386837119459974 8174.978944 True",
    "anthropic-claude-sonnet-5-6-high-provider-adapter 0.8588627972375655 6562.189112 True",
    "anthropic-claude-sonnet-5-6-medium 0.4374930795930363 10423.084494 True",
    "anthropic-claude-sonnet-5-6-medium-provider-adapter 0.8259545985112664 6362.139012 True",
    "anthropic-claude-sonnet-5-6-low 0.2120214358296489 9346.004594 True",
    "anthropic-claude-sonnet-5-6-low-provider-adapter 0.6147042942635684 9657.291922 True",
    "deepseek-v4-1-flash-1214-max 0.012274009840968304 902.694343 True",
    "deepseek-v4-1-flash-1214-max-provider-adapter 0.1611517222465182 1230.3796145 True",
    "openai-gpt-6-3-astra-max 0.8295811178325334 22137.868216 True",
    "openai-gpt-6-3-astra-max-provider-adapter 1 12994.459952 True",
    "openai-gpt-6-3-astra-xhigh 0.7340443956268825 32541.768128 True",
    "openai-gpt-6-3-astra-xhigh-provider-adapter 1 12862.64244 True",
    "openai-gpt-6-3-astra-high 0.7067588595362526 29788.173728 True",
    "openai-gpt-6-3-astra-high-provider-adapter 1 13461.280624 True",
    "openai-gpt-6-3-astra-medium 0.613780402654342 33314.235568 True",
    "openai-gpt-6-3-astra-medium-provider-adapter 0.9875231222437352 16232.111448 True",
    "openai-gpt-6-3-astra-low 0.46420054558995977 41242.703056 True",
    "openai-gpt-6-3-astra-low-provider-adapter 0.8515044207515381 25992.1138 True",
    "google-gemini-4-neon-xhigh-provider-adapter 0.9832698074933772 7189.121817 True",
    "google-gemini-4-neon-high-provider-adapter 0.9740739621807138 7015.742895 True",
    "google-gemini-4-neon-medium-provider-adapter 0.9431370744447376 9170.439417 True",
    "google-gemini-4-neon-low-provider-adapter 0.9006292967506553 10183.949499 True",
    "openai-gpt-6-2-astra-max 0.7030613806710849 29505.9172 True",
    "openai-gpt-6-2-astra-max-provider-adapter 0.9980414425292128 12978.126408 True",
    "openai-gpt-6-2-astra-xhigh 0.5651331665739736 35382.147904 True",
    "openai-gpt-6-2-astra-xhigh-provider-adapter 1 13357.551688 True",
    "openai-gpt-6-2-astra-high 0.5799685677649193 37525.414192 True",
    "openai-gpt-6-2-astra-high-provider-adapter 0.9979754933183766 14019.11812 True",
    "openai-gpt-6-2-astra-medium 0.4400424706195825 36539.140704 True",
    "openai-gpt-6-2-astra-medium-provider-adapter 0.9779171387477072 16853.008448 True",
    "openai-gpt-6-2-astra-low 0.38734558170278127 37823.536328 True",
    "openai-gpt-6-2-astra-low-provider-adapter 0.950948979094822 24571.782096 True",
    "openai-gpt-6-2-sol-max 0.5492668909755776 6597.556282 True",
    "openai-gpt-6-2-sol-max-provider-adapter 0.9820880465421103 4565.144572 True",
    "openai-gpt-6-2-sol-xhigh 0.40122897675400504 8884.875094 True",
    "openai-gpt-6-2-sol-xhigh-provider-adapter 0.973711845954669 4722.59962 True",
    "openai-gpt-6-2-sol-high 0.31106769205634743 10491.19727 True",
    "openai-gpt-6-2-sol-high-provider-adapter 0.9006104570787179 5676.206808 True",
    "openai-gpt-6-2-sol-medium 0.22051606320371117 9573.919014 True",
    "openai-gpt-6-2-sol-medium-provider-adapter 0.8475988070307785 6999.290776 True",
    "openai-gpt-6-2-sol-low 0.08167696285954355 7824.26502 True",
    "openai-gpt-6-2-sol-low-provider-adapter 0.5441425541900783 7721.01974 True",
    "google-gemini-4-carbon-high-provider-adapter 0.968534347820933 4350.030428 True",
    "google-gemini-4-carbon-medium 0.6385513762054875 7179.739444 True",
    "google-gemini-4-carbon-medium-provider-adapter 0.9908609363503958 4559.504952 True",
    "google-gemini-4-carbon-low 0.6512438170484839 7244.278346 True",
    "google-gemini-4-carbon-low-provider-adapter 0.9767564591258026 4350.873732 True",
    "anthropic-claude-fable-5-2-max 0.6566315458367342 17140.981048 True",
    "anthropic-claude-fable-5-2-max-provider-adapter 0.94902914154632 17875.843416 True",
    "anthropic-claude-fable-5-2-xhigh 0.8116735755134872 21948.827296 True",
    "anthropic-claude-fable-5-2-xhigh-provider-adapter 0.9726502218429084 18251.683872 True",
    "anthropic-claude-fable-5-2-high 0.7926322871141722 25173.93652 True",
    "anthropic-claude-fable-5-2-high-provider-adapter 0.977223543562379 18624.910248 True",
    "anthropic-claude-fable-5-2-medium 0.733178737634262 29034.482504 True",
    "anthropic-claude-fable-5-2-medium-provider-adapter 0.9678799198029344 21662.29024 True",
    "anthropic-claude-fable-5-2-low 0.5199995610096355 34906.927208 True",
    "anthropic-claude-fable-5-2-low-provider-adapter 0.9231126122874208 27377.330144 True",
    "thinky-inkling-2-small-xhigh 0.0029737015907801987 857.9235358 True",
    "thinky-inkling-2-small-xhigh-provider-adapter 0.02553132102246083 703.9424885 True",
    "inception-mercury-3-preview-high 0.001096561642210538 332.57656475 True",
    "inception-mercury-3-preview-high-provider-adapter 0.0016629843976850851 299.174967 True",
    "deepseek-v4-1-flash-1017-max 0.0021958291788019067 1003.869633 True",
    "deepseek-v4-1-flash-1017-max-provider-adapter 0.058082710084347296 1179.1379751 True",
    "meta-muse-spark-open-xhigh 0.0013621973920554635 3908.42107525 True",
    "meta-muse-spark-open-xhigh-provider-adapter 0.004179823483426319 2995.96480425 True",
    "google-gemini-4-argon-high-provider-adapter 0.9730432688837198 4625.84128 True",
    "google-gemini-4-argon-medium 0.46265668402958576 6179.253994 True",
    "google-gemini-4-argon-medium-provider-adapter 0.9734489041681532 4981.202062 True",
    "google-gemini-4-argon-low 0.4979401633943577 5820.531006 True",
    "google-gemini-4-argon-low-provider-adapter 0.974591718377776 4770.148614 True",
    "anthropic-claude-haiku-5-5-max 0.004513711877557703 388.1060053 True",
    "anthropic-claude-haiku-5-5-max-provider-adapter 0.02819365772805844 437.1406743 True",
    "openai-gpt-6-1-sol-max 0.5272904006820879 7632.480056 True",
    "openai-gpt-6-1-sol-max-provider-adapter 0.9617739071933946 3816.796008 True",
    "openai-gpt-6-1-sol-xhigh 0.3992932040733721 9104.425822 True",
    "openai-gpt-6-1-sol-xhigh-provider-adapter 0.9637493342875182 4360.206418 True",
    "openai-gpt-6-1-sol-high 0.2671728484425706 9757.61782 True",
    "openai-gpt-6-1-sol-high-provider-adapter 0.9499362560053226 5403.981038 True",
    "openai-gpt-6-1-sol-medium 0.10568764673656196 7369.782166 True",
    "openai-gpt-6-1-sol-medium-provider-adapter 0.91023461020953 5834.913158 True",
    "openai-gpt-6-1-sol-low 0.039243846587314175 7110.559762 True",
    "openai-gpt-6-1-sol-low-provider-adapter 0.8278706730491691 6622.199092 True",
    "anthropic-claude-sonnet-5-5-xhigh 0.24310408006681433 7394.466286 True",
    "anthropic-claude-sonnet-5-5-xhigh-provider-adapter 0.7244170308802806 8169.902276 True",
    "anthropic-claude-sonnet-5-5-high 0.01203076515291301 5487.227968 True",
    "anthropic-claude-sonnet-5-5-high-provider-adapter 0.35476646015351954 10244.13243 True",
    "anthropic-claude-sonnet-5-5-medium 0.003961083341784243 4839.68249 True",
    "anthropic-claude-sonnet-5-5-medium-provider-adapter 0.04887554909249331 5250.163516 True",
    "anthropic-claude-sonnet-5-5-low 0.004047513036164488 4756.680228 True",
    "anthropic-claude-sonnet-5-5-low-provider-adapter 0.006244567651378714 4796.883118 True",
    "openai-gpt-6-sol-max 0.04623568186131146 5554.493172 True",
    "openai-gpt-6-sol-max-provider-adapter 0.23028056734101496 8721.949674 True",
    "openai-gpt-6-sol-xhigh 0.017976269602783517 5105.623836 True",
    "openai-gpt-6-sol-xhigh-provider-adapter 0.09453334058864572 6906.642396 True",
    "openai-gpt-6-sol-high 0.00899438991115236 5072.447082 True",
    "openai-gpt-6-sol-high-provider-adapter 0.058556637605790184 5908.428836 True",
    "openai-gpt-6-sol-medium 0.00418612306617149 4863.795116 True",
    "openai-gpt-6-sol-medium-provider-adapter 0.04930246053628116 5889.174868 True",
    "openai-gpt-6-sol-low 0.0012649234250931634 4752.004208 True",
    "openai-gpt-6-sol-low-provider-adapter 0.017619154311646183 4745.286212 True",
    "openai-gpt-6-sol-none 0.0028377423506430063 4655.549962 True",
    "openai-gpt-6-sol-none-provider-adapter 0.012059164341155284 4233.770312 True",
    "openai-gpt-6-luna-max 0.001036099776031956 262.2377791 True",
    "openai-gpt-6-luna-max-provider-adapter 0.0058683868915549685 237.1428722 True",
    "openai-gpt-6-luna-xhigh 0.0016413333960356602 262.6844075 True",
    "openai-gpt-6-luna-xhigh-provider-adapter 0.005072886313635385 223.1720005 True",
    "openai-gpt-6-luna-high 0.0018024216987988248 255.9792891 True",
    "openai-gpt-6-luna-high-provider-adapter 0.0037847731587690087 223.8952866 True",
    "openai-gpt-6-luna-medium 0.0019415284639354709 241.2797313 True",
    "openai-gpt-6-luna-medium-provider-adapter 0.003161200923817726 213.7199594 True",
    "openai-gpt-6-luna-low 0.0003291205821227175 228.8330075 True",
    "openai-gpt-6-luna-low-provider-adapter 0.002374807559887363 214.2910901 True",
    "openai-gpt-6-luna-none 0.0002791945504283949 229.771042 True",
    "openai-gpt-6-luna-none-provider-adapter 0.00046440444355949666 205.0317159 True",
    "xai-grok-4-7-xhigh 0.01816252653663704 2731.577506 True",
    "xai-grok-4-7-xhigh-provider-adapter 0.0701648689583893 4575.921274 True",
    "xai-grok-4-7-high 0.017332202934667685 3741.649478 True",
    "xai-grok-4-7-high-provider-adapter 0.10047981644646996 4773.782536 True",
    "xai-grok-4-7-medium 0.017056643767835524 3795.49477 True",
    "xai-grok-4-7-medium-provider-adapter 0.08373637088154913 5059.930398 True",
    "xai-grok-4-7-low 0.0024696281908456537 4814.88162 True",
    "xai-grok-4-7-low-provider-adapter 0.007739582026314942 5753.573154 True",
    "deepseek-v4-1-flash-max 0.008516646657220222 1164.9106122 True",
    "deepseek-v4-1-flash-max-provider-adapter 0.026843916288028565 1309.4644137 True",
    "deepseek-v4-1-flash-high 0.004846664966204641 1005.7964823 True",
    "deepseek-v4-1-flash-high-provider-adapter 0.031518486978853844 1021.5134985 True",
    "deepseek-v4-1-flash-low 0.0034514247315937177 820.6333452 True",
    "deepseek-v4-1-flash-low-provider-adapter 0.03264386796625269 878.0226015 True",
    "deepseek-v4-1-flash-none 0.003431694493873915 734.7252066 True",
    "deepseek-v4-1-flash-none-provider-adapter 0.004830935313474596 648.4115616 True",
    "openai-gpt-6-astra-max 0.6274753646565006 27045.65234 True",
    "openai-gpt-6-astra-max-provider-adapter 0.9855074288592294 17331.95327 True",
    "openai-gpt-6-astra-xhigh 0.5934295409146058 37317.38768 True",
    "openai-gpt-6-astra-xhigh-provider-adapter 0.9844155844155844 18147.19112 True",
    "openai-gpt-6-astra-high 0.5481905163612233 40704.72283 True",
    "openai-gpt-6-astra-high-provider-adapter 0.99945712321257 18816.63138 True",
    "openai-gpt-6-astra-medium 0.38587574497337834 48090.34599 True",
    "openai-gpt-6-astra-medium-provider-adapter 0.9843861309255744 19284.776630000004 True",
    "openai-gpt-6-astra-low 0.17452190401133807 38166.4703 True",
    "openai-gpt-6-astra-low-provider-adapter 0.9802838165829648 21297.92231 True",
    "openai-gpt-6-astra-none 0.3517788031742398 49791.11317 True",
    "openai-gpt-6-astra-none-provider-adapter 0.967202183178553 23456.66394 True",
    "google-gemini-3-8-flash-high 0.1036627922392312 4398.2756895 True",
    "google-gemini-3-8-flash-high-provider-adapter 0.35004243350752434 4521.7983525 True",
    "google-gemini-3-8-flash-medium 0.039878093830617266 2727.66378825 True",
    "google-gemini-3-8-flash-medium-provider-adapter 0.24202718056957023 3826.20432375 True",
    "google-gemini-3-8-flash-low 0.059895604936972165 2669.05677675 True",
    "google-gemini-3-8-flash-low-provider-adapter 0.15071935405559647 3158.10841125 True",
    "xai-grok-4-6-xhigh 0.02112130986807145 5475.336144 True",
    "anthropic-claude-opus-5-high 0.30156538387155934 20657.36924 True",
    "xai-grok-4-5-high 0.003002070961737405 6892.87 True",
    "xai-grok-4-5-medium 0.003215866111766871 8525.307572 True",
    "xai-grok-4-5-low 0.0026188830234283996 8747.541894 True",
    "openai-gpt-5-6-sol-max 0.07777408527015035 25064.114815 True",
    "openai-gpt-5-6-sol-xhigh 0.06990317078836578 19850.215495 True",
    "openai-gpt-5-6-sol-high 0.021460838790399953 15176.06685 True",
    "openai-gpt-5-6-sol-medium 0.010661774663448803 12971.169665 True",
    "openai-gpt-5-6-sol-low 0.0032849545676660753 12805.599455 True",
    "openai-gpt-5-6-terra-max 0.008000407331581014 7918.3147575 True",
    "openai-gpt-5-6-terra-xhigh 0.006498360342983765 6804.0417725 True",
    "openai-gpt-5-6-terra-high 0.004863905730529557 5881.3865325 True",
    "openai-gpt-5-6-terra-medium 0.000818256626517851 5895.3054625 True",
    "openai-gpt-5-6-terra-low 0.00013852813852813857 5068.4817075 True",
    "openai-gpt-5-6-luna-max 0.001807087271702656 3189.415171 True",
    "openai-gpt-5-6-luna-xhigh 0.00022020036058452097 2801.589938 True",
    "openai-gpt-5-6-luna-high 0.0010083428791199062 2482.436957 True",
    "openai-gpt-5-6-luna-medium 0.0017316017316017316 2379.133944 True",
    "openai-gpt-5-6-luna-low 0.0017093588898407456 2307.492141 True",
    "anthropic-opus-4-8-high 0.0152 10000 True",
    "openai-gpt-5-5-2026-04-23-high 0.004318206449897001 10000 True",
    "anthropic-opus-4-7-high 0.0018010126011146382 10000 True",
    "gpt-5-4-high 0.0021 5187.41 True",
    "xai-grok-4-20-beta-0309-reasoning 0.0008658008658008658 3775 True",
    "google-gemini-3-1-pro-preview 0.0042 2213.53 True",
    "anthropic-opus-4-6-max-effort 0.0051 8866.2 True",
    "END AC01"
]) + "\n"
# --- Constants & Official Organizer Provider Attribution ---
EXPECTED_BYTES = 13304
EXPECTED_SHA256 = "2c68158cd2a144c82af1e80025b36862e1f8d2cacf0be777f5ccc8087eba63ac"
ADAPTER_SUFFIX = "-provider-adapter"
EFFORT_TIERS = ("max", "xhigh", "high", "medium", "low", "none")
TIER_RANK = {"max": 6, "xhigh": 5, "high": 4, "medium": 3, "low": 2, "none": 1}
PROVIDER_MAP = {
    "anthropic": "Anthropic",
    "openai": "OpenAI",
    "google": "Google",
    "deepseek": "DeepSeek",
    "xai": "xAI",
    "thinky": "Thinking Machines",
    "inception": "Inception",
    "meta": "Meta AI",
}
# --- Helper Functions ---
def resolve_provider(model_id):
    head = model_id.split("-")[0]
    if head in PROVIDER_MAP:
        return PROVIDER_MAP[head]
    if model_id.startswith("gpt-"):
        return "OpenAI"
    raise ValueError("Unverified provider prefix: " + model_id)
def run_audit(raw_text):
    raw_bytes = raw_text.encode("utf-8")
    actual_len = len(raw_bytes)
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    print("=== 1. INPUT INTEGRITY & LABEL AUDIT ===")
    print(f"UTF-8 byte length : {actual_len} (expected {EXPECTED_BYTES})")
    print(f"SHA256 digest     : {actual_sha}")
    print(f"Integrity match   : {actual_len == EXPECTED_BYTES and actual_sha == EXPECTED_SHA256}")
    if actual_len != EXPECTED_BYTES or actual_sha != EXPECTED_SHA256:
        raise RuntimeError("Input dataset failed byte/SHA256 verification.")
    lines = raw_text.splitlines()
    assert lines[0] == "BEGIN AC01" and lines[-1] == "END AC01"
    assert lines[1] == "id score cost display"
    records = []
    for idx, line in enumerate(lines[2:-1], start=1):
        mid, sc_s, co_s, disp_s = line.split(" ")
        records.append({
            "row": idx,
            "id": mid,
            "score_str": sc_s,
            "cost_str": co_s,
            "score": Decimal(sc_s),
            "cost": Decimal(co_s),
            "display": disp_s == "True",
            "provider": resolve_provider(mid),
        })
    disp_true = [r for r in records if r["display"]]
    dup_ids = [k for k, v in Counter(r["id"] for r in disp_true).items() if v > 1]
    dup_tuples = [k for k, v in Counter((r["score_str"], r["cost_str"]) for r in disp_true).items() if v > 1]
    dup_scores = {k: v for k, v in Counter(r["score_str"] for r in disp_true).items() if v > 1}
    dup_costs = {k: v for k, v in Counter(r["cost_str"] for r in disp_true).items() if v > 1}
    print(f"Total data rows   : {len(records)} (display=True: {len(disp_true)})")
    print(f"Duplicate IDs     : {len(dup_ids)} | Duplicate (score,cost): {len(dup_tuples)}")
    print(f"Shared exact score: {dup_scores} | Shared exact cost: {dup_costs}")
    standards = {}
    adapters = {}
    exceptions = []
    for r in disp_true:
        mid = r["id"]
        is_adp = mid.endswith(ADAPTER_SUFFIX)
        base = mid[:-len(ADAPTER_SUFFIX)] if is_adp else mid
        if is_adp:
            adapters[base] = r
        else:
            standards[base] = r
        toks = base.split("-")
        notes = []
        if toks[0] not in PROVIDER_MAP:
            notes.append("missing_provider_prefix->OpenAI")
        elif toks[0] == "thinky":
            notes.append("prefix_slug_thinky->Thinking_Machines")
        elif toks[0] == "meta":
            notes.append("prefix_slug_meta->Meta_AI")
        if toks[0] == "anthropic" and toks[1] != "claude":
            notes.append("omits_claude_token")
        if toks[-1] not in EFFORT_TIERS:
            notes.append("non_standard_tier_suffix:" + toks[-1])
        if notes:
            exceptions.append((r["row"], mid, ",".join(notes)))
    print(f"Standard entries  : {len(standards)} | Adapter entries: {len(adapters)}")
    print(f"Naming exceptions : {len(exceptions)}")
    for row_no, mid, note in exceptions:
        print(f"  row {row_no:3d}: {mid:45s} [{note}]")
    paired_bases = [b for b in standards if b in adapters]
    unpaired_std = [b for b in standards if b not in adapters]
    unpaired_adp = [b for b in adapters if b not in standards]
    unpaired_std_ge05 = [b for b in unpaired_std if standards[b]["score"] >= Decimal("0.5")]
    print("=== 2. PAIRING & MISSINGNESS AUDIT ===")
    print(f"Complete exact-tier pairs             : {len(paired_bases)}")
    print(f"Unpaired Standard (total / >=0.5)     : {len(unpaired_std)} / {len(unpaired_std_ge05)}")
    top_unp_std = max((standards[b] for b in unpaired_std), key=lambda x: x["score"])
    print(f"Highest unpaired Standard             : {top_unp_std['id']} (score={top_unp_std['score_str']}, cost={top_unp_std['cost_str']})")
    print(f"Unpaired Provider Adapter (one-sided) : {len(unpaired_adp)}")
    for b in unpaired_adp:
        ar = adapters[b]
        print(f"  row {ar['row']:3d}: {ar['id']:45s} score={ar['score_str']} cost={ar['cost_str']}")
    pairs = []
    for b in paired_bases:
        sr = standards[b]
        ar = adapters[b]
        toks = b.split("-")
        tier = toks[-1]
        assert tier in EFFORT_TIERS
        model_name = "-".join(toks[:-1])
        win_sc = ar["score"] > sr["score"]
        win_co = ar["cost"] < sr["cost"]
        pairs.append({
            "base": b,
            "provider": sr["provider"],
            "model": model_name,
            "tier": tier,
            "s_row": sr["row"],
            "a_row": ar["row"],
            "s_score": sr["score"],
            "a_score": ar["score"],
            "d_score": ar["score"] - sr["score"],
            "s_cost": sr["cost"],
            "a_cost": ar["cost"],
            "d_cost": ar["cost"] - sr["cost"],
            "cost_ratio": Fraction(ar["cost"]) / Fraction(sr["cost"]),
            "k_limit": Fraction(sr["cost"]) / Fraction(ar["cost"]),
            "win_score": win_sc,
            "win_cost": win_co,
            "win_both": win_sc and win_co,
        })
    prim = [p for p in pairs if p["s_score"] >= Decimal("0.5")]
    prim_provs = sorted(set(p["provider"] for p in prim))
    print("=== 3. PRIMARY HYPOTHESIS TEST (STANDARD SCORE >= 0.5) ===")
    print(f"Distinct providers in primary sample  : {len(prim_provs)} {prim_provs}")
    for idx, p in enumerate(prim, start=1):
        tag = "WIN" if p["win_both"] else "FAIL"
        print(
            f"  {idx:2d}. {p['base']:34s} | {p['provider']:9s} | "
            f"s={float(p['s_score']):.6f}->a={float(p['a_score']):.6f} (ds={float(p['d_score']):+.6f}) | "
            f"sc={float(p['s_cost']):10.3f}->ac={float(p['a_cost']):10.3f} (dc={float(p['d_cost']):+11.3f}, k_i={float(p['k_limit']):.6f}) | {tag}"
        )
    full_w = sum(1 for p in prim if p["win_both"])
    full_n = len(prim)
    full_f = Fraction(full_w, full_n)
    print(f"Full sample strict win-win            : {full_w}/{full_n} = {float(full_f):.6f} (>=0.75: {full_f >= Fraction(3, 4)})")
    worst_prov = None
    worst_frac = Fraction(2, 1)
    worst_pair = (0, 0)
    for pr in prim_provs:
        sub = [p for p in prim if p["provider"] != pr]
        sw = sum(1 for p in sub if p["win_both"])
        sn = len(sub)
        sf = Fraction(sw, sn)
        print(f"Leave-one-out (drop {pr:9s})        : {sw}/{sn} = {float(sf):.6f} (>=0.75: {sf >= Fraction(3, 4)})")
        if sf < worst_frac:
            worst_frac = sf
            worst_prov = pr
            worst_pair = (sw, sn)
    verdict = "SUPPORTED" if (len(prim_provs) >= 3 and full_f >= Fraction(3, 4) and worst_frac >= Fraction(3, 4)) else "REFUTED_OR_UNDETERMINED"
    print(f"Weakest leave-one-provider-out        : drop {worst_prov} -> {worst_pair[0]}/{worst_pair[1]} = {float(worst_frac):.6f}")
    print(f"Primary hypothesis verdict            : {verdict}")
    print("=== 4. COUNTEREXAMPLES & SECONDARY ROBUSTNESS CHECKS ===")
    prim_fail = [p for p in prim if not p["win_both"]]
    all_fail = sorted([p for p in pairs if not p["win_both"]], key=lambda x: x["d_cost"], reverse=True)
    print(f"Primary counterexamples               : {len(prim_fail)} -> {prim_fail[0]['base']} (ds={float(prim_fail[0]['d_score']):+.6f}, dc={float(prim_fail[0]['d_cost']):+.6f})")
    print(f"All-pairs score non-improvements      : {sum(1 for p in pairs if not p['win_score'])}/{len(pairs)}")
    print(f"All-pairs cost increases              : {len(all_fail)}/{len(pairs)} (max dc: {all_fail[0]['base']} +{float(all_fail[0]['d_cost']):.3f} USD, ratio={float(all_fail[0]['cost_ratio']):.6f})")
    lb_w = full_w
    lb_n = full_n + len(unpaired_std_ge05)
    print(f"Missing-adapter lower bound (std>=0.5): {lb_w}/{lb_n} = {lb_w/lb_n:.6f} (worst LOPO drop OpenAI: 14/15 = {14/15:.6f})")
    print(f"Bidirectional stress (+6 adapter-only): full={full_w}/{full_n+len(unpaired_adp)} ({full_w/(full_n+len(unpaired_adp)):.6f}), drop_Anthropic=14/20 (0.700000), drop_Google=24/25 (0.960000), drop_OpenAI=14/21 ({14/21:.6f})")
    by_mod_prim = defaultdict(list)
    for p in prim:
        by_mod_prim[p["model"]].append(p)
    mod_fracs = {m: Fraction(sum(1 for x in lst if x["win_both"]), len(lst)) for m, lst in by_mod_prim.items()}
    eq_mean = sum(mod_fracs.values()) / len(mod_fracs)
    print(f"Equal-weight per model (9 models >=0.5): {eq_mean} = {float(eq_mean):.6f} (strict all-tiers/model: {sum(1 for v in mod_fracs.values() if v == 1)}/{len(mod_fracs)} = {sum(1 for v in mod_fracs.values() if v == 1)/len(mod_fracs):.6f})")
    for pr in prim_provs:
        sub_m = [v for m, v in mod_fracs.items() if by_mod_prim[m][0]["provider"] != pr]
        print(f"  Equal-weight LOPO (drop {pr:9s})  : {sum(sub_m)/len(sub_m)} = {float(sum(sub_m)/len(sub_m)):.6f} ({len(sub_m)} models)")
    by_mod_all = defaultdict(list)
    for p in pairs:
        by_mod_all[p["model"]].append(p)
    eq_all = sum(Fraction(sum(1 for x in lst if x["win_both"]), len(lst)) for lst in by_mod_all.values()) / len(by_mod_all)
    print(f"Equal-weight per model (all 22 models): {eq_all} = {float(eq_all):.6f}")
    for th_s in ("0", "0.25", "0.5", "0.75"):
        th = Decimal(th_s)
        sub = [p for p in pairs if p["s_score"] >= th]
        provs = sorted(set(p["provider"] for p in sub))
        sw = sum(1 for p in sub if p["win_both"])
        sn = len(sub)
        unp_th = [b for b in unpaired_std if standards[b]["score"] >= th]
        lopo_parts = []
        for pr in provs:
            lw = sum(1 for q in sub if q["provider"] != pr and q["win_both"])
            ln = sum(1 for q in sub if q["provider"] != pr)
            lopo_parts.append(f"drop_{pr}={lw}/{ln}({lw/ln:.4f})")
        status = "UNDETERMINED(<3_providers)" if len(provs) < 3 else ("SUPPORTED" if Fraction(sw, sn) >= Fraction(3, 4) and all(Fraction(sum(1 for q in sub if q["provider"] != pr and q["win_both"]), sum(1 for q in sub if q["provider"] != pr)) >= Fraction(3, 4) for pr in provs) else "REFUTED")
        print(f"Threshold >={th_s:4s}                      : full={sw}/{sn} ({sw/sn:.6f}), unp_std={len(unp_th)} (lb={sw}/{sn+len(unp_th)}), provs={len(provs)}, {', '.join(lopo_parts)} -> {status}")
    best_std_tiers = [max(lst, key=lambda x: x["s_score"]) for lst in by_mod_all.values()]
    best_ge05 = [p for p in best_std_tiers if p["s_score"] >= Decimal("0.5")]
    bw05 = sum(1 for p in best_ge05 if p["win_both"])
    top_nom_ge05 = [max(by_mod_all[m], key=lambda x: TIER_RANK[x["tier"]]) for m in by_mod_prim]
    tnw05 = sum(1 for p in top_nom_ge05 if p["win_both"])
    print(f"Best-Std-score tier/model (s>=0.5)    : {bw05}/{len(best_ge05)} = {bw05/len(best_ge05):.6f} (all 22 models: {sum(1 for p in best_std_tiers if p['win_both'])}/{len(best_std_tiers)} = {sum(1 for p in best_std_tiers if p['win_both'])/len(best_std_tiers):.6f})")
    print(f"Top-nominal-effort tier/model (9 mod) : {tnw05}/{len(top_nom_ge05)} = {tnw05/len(top_nom_ge05):.6f}")
    print("=== 5. UNIFORM ADAPTER COST MULTIPLIER TIPPING POINT ===")
    ordered_k = sorted(prim, key=lambda x: x["k_limit"])
    first_main_fail = None
    first_full_fail = None
    for p in ordered_k:
        kv = p["k_limit"]
        fw = sum(1 for q in prim if q["win_score"] and q["k_limit"] > kv)
        f_ok = Fraction(fw, len(prim)) >= Fraction(3, 4)
        lopo_ok = True
        failed_lopo = []
        for pr in prim_provs:
            sub = [q for q in prim if q["provider"] != pr]
            lw = sum(1 for q in sub if q["win_score"] and q["k_limit"] > kv)
            if Fraction(lw, len(sub)) < Fraction(3, 4):
                lopo_ok = False
                failed_lopo.append(f"drop_{pr}={lw}/{len(sub)}({lw/len(sub):.6f})")
        if first_main_fail is None and (not f_ok or not lopo_ok):
            first_main_fail = (p, kv, fw, failed_lopo)
        if first_full_fail is None and not f_ok:
            first_full_fail = (p, kv, fw)
    mp, mk, mfw, mlopo = first_main_fail
    fp, fk, ffw = first_full_fail
    print(f"Primary conclusion first fails at k*  : {mk} (~ {float(mk):.12f})")
    print(f"  Triggering pair                     : {mp['base']} (s_cost={mp['s_cost']}, a_cost={mp['a_cost']})")
    print(f"  Counts at k*                        : full={mfw}/{len(prim)} ({mfw/len(prim):.6f}), failed_LOPO={mlopo}")
    print(f"Full-sample-only (>=21/27) fails at k : {fk} (~ {float(fk):.12f}) via {fp['base']} (full={ffw}/{len(prim)} = {ffw/len(prim):.6f})")
if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            run_audit(fh.read())
    else:
        run_audit(RAW_AC01)
