#!/usr/bin/env python3
"""Offline exact-decimal verification for Research AC02 / 01 (ARC-AGI-3 Semi-Private)."""

from collections import defaultdict
import csv
from decimal import Decimal, getcontext
from fractions import Fraction
import hashlib
import io
import sys

getcontext().prec = 60

SOURCE_HTML_SHA256 = "296a377fcc5e89364bb712b66254221ae3fb573f5872c6dcabd377a0a53dbcae"
FROZEN_TSV_SHA256 = "eab4264e456f13811b945d5e81dc426756d30ee76799bc5ca74366de60ebeac6"
ADAPTER_SUFFIX = "-provider-adapter"
GAIN_THRESHOLD = Fraction(1, 10)
BUDGET_CAP_RATIO = Fraction(1, 2)

RAW_TSV_LINES = (
    "provider\tgroup\tname\tdate\teffort\tmodelId\tscore\tcost",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tMax\tanthropic-claude-opus-5-6-max\t0.8141677989549532\t9104.567808",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tMax\tanthropic-claude-opus-5-6-max-provider-adapter\t1\t7696.778788",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tXHigh\tanthropic-claude-opus-5-6-xhigh\t0.8656391176999826\t12008.189452",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tXHigh\tanthropic-claude-opus-5-6-xhigh-provider-adapter\t1\t7612.660688",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tHigh\tanthropic-claude-opus-5-6-high\t0.808102745242983\t12190.1192",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tHigh\tanthropic-claude-opus-5-6-high-provider-adapter\t0.9868677256999056\t7636.128124",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tMedium\tanthropic-claude-opus-5-6-medium\t0.7931214766519133\t12181.872632",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tMedium\tanthropic-claude-opus-5-6-medium-provider-adapter\t0.9780935924972666\t7838.996044",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tLow\tanthropic-claude-opus-5-6-low\t0.7663845048006752\t15108.565348",
    "Anthropic\tanthropic-claude-opus-5-6\tClaude Opus 5.6\t2026-12-21\tLow\tanthropic-claude-opus-5-6-low-provider-adapter\t0.9913124749851828\t8683.9695",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tMax\tanthropic-claude-sonnet-5-6-max\t0.63725041489134\t5448.822888",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tMax\tanthropic-claude-sonnet-5-6-max-provider-adapter\t0.9071781099180104\t5403.651358",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tXHigh\tanthropic-claude-sonnet-5-6-xhigh\t0.7069722289548804\t7231.418154",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tXHigh\tanthropic-claude-sonnet-5-6-xhigh-provider-adapter\t0.927572990427837\t5823.275952",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tHigh\tanthropic-claude-sonnet-5-6-high\t0.6386837119459974\t8174.978944",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tHigh\tanthropic-claude-sonnet-5-6-high-provider-adapter\t0.8588627972375655\t6562.189112",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tMedium\tanthropic-claude-sonnet-5-6-medium\t0.4374930795930363\t10423.084494",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tMedium\tanthropic-claude-sonnet-5-6-medium-provider-adapter\t0.8259545985112664\t6362.139012",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tLow\tanthropic-claude-sonnet-5-6-low\t0.2120214358296489\t9346.004594",
    "Anthropic\tanthropic-claude-sonnet-5-6\tClaude Sonnet 5.6\t2026-12-21\tLow\tanthropic-claude-sonnet-5-6-low-provider-adapter\t0.6147042942635684\t9657.291922",
    "DeepSeek\tdeepseek-v4-1-flash-1214\tDeepSeek V4.1 Flash 1214\t2026-12-14\tMax\tdeepseek-v4-1-flash-1214-max\t0.012274009840968304\t902.694343",
    "DeepSeek\tdeepseek-v4-1-flash-1214\tDeepSeek V4.1 Flash 1214\t2026-12-14\tMax\tdeepseek-v4-1-flash-1214-max-provider-adapter\t0.1611517222465182\t1230.3796145",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tMax\topenai-gpt-6-3-astra-max\t0.8295811178325334\t22137.868216",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tMax\topenai-gpt-6-3-astra-max-provider-adapter\t1\t12994.459952",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tXHigh\topenai-gpt-6-3-astra-xhigh\t0.7340443956268825\t32541.768128",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tXHigh\topenai-gpt-6-3-astra-xhigh-provider-adapter\t1\t12862.64244",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tHigh\topenai-gpt-6-3-astra-high\t0.7067588595362526\t29788.173728",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tHigh\topenai-gpt-6-3-astra-high-provider-adapter\t1\t13461.280624",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tMedium\topenai-gpt-6-3-astra-medium\t0.613780402654342\t33314.235568",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tMedium\topenai-gpt-6-3-astra-medium-provider-adapter\t0.9875231222437352\t16232.111448",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tLow\topenai-gpt-6-3-astra-low\t0.46420054558995977\t41242.703056",
    "OpenAI\topenai-gpt-6-3-astra\tGPT-6.3 Astra\t2026-12-11\tLow\topenai-gpt-6-3-astra-low-provider-adapter\t0.8515044207515381\t25992.1138",
    "ARC Prize 2026\tKaggle\tTufa Labs\t2026-12-04\t\u2014\ttufa-labs-2026\t0.7256\t12.105",
    "Google\tgoogle-gemini-4-neon\tGemini 4 Neon\t2026-11-18\tXHigh\tgoogle-gemini-4-neon-xhigh-provider-adapter\t0.9832698074933772\t7189.121817",
    "Google\tgoogle-gemini-4-neon\tGemini 4 Neon\t2026-11-18\tHigh\tgoogle-gemini-4-neon-high-provider-adapter\t0.9740739621807138\t7015.742895",
    "Google\tgoogle-gemini-4-neon\tGemini 4 Neon\t2026-11-18\tMedium\tgoogle-gemini-4-neon-medium-provider-adapter\t0.9431370744447376\t9170.439417",
    "Google\tgoogle-gemini-4-neon\tGemini 4 Neon\t2026-11-18\tLow\tgoogle-gemini-4-neon-low-provider-adapter\t0.9006292967506553\t10183.949499",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tMax\topenai-gpt-6-2-astra-max\t0.7030613806710849\t29505.9172",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tMax\topenai-gpt-6-2-astra-max-provider-adapter\t0.9980414425292128\t12978.126408",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tXHigh\topenai-gpt-6-2-astra-xhigh\t0.5651331665739736\t35382.147904",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tXHigh\topenai-gpt-6-2-astra-xhigh-provider-adapter\t1\t13357.551688",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tHigh\topenai-gpt-6-2-astra-high\t0.5799685677649193\t37525.414192",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tHigh\topenai-gpt-6-2-astra-high-provider-adapter\t0.9979754933183766\t14019.11812",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tMedium\topenai-gpt-6-2-astra-medium\t0.4400424706195825\t36539.140704",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tMedium\topenai-gpt-6-2-astra-medium-provider-adapter\t0.9779171387477072\t16853.008448",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tLow\topenai-gpt-6-2-astra-low\t0.38734558170278127\t37823.536328",
    "OpenAI\topenai-gpt-6-2-astra\tGPT-6.2 Astra\t2026-11-17\tLow\topenai-gpt-6-2-astra-low-provider-adapter\t0.950948979094822\t24571.782096",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tMax\topenai-gpt-6-2-sol-max\t0.5492668909755776\t6597.556282",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tMax\topenai-gpt-6-2-sol-max-provider-adapter\t0.9820880465421103\t4565.144572",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tXHigh\topenai-gpt-6-2-sol-xhigh\t0.40122897675400504\t8884.875094",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tXHigh\topenai-gpt-6-2-sol-xhigh-provider-adapter\t0.973711845954669\t4722.59962",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tHigh\topenai-gpt-6-2-sol-high\t0.31106769205634743\t10491.19727",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tHigh\topenai-gpt-6-2-sol-high-provider-adapter\t0.9006104570787179\t5676.206808",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tMedium\topenai-gpt-6-2-sol-medium\t0.22051606320371117\t9573.919014",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tMedium\topenai-gpt-6-2-sol-medium-provider-adapter\t0.8475988070307785\t6999.290776",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tLow\topenai-gpt-6-2-sol-low\t0.08167696285954355\t7824.26502",
    "OpenAI\topenai-gpt-6-2-sol\tGPT-6.2 Sol\t2026-11-17\tLow\topenai-gpt-6-2-sol-low-provider-adapter\t0.5441425541900783\t7721.01974",
    "Google\tgoogle-gemini-4-carbon\tGemini 4 Carbon\t2026-11-10\tHigh\tgoogle-gemini-4-carbon-high-provider-adapter\t0.968534347820933\t4350.030428",
    "Google\tgoogle-gemini-4-carbon\tGemini 4 Carbon\t2026-11-10\tMedium\tgoogle-gemini-4-carbon-medium\t0.6385513762054875\t7179.739444",
    "Google\tgoogle-gemini-4-carbon\tGemini 4 Carbon\t2026-11-10\tMedium\tgoogle-gemini-4-carbon-medium-provider-adapter\t0.9908609363503958\t4559.504952",
    "Google\tgoogle-gemini-4-carbon\tGemini 4 Carbon\t2026-11-10\tLow\tgoogle-gemini-4-carbon-low\t0.6512438170484839\t7244.278346",
    "Google\tgoogle-gemini-4-carbon\tGemini 4 Carbon\t2026-11-10\tLow\tgoogle-gemini-4-carbon-low-provider-adapter\t0.9767564591258026\t4350.873732",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tMax\tanthropic-claude-fable-5-2-max\t0.6566315458367342\t17140.981048",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tMax\tanthropic-claude-fable-5-2-max-provider-adapter\t0.94902914154632\t17875.843416",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tXHigh\tanthropic-claude-fable-5-2-xhigh\t0.8116735755134872\t21948.827296",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tXHigh\tanthropic-claude-fable-5-2-xhigh-provider-adapter\t0.9726502218429084\t18251.683872",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tHigh\tanthropic-claude-fable-5-2-high\t0.7926322871141722\t25173.93652",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tHigh\tanthropic-claude-fable-5-2-high-provider-adapter\t0.977223543562379\t18624.910248",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tMedium\tanthropic-claude-fable-5-2-medium\t0.733178737634262\t29034.482504",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tMedium\tanthropic-claude-fable-5-2-medium-provider-adapter\t0.9678799198029344\t21662.29024",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tLow\tanthropic-claude-fable-5-2-low\t0.5199995610096355\t34906.927208",
    "Anthropic\tanthropic-claude-fable-5-2\tClaude Fable 5.2\t2026-11-09\tLow\tanthropic-claude-fable-5-2-low-provider-adapter\t0.9231126122874208\t27377.330144",
    "Thinking Machines\tthinky-inkling-2-small\tInkling 2 Small\t2026-11-05\tXHigh\tthinky-inkling-2-small-xhigh\t0.0029737015907801987\t857.9235358",
    "Thinking Machines\tthinky-inkling-2-small\tInkling 2 Small\t2026-11-05\tXHigh\tthinky-inkling-2-small-xhigh-provider-adapter\t0.02553132102246083\t703.9424885",
    "Inception\tinception-mercury-3-preview\tMercury 3 Preview\t2026-10-19\tHigh\tinception-mercury-3-preview-high\t0.001096561642210538\t332.57656475",
    "Inception\tinception-mercury-3-preview\tMercury 3 Preview\t2026-10-19\tHigh\tinception-mercury-3-preview-high-provider-adapter\t0.0016629843976850851\t299.174967",
    "DeepSeek\tdeepseek-v4-1-flash-1017\tDeepSeek V4.1 Flash 1017\t2026-10-17\tMax\tdeepseek-v4-1-flash-1017-max\t0.0021958291788019067\t1003.869633",
    "DeepSeek\tdeepseek-v4-1-flash-1017\tDeepSeek V4.1 Flash 1017\t2026-10-17\tMax\tdeepseek-v4-1-flash-1017-max-provider-adapter\t0.058082710084347296\t1179.1379751",
    "Meta AI\tmeta-muse-spark-open\tMuse Spark Open\t2026-10-15\tXHigh\tmeta-muse-spark-open-xhigh\t0.0013621973920554635\t3908.42107525",
    "Meta AI\tmeta-muse-spark-open\tMuse Spark Open\t2026-10-15\tXHigh\tmeta-muse-spark-open-xhigh-provider-adapter\t0.004179823483426319\t2995.96480425",
    "Google\tgoogle-gemini-4-argon\tGemini 4 Argon\t2026-10-13\tHigh\tgoogle-gemini-4-argon-high-provider-adapter\t0.9730432688837198\t4625.84128",
    "Google\tgoogle-gemini-4-argon\tGemini 4 Argon\t2026-10-13\tMedium\tgoogle-gemini-4-argon-medium\t0.46265668402958576\t6179.253994",
    "Google\tgoogle-gemini-4-argon\tGemini 4 Argon\t2026-10-13\tMedium\tgoogle-gemini-4-argon-medium-provider-adapter\t0.9734489041681532\t4981.202062",
    "Google\tgoogle-gemini-4-argon\tGemini 4 Argon\t2026-10-13\tLow\tgoogle-gemini-4-argon-low\t0.4979401633943577\t5820.531006",
    "Google\tgoogle-gemini-4-argon\tGemini 4 Argon\t2026-10-13\tLow\tgoogle-gemini-4-argon-low-provider-adapter\t0.974591718377776\t4770.148614",
    "Anthropic\tanthropic-claude-haiku-5-5\tClaude Haiku 5.5\t2026-10-07\tMax\tanthropic-claude-haiku-5-5-max\t0.004513711877557703\t388.1060053",
    "Anthropic\tanthropic-claude-haiku-5-5\tClaude Haiku 5.5\t2026-10-07\tMax\tanthropic-claude-haiku-5-5-max-provider-adapter\t0.02819365772805844\t437.1406743",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tMax\topenai-gpt-6-1-sol-max\t0.5272904006820879\t7632.480056",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tMax\topenai-gpt-6-1-sol-max-provider-adapter\t0.9617739071933946\t3816.796008",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tXHigh\topenai-gpt-6-1-sol-xhigh\t0.3992932040733721\t9104.425822",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tXHigh\topenai-gpt-6-1-sol-xhigh-provider-adapter\t0.9637493342875182\t4360.206418",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tHigh\topenai-gpt-6-1-sol-high\t0.2671728484425706\t9757.61782",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tHigh\topenai-gpt-6-1-sol-high-provider-adapter\t0.9499362560053226\t5403.981038",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tMedium\topenai-gpt-6-1-sol-medium\t0.10568764673656196\t7369.782166",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tMedium\topenai-gpt-6-1-sol-medium-provider-adapter\t0.91023461020953\t5834.913158",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tLow\topenai-gpt-6-1-sol-low\t0.039243846587314175\t7110.559762",
    "OpenAI\topenai-gpt-6-1-sol\tGPT-6.1 Sol\t2026-09-29\tLow\topenai-gpt-6-1-sol-low-provider-adapter\t0.8278706730491691\t6622.199092",
    "Anthropic\tanthropic-claude-sonnet-5-5\tClaude Sonnet 5.5\t2026-09-28\tXHigh\tanthropic-claude-sonnet-5-5-xhigh\t0.24310408006681433\t7394.466286",
    "Anthropic\tanthropic-claude-sonnet-5-5\tClaude Sonnet 5.5\t2026-09-28\tXHigh\tanthropic-claude-sonnet-5-5-xhigh-provider-adapter\t0.7244170308802806\t8169.902276",
    "Anthropic\tanthropic-claude-sonnet-5-5\tClaude Sonnet 5.5\t2026-09-28\tHigh\tanthropic-claude-sonnet-5-5-high\t0.01203076515291301\t5487.227968",
    "Anthropic\tanthropic-claude-sonnet-5-5\tClaude Sonnet 5.5\t2026-09-28\tHigh\tanthropic-claude-sonnet-5-5-high-provider-adapter\t0.35476646015351954\t10244.13243",
    "Anthropic\tanthropic-claude-sonnet-5-5\tClaude Sonnet 5.5\t2026-09-28\tMedium\tanthropic-claude-sonnet-5-5-medium\t0.003961083341784243\t4839.68249",
    "Anthropic\tanthropic-claude-sonnet-5-5\tClaude Sonnet 5.5\t2026-09-28\tMedium\tanthropic-claude-sonnet-5-5-medium-provider-adapter\t0.04887554909249331\t5250.163516",
    "Anthropic\tanthropic-claude-sonnet-5-5\tClaude Sonnet 5.5\t2026-09-28\tLow\tanthropic-claude-sonnet-5-5-low\t0.004047513036164488\t4756.680228",
    "Anthropic\tanthropic-claude-sonnet-5-5\tClaude Sonnet 5.5\t2026-09-28\tLow\tanthropic-claude-sonnet-5-5-low-provider-adapter\t0.006244567651378714\t4796.883118",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tMax\topenai-gpt-6-sol-max\t0.04623568186131146\t5554.493172",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tMax\topenai-gpt-6-sol-max-provider-adapter\t0.23028056734101496\t8721.949674",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tXHigh\topenai-gpt-6-sol-xhigh\t0.017976269602783517\t5105.623836",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tXHigh\topenai-gpt-6-sol-xhigh-provider-adapter\t0.09453334058864572\t6906.642396",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tHigh\topenai-gpt-6-sol-high\t0.00899438991115236\t5072.447082",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tHigh\topenai-gpt-6-sol-high-provider-adapter\t0.058556637605790184\t5908.428836",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tMedium\topenai-gpt-6-sol-medium\t0.00418612306617149\t4863.795116",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tMedium\topenai-gpt-6-sol-medium-provider-adapter\t0.04930246053628116\t5889.174868",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tLow\topenai-gpt-6-sol-low\t0.0012649234250931634\t4752.004208",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tLow\topenai-gpt-6-sol-low-provider-adapter\t0.017619154311646183\t4745.286212",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tNone\topenai-gpt-6-sol-none\t0.0028377423506430063\t4655.549962",
    "OpenAI\topenai-gpt-6-sol\tGPT-6 Sol\t2026-09-22\tNone\topenai-gpt-6-sol-none-provider-adapter\t0.012059164341155284\t4233.770312",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tMax\topenai-gpt-6-luna-max\t0.001036099776031956\t262.2377791",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tMax\topenai-gpt-6-luna-max-provider-adapter\t0.0058683868915549685\t237.1428722",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tXHigh\topenai-gpt-6-luna-xhigh\t0.0016413333960356602\t262.6844075",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tXHigh\topenai-gpt-6-luna-xhigh-provider-adapter\t0.005072886313635385\t223.1720005",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tHigh\topenai-gpt-6-luna-high\t0.0018024216987988248\t255.9792891",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tHigh\topenai-gpt-6-luna-high-provider-adapter\t0.0037847731587690087\t223.8952866",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tMedium\topenai-gpt-6-luna-medium\t0.0019415284639354709\t241.2797313",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tMedium\topenai-gpt-6-luna-medium-provider-adapter\t0.003161200923817726\t213.7199594",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tLow\topenai-gpt-6-luna-low\t0.0003291205821227175\t228.8330075",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tLow\topenai-gpt-6-luna-low-provider-adapter\t0.002374807559887363\t214.2910901",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tNone\topenai-gpt-6-luna-none\t0.0002791945504283949\t229.771042",
    "OpenAI\topenai-gpt-6-luna\tGPT-6 Luna\t2026-09-22\tNone\topenai-gpt-6-luna-none-provider-adapter\t0.00046440444355949666\t205.0317159",
    "xAI\txai-grok-4-7\tGrok 4.7\t2026-09-21\tXHigh\txai-grok-4-7-xhigh\t0.01816252653663704\t2731.577506",
    "xAI\txai-grok-4-7\tGrok 4.7\t2026-09-21\tXHigh\txai-grok-4-7-xhigh-provider-adapter\t0.0701648689583893\t4575.921274",
    "xAI\txai-grok-4-7\tGrok 4.7\t2026-09-21\tHigh\txai-grok-4-7-high\t0.017332202934667685\t3741.649478",
    "xAI\txai-grok-4-7\tGrok 4.7\t2026-09-21\tHigh\txai-grok-4-7-high-provider-adapter\t0.10047981644646996\t4773.782536",
    "xAI\txai-grok-4-7\tGrok 4.7\t2026-09-21\tMedium\txai-grok-4-7-medium\t0.017056643767835524\t3795.49477",
    "xAI\txai-grok-4-7\tGrok 4.7\t2026-09-21\tMedium\txai-grok-4-7-medium-provider-adapter\t0.08373637088154913\t5059.930398",
    "xAI\txai-grok-4-7\tGrok 4.7\t2026-09-21\tLow\txai-grok-4-7-low\t0.0024696281908456537\t4814.88162",
    "xAI\txai-grok-4-7\tGrok 4.7\t2026-09-21\tLow\txai-grok-4-7-low-provider-adapter\t0.007739582026314942\t5753.573154",
    "DeepSeek\tdeepseek-v4-1-flash\tDeepSeek V4.1 Flash\t2026-09-10\tMax\tdeepseek-v4-1-flash-max\t0.008516646657220222\t1164.9106122",
    "DeepSeek\tdeepseek-v4-1-flash\tDeepSeek V4.1 Flash\t2026-09-10\tMax\tdeepseek-v4-1-flash-max-provider-adapter\t0.026843916288028565\t1309.4644137",
    "DeepSeek\tdeepseek-v4-1-flash\tDeepSeek V4.1 Flash\t2026-09-10\tHigh\tdeepseek-v4-1-flash-high\t0.004846664966204641\t1005.7964823",
    "DeepSeek\tdeepseek-v4-1-flash\tDeepSeek V4.1 Flash\t2026-09-10\tHigh\tdeepseek-v4-1-flash-high-provider-adapter\t0.031518486978853844\t1021.5134985",
    "DeepSeek\tdeepseek-v4-1-flash\tDeepSeek V4.1 Flash\t2026-09-10\tLow\tdeepseek-v4-1-flash-low\t0.0034514247315937177\t820.6333452",
    "DeepSeek\tdeepseek-v4-1-flash\tDeepSeek V4.1 Flash\t2026-09-10\tLow\tdeepseek-v4-1-flash-low-provider-adapter\t0.03264386796625269\t878.0226015",
    "DeepSeek\tdeepseek-v4-1-flash\tDeepSeek V4.1 Flash\t2026-09-10\tNone\tdeepseek-v4-1-flash-none\t0.003431694493873915\t734.7252066",
    "DeepSeek\tdeepseek-v4-1-flash\tDeepSeek V4.1 Flash\t2026-09-10\tNone\tdeepseek-v4-1-flash-none-provider-adapter\t0.004830935313474596\t648.4115616",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tMax\topenai-gpt-6-astra-max\t0.6274753646565006\t27045.65234",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tMax\topenai-gpt-6-astra-max-provider-adapter\t0.9855074288592294\t17331.95327",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tXHigh\topenai-gpt-6-astra-xhigh\t0.5934295409146058\t37317.38768",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tXHigh\topenai-gpt-6-astra-xhigh-provider-adapter\t0.9844155844155844\t18147.19112",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tHigh\topenai-gpt-6-astra-high\t0.5481905163612233\t40704.72283",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tHigh\topenai-gpt-6-astra-high-provider-adapter\t0.99945712321257\t18816.63138",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tMedium\topenai-gpt-6-astra-medium\t0.38587574497337834\t48090.34599",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tMedium\topenai-gpt-6-astra-medium-provider-adapter\t0.9843861309255744\t19284.776630000004",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tLow\topenai-gpt-6-astra-low\t0.17452190401133807\t38166.4703",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tLow\topenai-gpt-6-astra-low-provider-adapter\t0.9802838165829648\t21297.92231",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tNone\topenai-gpt-6-astra-none\t0.3517788031742398\t49791.11317",
    "OpenAI\topenai-gpt-6-astra\tGPT-6 Astra\t2026-09-02\tNone\topenai-gpt-6-astra-none-provider-adapter\t0.967202183178553\t23456.66394",
    "Google\tgoogle-gemini-3-8-flash\tGemini 3.8 Flash\t2026-09-02\tHigh\tgoogle-gemini-3-8-flash-high\t0.1036627922392312\t4398.2756895",
    "Google\tgoogle-gemini-3-8-flash\tGemini 3.8 Flash\t2026-09-02\tHigh\tgoogle-gemini-3-8-flash-high-provider-adapter\t0.35004243350752434\t4521.7983525",
    "Google\tgoogle-gemini-3-8-flash\tGemini 3.8 Flash\t2026-09-02\tMedium\tgoogle-gemini-3-8-flash-medium\t0.039878093830617266\t2727.66378825",
    "Google\tgoogle-gemini-3-8-flash\tGemini 3.8 Flash\t2026-09-02\tMedium\tgoogle-gemini-3-8-flash-medium-provider-adapter\t0.24202718056957023\t3826.20432375",
    "Google\tgoogle-gemini-3-8-flash\tGemini 3.8 Flash\t2026-09-02\tLow\tgoogle-gemini-3-8-flash-low\t0.059895604936972165\t2669.05677675",
    "Google\tgoogle-gemini-3-8-flash\tGemini 3.8 Flash\t2026-09-02\tLow\tgoogle-gemini-3-8-flash-low-provider-adapter\t0.15071935405559647\t3158.10841125",
    "xAI\txai-grok-4-6\tGrok 4.6\t2026-08-12\tXHigh\txai-grok-4-6-xhigh\t0.02112130986807145\t5475.336144",
    "Anthropic\tanthropic-claude-opus-5\tClaude Opus 5\t2026-07-24\tHigh\tanthropic-claude-opus-5-high\t0.30156538387155934\t20657.36924",
    "xAI\txai-grok-4-5\tGrok 4.5\t2026-07-16\tHigh\txai-grok-4-5-high\t0.003002070961737405\t6892.87",
    "xAI\txai-grok-4-5\tGrok 4.5\t2026-07-16\tMedium\txai-grok-4-5-medium\t0.003215866111766871\t8525.307572",
    "xAI\txai-grok-4-5\tGrok 4.5\t2026-07-16\tLow\txai-grok-4-5-low\t0.0026188830234283996\t8747.541894",
    "OpenAI\topenai-gpt-5-6-sol\tGPT-5.6 Sol\t2026-07-09\tMax\topenai-gpt-5-6-sol-max\t0.07777408527015035\t25064.114815",
    "OpenAI\topenai-gpt-5-6-sol\tGPT-5.6 Sol\t2026-07-09\tXHigh\topenai-gpt-5-6-sol-xhigh\t0.06990317078836578\t19850.215495",
    "OpenAI\topenai-gpt-5-6-sol\tGPT-5.6 Sol\t2026-07-09\tHigh\topenai-gpt-5-6-sol-high\t0.021460838790399953\t15176.06685",
    "OpenAI\topenai-gpt-5-6-sol\tGPT-5.6 Sol\t2026-07-09\tMedium\topenai-gpt-5-6-sol-medium\t0.010661774663448803\t12971.169665",
    "OpenAI\topenai-gpt-5-6-sol\tGPT-5.6 Sol\t2026-07-09\tLow\topenai-gpt-5-6-sol-low\t0.0032849545676660753\t12805.599455",
    "OpenAI\topenai-gpt-5-6-terra\tGPT-5.6 Terra\t2026-07-09\tMax\topenai-gpt-5-6-terra-max\t0.008000407331581014\t7918.3147575",
    "OpenAI\topenai-gpt-5-6-terra\tGPT-5.6 Terra\t2026-07-09\tXHigh\topenai-gpt-5-6-terra-xhigh\t0.006498360342983765\t6804.0417725",
    "OpenAI\topenai-gpt-5-6-terra\tGPT-5.6 Terra\t2026-07-09\tHigh\topenai-gpt-5-6-terra-high\t0.004863905730529557\t5881.3865325",
    "OpenAI\topenai-gpt-5-6-terra\tGPT-5.6 Terra\t2026-07-09\tMedium\topenai-gpt-5-6-terra-medium\t0.000818256626517851\t5895.3054625",
    "OpenAI\topenai-gpt-5-6-terra\tGPT-5.6 Terra\t2026-07-09\tLow\topenai-gpt-5-6-terra-low\t0.00013852813852813857\t5068.4817075",
    "OpenAI\topenai-gpt-5-6-luna\tGPT-5.6 Luna\t2026-07-09\tMax\topenai-gpt-5-6-luna-max\t0.001807087271702656\t3189.415171",
    "OpenAI\topenai-gpt-5-6-luna\tGPT-5.6 Luna\t2026-07-09\tXHigh\topenai-gpt-5-6-luna-xhigh\t0.00022020036058452097\t2801.589938",
    "OpenAI\topenai-gpt-5-6-luna\tGPT-5.6 Luna\t2026-07-09\tHigh\topenai-gpt-5-6-luna-high\t0.0010083428791199062\t2482.436957",
    "OpenAI\topenai-gpt-5-6-luna\tGPT-5.6 Luna\t2026-07-09\tMedium\topenai-gpt-5-6-luna-medium\t0.0017316017316017316\t2379.133944",
    "OpenAI\topenai-gpt-5-6-luna\tGPT-5.6 Luna\t2026-07-09\tLow\topenai-gpt-5-6-luna-low\t0.0017093588898407456\t2307.492141",
    "Anthropic\tanthropic-opus-4-8\tClaude Opus 4.8\t2026-06-01\tHigh\tanthropic-opus-4-8-high\t0.0152\t10000",
    "OpenAI\topenai-gpt-5-5-2026-04-23-thinking\tGPT-5.5\t2026-04-23\tHigh\topenai-gpt-5-5-2026-04-23-high\t0.004318206449897001\t10000",
    "Anthropic\tanthropic-opus-4-7\tClaude Opus 4.7\t2026-04-16\tHigh\tanthropic-opus-4-7-high\t0.0018010126011146382\t10000",
    "OpenAI\tgpt-5-4\tGPT-5.4\t2026-03-05\tHigh\tgpt-5-4-high\t0.0021\t5187.41",
    "xAI\txai-grok-4-20-beta-0309-reasoning\tGrok 4.20 (Beta Reasoning)\t2026-03-05\t\u2014\txai-grok-4-20-beta-0309-reasoning\t0.0008658008658008658\t3775",
    "Google\tgoogle-gemini-3-1-pro-preview\tGemini 3.1 Pro (Preview)\t2026-03-05\t\u2014\tgoogle-gemini-3-1-pro-preview\t0.0042\t2213.53",
    "Anthropic\tanthropic-opus-4-6-max-effort\tClaude Opus 4.6\t2026-02-05\tMax\tanthropic-opus-4-6-max-effort\t0.0051\t8866.2",
)


def frac_to_dec_str(val: Fraction, places: int = 12) -> str:
    scaled = (Decimal(val.numerator) / Decimal(val.denominator)).quantize(
        Decimal(10) ** (-places)
    )
    return f"{scaled:.{places}f}"


def pick_best(candidates: list[dict]) -> dict:
    return min(candidates, key=lambda r: (-r["score_f"], r["cost_f"], r["modelId"]))


def load_rows() -> tuple[list[dict], str]:
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            raw_text = fh.read()
        if not raw_text.endswith("\n"):
            raw_text += "\n"
    else:
        raw_text = "\n".join(RAW_TSV_LINES) + "\n"
    digest = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
    parsed = []
    reader = csv.DictReader(io.StringIO(raw_text), delimiter="\t")
    for row in reader:
        score_d = Decimal(row["score"])
        cost_d = Decimal(row["cost"])
        parsed.append(
            {
                "provider": row["provider"],
                "group": row["group"],
                "name": row["name"],
                "date": row["date"],
                "effort": row["effort"],
                "modelId": row["modelId"],
                "score_str": row["score"],
                "cost_str": row["cost"],
                "score_d": score_d,
                "cost_d": cost_d,
                "score_f": Fraction(score_d),
                "cost_f": Fraction(cost_d),
                "is_adapter": row["modelId"].endswith(ADAPTER_SUFFIX),
            }
        )
    return parsed, digest


def evaluate_model(
    key: tuple[str, str, str],
    std_rows: list[dict],
    adp_rows: list[dict],
    budget_mult: Fraction = BUDGET_CAP_RATIO,
    gain_req: Fraction = GAIN_THRESHOLD,
    adp_price_factor: Fraction = Fraction(1, 1),
) -> dict:
    best_std = pick_best(std_rows)
    cap_f = best_std["cost_f"] * budget_mult
    affordable = [
        r for r in adp_rows if (r["cost_f"] * adp_price_factor) <= cap_f
    ]
    best_aff = None
    if affordable:
        best_aff = min(
            affordable,
            key=lambda r: (
                -r["score_f"],
                r["cost_f"] * adp_price_factor,
                r["modelId"],
            ),
        )
    delta_f = None
    cost_ratio_f = None
    passed = False
    if best_aff is not None:
        delta_f = best_aff["score_f"] - best_std["score_f"]
        cost_ratio_f = (best_aff["cost_f"] * adp_price_factor) / best_std["cost_f"]
        passed = delta_f >= gain_req

    qual_gain = [
        r for r in adp_rows if (r["score_f"] - best_std["score_f"]) >= gain_req
    ]
    if qual_gain:
        cheapest_qual = min(
            qual_gain,
            key=lambda r: (
                r["cost_f"] * adp_price_factor,
                -r["score_f"],
                r["modelId"],
            ),
        )
        min_mult_f = (cheapest_qual["cost_f"] * adp_price_factor) / best_std["cost_f"]
        min_mult_id = cheapest_qual["modelId"]
    else:
        min_mult_f = None
        min_mult_id = None

    cheapest_any = min(
        adp_rows,
        key=lambda r: (r["cost_f"] * adp_price_factor, -r["score_f"], r["modelId"]),
    )
    min_any_ratio_f = (cheapest_any["cost_f"] * adp_price_factor) / best_std["cost_f"]
    best_uncon = pick_best(adp_rows)
    max_uncon_delta_f = best_uncon["score_f"] - best_std["score_f"]
    near_ceiling = (Fraction(1, 1) - best_std["score_f"]) < gain_req

    return {
        "key": key,
        "group": std_rows[0]["group"],
        "best_std": best_std,
        "cap_f": cap_f,
        "affordable_count": len(affordable),
        "best_aff": best_aff,
        "delta_f": delta_f,
        "cost_ratio_f": cost_ratio_f,
        "passed": passed,
        "min_mult_f": min_mult_f,
        "min_mult_id": min_mult_id,
        "min_any_ratio_f": min_any_ratio_f,
        "cheapest_any_id": cheapest_any["modelId"],
        "max_uncon_delta_f": max_uncon_delta_f,
        "best_uncon_id": best_uncon["modelId"],
        "near_ceiling": near_ceiling,
    }


def main() -> None:
    rows, tsv_sha = load_rows()
    unique_ids = {r["modelId"] for r in rows}
    assert len(rows) == 190, f"Expected 190 rows, got {len(rows)}"
    assert len(unique_ids) == 190, f"Expected 190 unique modelIds, got {len(unique_ids)}"
    if len(sys.argv) == 1:
        assert tsv_sha == FROZEN_TSV_SHA256, f"TSV SHA mismatch: {tsv_sha}"

    grouped = defaultdict(list)
    for r in rows:
        grouped[(r["provider"], r["name"], r["date"])].append(r)

    dup_side_efforts = []
    eligible = []
    excluded = []
    for key, grp_rows in grouped.items():
        std_rows = [r for r in grp_rows if not r["is_adapter"]]
        adp_rows = [r for r in grp_rows if r["is_adapter"]]
        std_effs = [r["effort"] for r in std_rows]
        adp_effs = [r["effort"] for r in adp_rows]
        if len(std_effs) != len(set(std_effs)) or len(adp_effs) != len(set(adp_effs)):
            dup_side_efforts.append(key)
        n_std = len(set(std_effs))
        n_adp = len(set(adp_effs))
        if n_std >= 2 and n_adp >= 2:
            eligible.append((key, std_rows, adp_rows))
        else:
            if key[0] == "ARC Prize 2026" or grp_rows[0]["group"] == "Kaggle":
                reason = f"Kaggle competition entry (std_efforts={n_std}, adp_efforts={n_adp})"
            elif n_std == 0:
                reason = f"Adapter-only displayed rows; 0 Standard efforts (adp_efforts={n_adp})"
            elif n_adp == 0:
                reason = f"Standard-only displayed rows; 0 Adapter efforts (std_efforts={n_std})"
            else:
                reason = f"Fewer than 2 distinct efforts per side (std_efforts={n_std}, adp_efforts={n_adp})"
            excluded.append((key, grp_rows[0]["group"], len(grp_rows), n_std, n_adp, reason))

    elig_providers = sorted({k[0] for k, _, _ in eligible})
    evals = [evaluate_model(k, s, a) for k, s, a in eligible]
    pass_count = sum(1 for e in evals if e["passed"])
    total_elig = len(evals)

    if dup_side_efforts or len(elig_providers) < 3:
        verdict = "UNRESOLVED"
    elif Fraction(pass_count, total_elig) >= Fraction(1, 2):
        verdict = "SUPPORTED"
    else:
        verdict = "REFUTED"

    print(f"VERDICT: {verdict}")
    print(f"SOURCE_HTML_SHA256: {SOURCE_HTML_SHA256}")
    print(f"INPUT_TSV_SHA256: {tsv_sha}")
    print(
        f"COUNTS: rows={len(rows)}, unique_modelIds={len(unique_ids)}, "
        f"groups={len(grouped)}, eligible_models={total_elig}, "
        f"excluded_models={len(excluded)}, eligible_providers={len(elig_providers)} "
        f"({', '.join(elig_providers)}), duplicate_side_efforts={len(dup_side_efforts)}"
    )
    print(
        f"PRIMARY_RESULT: {pass_count} / {total_elig} passed "
        f"({frac_to_dec_str(Fraction(pass_count * 100, total_elig), 4)}% vs 50.0000% threshold)"
    )

    print("\n=== 1. ELIGIBLE MODELS (16) ===")
    for e in evals:
        prov, name, date = e["key"]
        bs = e["best_std"]
        ba = e["best_aff"]
        mm_str = (
            f"{frac_to_dec_str(e['min_mult_f'], 10)} ({e['min_mult_id']})"
            if e["min_mult_f"] is not None
            else "INF"
        )
        if ba is not None:
            aff_str = (
                f"{ba['modelId']} | adp_score={ba['score_str']} | "
                f"adp_cost={ba['cost_str']} | "
                f"delta_pp=+{frac_to_dec_str(e['delta_f'] * 100, 6)} | "
                f"cost_ratio={frac_to_dec_str(e['cost_ratio_f'], 10)}"
            )
        else:
            aff_str = (
                f"NONE (cap={frac_to_dec_str(e['cap_f'], 6)}, "
                f"min_any_adp_ratio={frac_to_dec_str(e['min_any_ratio_f'], 10)} "
                f"via {e['cheapest_any_id']})"
            )
        print(
            f"{prov} | {name} | {date} | PASS={e['passed']} | "
            f"ceil_lt_0.10={e['near_ceiling']} | "
            f"std={bs['modelId']} (score={bs['score_str']}, cost={bs['cost_str']}) | "
            f"aff={aff_str} | min_mult_10pp={mm_str}"
        )

    print("\n=== 2. EXCLUDED GROUPS (21) ===")
    for key, grp_meta, n_rows, n_std, n_adp, reason in excluded:
        print(
            f"{key[0]} | {key[1]} | {key[2]} | group={grp_meta} | "
            f"rows={n_rows} (std={n_std}, adp={n_adp}) | {reason}"
        )

    finite_mults = sorted(
        [e for e in evals if e["min_mult_f"] is not None],
        key=lambda e: e["min_mult_f"],
    )
    half_need = (total_elig + 1) // 2
    m_half = finite_mults[half_need - 1]
    m_half_val = m_half["min_mult_f"]

    verify_at_m = sum(
        1
        for k, s, a in eligible
        if evaluate_model(k, s, a, budget_mult=m_half_val)["passed"]
    )
    verify_below_m = sum(
        1
        for k, s, a in eligible
        if evaluate_model(k, s, a, budget_mult=m_half_val - Fraction(1, 10**15))["passed"]
    )
    assert verify_at_m == half_need and verify_below_m == half_need - 1

    aff_at_half = [e for e in evals if e["best_aff"] is not None]
    uncon_sorted = sorted(evals, key=lambda e: -e["max_uncon_delta_f"])
    any_ratio_sorted = sorted(evals, key=lambda e: e["min_any_ratio_f"])

    print("\n=== 3. BREAK-EVEN BOUNDARIES & EXTREMES ===")
    print(
        f"MIN_COMMON_BUDGET_MULTIPLE_FOR_HALF ({half_need}/{total_elig}): "
        f"{m_half_val.numerator}/{m_half_val.denominator} = "
        f"{frac_to_dec_str(m_half_val, 15)} "
        f"(set by {m_half['key'][0]} {m_half['key'][1]} {m_half['key'][2]}, "
        f"adp={m_half['min_mult_id']})"
    )
    print(
        f"MAX_SCORE_DELTA_AT_HALF_COST_FOR_HALF ({half_need}/{total_elig}): "
        f"NO_FINITE_SOLUTION (-INF); only {len(aff_at_half)}/{total_elig} model has any "
        f"adapter <= 0.5x best Standard cost (8th cheapest any-score adapter ratio is "
        f"{frac_to_dec_str(any_ratio_sorted[half_need - 1]['min_any_ratio_f'], 12)} on "
        f"{any_ratio_sorted[half_need - 1]['key'][1]}; unconstrained 8th-largest gain is "
        f"+{frac_to_dec_str(uncon_sorted[half_need - 1]['max_uncon_delta_f'] * 100, 6)} pp on "
        f"{uncon_sorted[half_need - 1]['key'][1]})"
    )
    pos = aff_at_half[0]
    print(
        f"STRONGEST_POSITIVE: {pos['key'][0]} {pos['key'][1]} ({pos['key'][2]}) | "
        f"gain=+{frac_to_dec_str(pos['delta_f'] * 100, 6)} pp | "
        f"cost_ratio={frac_to_dec_str(pos['cost_ratio_f'], 10)} | "
        f"min_mult_10pp={frac_to_dec_str(pos['min_mult_f'], 10)}"
    )
    worst_both = max(
        [e for e in evals if e["min_mult_f"] is None],
        key=lambda e: e["min_any_ratio_f"],
    )
    lowest_gain = min(evals, key=lambda e: e["max_uncon_delta_f"])
    highest_finite = finite_mults[-1]
    knife_edge = finite_mults[1]
    near_miss_usd = (
        knife_edge["min_mult_f"] * knife_edge["best_std"]["cost_f"]
        - knife_edge["cap_f"]
    )
    print(
        f"STRONGEST_COUNTEREXAMPLE_DUAL_FAILURE: {worst_both['key'][0]} {worst_both['key'][1]} "
        f"({worst_both['key'][2]}) | min_any_adp_ratio={frac_to_dec_str(worst_both['min_any_ratio_f'], 10)} | "
        f"max_unconstrained_gain=+{frac_to_dec_str(worst_both['max_uncon_delta_f'] * 100, 6)} pp (< 10 pp, min_mult=INF)"
    )
    print(
        f"COUNTEREXAMPLE_LOWEST_GAIN_FLOOR: {lowest_gain['key'][0]} {lowest_gain['key'][1]} "
        f"({lowest_gain['key'][2]}) | max_unconstrained_gain=+{frac_to_dec_str(lowest_gain['max_uncon_delta_f'] * 100, 6)} pp "
        f"| min_any_adp_ratio={frac_to_dec_str(lowest_gain['min_any_ratio_f'], 10)} (min_mult=INF)"
    )
    print(
        f"COUNTEREXAMPLE_HIGHEST_FINITE_MULT: {highest_finite['key'][0]} {highest_finite['key'][1]} "
        f"({highest_finite['key'][2]}) | min_mult_10pp={frac_to_dec_str(highest_finite['min_mult_f'], 10)}"
    )
    print(
        f"BOUNDARY_NEAR_MISS: {knife_edge['key'][0]} {knife_edge['key'][1]} ({knife_edge['key'][2]}) | "
        f"min_mult_10pp={frac_to_dec_str(knife_edge['min_mult_f'], 10)} "
        f"(exceeds half-cost cap by USD {frac_to_dec_str(near_miss_usd, 6)})"
    )

    print("\n=== 4. SENSITIVITY & ROBUSTNESS CHECKS ===")
    by_prov = defaultdict(list)
    for e in evals:
        by_prov[e["key"][0]].append(e["passed"])
    prov_rates = {p: Fraction(sum(v), len(v)) for p, v in sorted(by_prov.items())}
    eq_mean = sum(prov_rates.values(), Fraction(0, 1)) / len(prov_rates)
    print(
        f"PROVIDER_EQUAL_WEIGHTED_PASS_RATE: {eq_mean.numerator}/{eq_mean.denominator} = "
        f"{frac_to_dec_str(eq_mean * 100, 6)}%"
    )
    for drop_p in sorted(by_prov):
        rem = [flag for p, flags in by_prov.items() if p != drop_p for flag in flags]
        rem_rate = Fraction(sum(rem), len(rem))
        label = drop_p.upper().replace(" ", "_")
        print(
            f"LEAVE_OUT_{label}: {sum(rem)}/{len(rem)} "
            f"({frac_to_dec_str(rem_rate * 100, 6)}%), "
            f"remaining_providers={len(by_prov) - 1}"
        )

    matched_evals = []
    for key, std_rows, adp_rows in eligible:
        s_map = {r["effort"]: r for r in std_rows}
        a_map = {r["effort"]: r for r in adp_rows}
        common = sorted(set(s_map) & set(a_map))
        if len(common) >= 2:
            matched_evals.append(
                evaluate_model(key, [s_map[c] for c in common], [a_map[c] for c in common])
            )
    m_pass = sum(1 for e in matched_evals if e["passed"])
    print(
        f"MATCHED_EFFORT_VISIBLE_ONLY: {m_pass}/{len(matched_evals)} passed "
        f"({frac_to_dec_str(Fraction(m_pass * 100, len(matched_evals)), 4)}%)"
    )

    n_near_ceil = sum(1 for e in evals if e["near_ceiling"])
    max_std_e = max(evals, key=lambda e: e["best_std"]["score_f"])
    headroom = Fraction(1, 1) - max_std_e["best_std"]["score_f"]
    print(
        f"CEILING_HEADROOM_LT_0.10_COUNT: {n_near_ceil}/{total_elig} "
        f"(highest Standard best score is {max_std_e['best_std']['modelId']} = "
        f"{max_std_e['best_std']['score_str']}, headroom={frac_to_dec_str(headroom, 12)})"
    )

    for k_fac in (Fraction(1, 2), Fraction(4, 5), Fraction(2, 1)):
        scaled_pass = sum(
            1
            for key, s, a in eligible
            if evaluate_model(
                key,
                [{**r, "cost_f": r["cost_f"] * k_fac} for r in s],
                [{**r, "cost_f": r["cost_f"] * k_fac} for r in a],
            )["passed"]
        )
        assert scaled_pass == pass_count
    alpha_zero_pass = BUDGET_CAP_RATIO / pos["min_mult_f"]
    alpha_half_pass = BUDGET_CAP_RATIO / m_half_val
    print(
        f"COMMON_COST_DISCOUNT_INVARIANCE: verified invariant ({pass_count}/{total_elig}) across all k > 0; "
        f"ADAPTER_ONLY_MARKUP_ZERO_PASS_AT: alpha > {alpha_zero_pass.numerator}/{alpha_zero_pass.denominator} "
        f"({frac_to_dec_str(alpha_zero_pass, 12)}); "
        f"ADAPTER_ONLY_DISCOUNT_FOR_HALF_PASS: alpha <= {alpha_half_pass.numerator}/{alpha_half_pass.denominator} "
        f"({frac_to_dec_str(alpha_half_pass, 12)})"
    )

    flagged = {
        "Claude Sonnet 5.6",
        "Claude Fable 5.2",
        "GPT-6.2 Sol",
        "Gemini 4 Carbon",
        "Gemini 4 Argon",
    }
    clean_evals = [e for e in evals if e["key"][1] not in flagged]
    c_pass = sum(1 for e in clean_evals if e["passed"])

    fable_unchanged = [
        r for r in rows
        if r["name"] == "Claude Fable 5.2" and r["effort"] in ("Max", "High", "Low")
    ]
    fable_ev = evaluate_model(
        ("Anthropic", "Claude Fable 5.2", "2026-11-09"),
        [r for r in fable_unchanged if not r["is_adapter"]],
        [r for r in fable_unchanged if r["is_adapter"]],
    )

    ds_all = [r for r in rows if r["provider"] == "DeepSeek"]
    ds_ev = evaluate_model(
        ("DeepSeek", "DeepSeek V4.1 Flash (Merged 3 Dates)", "2026-09-10..12-14"),
        [r for r in ds_all if not r["is_adapter"]],
        [r for r in ds_all if r["is_adapter"]],
    )

    astra_rows = [r for r in rows if r["name"] == "GPT-6 Astra"]
    astra_blog_std = [
        (
            {**r, "cost_f": Fraction(26098, 1)}
            if r["modelId"] == "openai-gpt-6-astra-max"
            else r
        )
        for r in astra_rows
        if not r["is_adapter"]
    ]
    astra_blog_ev = evaluate_model(
        ("OpenAI", "GPT-6 Astra (Blog 26098 Basis)", "2026-09-02"),
        astra_blog_std,
        [r for r in astra_rows if r["is_adapter"]],
    )

    print(
        f"VERSION_AND_COVERAGE_DISPUTE_CHECKS: "
        f"excluding_5_flagged_models={c_pass}/{len(clean_evals)} "
        f"({frac_to_dec_str(Fraction(c_pass * 100, len(clean_evals)), 4)}%); "
        f"fable_unchanged_tiers_passed={fable_ev['passed']} "
        f"(min_mult={frac_to_dec_str(fable_ev['min_mult_f'], 10)}); "
        f"merged_deepseek_3_dates_passed={ds_ev['passed']} "
        f"(min_mult={frac_to_dec_str(ds_ev['min_mult_f'], 10)}); "
        f"astra_blog_26098_passed={astra_blog_ev['passed']} "
        f"(min_mult={frac_to_dec_str(astra_blog_ev['min_mult_f'], 10)})"
    )


if __name__ == "__main__":
    main()
