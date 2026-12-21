#!/usr/bin/env python3
"""
Independent offline verification script for observations.csv in replicate/.
Strictly uses Python standard library only, zero network calls, zero external reads.
"""

import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path


def parse_seventh_byte(prefix: str):
    """
    Check if hex prefix starts with '504b0304' and has at least 7 bytes (14 hex chars).
    Returns the 7th byte (index 6, 0..255) as int, or None if excluded.
    """
    if not prefix:
        return None
    p = prefix.strip().lower()
    if len(p) < 14 or not p.startswith("504b0304"):
        return None
    try:
        raw = bytes.fromhex(p[:14])
    except ValueError:
        return None
    return raw[6] if len(raw) >= 7 else None


def parse_normalised(val: str):
    if val is None:
        return None
    s = val.strip().lower()
    if not s:
        return None
    if len(s) >= 14 and s.startswith("504b0304"):
        return parse_seventh_byte(s)
    return int(s, 0)


def evaluate_pairs(pairs, mode="raw"):
    """
    Evaluate (gold_row, val_row) pairs.
    Rule:
      - Observe only the 7th byte (last byte of first 7 bytes), or normalised column when mode='normalised'.
      - Non-zero predicts gold; zero predicts third-party (validation).
      - Both zero or both non-zero -> abstain (弃权).
      - Gold non-zero & validation zero -> correct (正确).
      - Gold zero & validation non-zero -> wrong (错误).
      - Mean score counts abstain as 0.5: (correct + 0.5 * abstain) / N.
    """
    correct = 0
    wrong = 0
    abstain_both_zero = 0
    abstain_both_nonzero = 0
    details_wrong = []
    details_abstain_00 = []
    details_abstain_11 = []

    for gr, vr in pairs:
        if mode == "raw":
            gb = parse_seventh_byte(gr["prefix"])
            vb = parse_seventh_byte(vr["prefix"])
        elif mode == "normalised":
            gb = parse_normalised(gr["normalised"])
            vb = parse_normalised(vr["normalised"])
        else:
            raise ValueError(mode)

        assert gb is not None and vb is not None
        g_nz = (gb != 0)
        v_nz = (vb != 0)

        if g_nz and not v_nz:
            correct += 1
        elif (not g_nz) and v_nz:
            wrong += 1
            details_wrong.append((gr, gb, vr, vb))
        elif (not g_nz) and (not v_nz):
            abstain_both_zero += 1
            details_abstain_00.append((gr, gb, vr, vb))
        else:
            abstain_both_nonzero += 1
            details_abstain_11.append((gr, gb, vr, vb))

    abstain = abstain_both_zero + abstain_both_nonzero
    n = len(pairs)
    exact_sum = Fraction(2 * correct + abstain, 2)
    exact_mean = exact_sum / n if n > 0 else Fraction(0, 1)
    return {
        "n": n,
        "correct": correct,
        "wrong": wrong,
        "abstain": abstain,
        "abstain_both_zero": abstain_both_zero,
        "abstain_both_nonzero": abstain_both_nonzero,
        "half_sum": float(exact_sum),
        "exact_mean": exact_mean,
        "mean_score": float(exact_mean),
        "details_wrong": details_wrong,
        "details_abstain_00": details_abstain_00,
        "details_abstain_11": details_abstain_11,
    }


def main():
    csv_path = Path(__file__).resolve().parent / "observations.csv"
    rows = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for line_no, row in enumerate(reader, start=2):
            row["_line"] = line_no
            rows.append(row)

    # 1. Select first file per (repo, task, ext) in original CSV physical row order
    first_by_rte = {}
    subsequent_by_rte = defaultdict(list)
    for r in rows:
        key = (r["repo"], r["task"], r["ext"])
        if key not in first_by_rte:
            first_by_rte[key] = r
        else:
            subsequent_by_rte[key].append(r)

    # 2. First gold file per (task, ext) in physical CSV row order
    first_gold_by_te = {}
    for r in rows:
        if r["group"] == "gold":
            te = (r["task"], r["ext"])
            if te not in first_gold_by_te:
                first_gold_by_te[te] = r

    # 3. Pair validation first files with matching (task, ext) first gold file
    val_first_rows = [r for r in first_by_rte.values() if r["group"] == "validation"]
    excluded_records = []
    unpaired_records = []
    valid_pairs = []

    for vr in val_first_rows:
        te = (vr["task"], vr["ext"])
        gr = first_gold_by_te.get(te)
        if gr is None:
            unpaired_records.append(vr)
            continue
        gb = parse_seventh_byte(gr["prefix"])
        vb = parse_seventh_byte(vr["prefix"])
        if gb is None or vb is None:
            excluded_records.append((vr, gr))
            continue
        valid_pairs.append((gr, vr))

    raw_res = evaluate_pairs(valid_pairs, mode="raw")
    norm_res = evaluate_pairs(valid_pairs, mode="normalised")

    print(f"CSV total rows: {len(rows)}")
    print(f"Gold distinct (task, ext) first files: {len(first_gold_by_te)}")
    print(f"Validation distinct (repo, task, ext) first files: {len(val_first_rows)}")
    print(f"Validation unpaired with gold: {len(unpaired_records)}")
    print(f"Validation excluded (non-504b0304 or <7 bytes, no fallback): {len(excluded_records)}")

    print("\n--- VALIDATION vs GOLD (RAW 7th BYTE) ---")
    print(f"Valid pairs (N): {raw_res['n']}")
    print(f"Correct (正确):   {raw_res['correct']}")
    print(f"Wrong   (错误):   {raw_res['wrong']}")
    print(f"Abstain (弃权):   {raw_res['abstain']} (both_zero={raw_res['abstain_both_zero']}, both_nonzero={raw_res['abstain_both_nonzero']})")
    print(f"Half-point sum:  {raw_res['half_sum']}")
    print(f"Mean score:      {raw_res['mean_score']:.6f} (exact fraction: {raw_res['exact_mean']})")

    print("\n--- VALIDATION vs GOLD (NORMALISED COLUMN) ---")
    print(f"Valid pairs (N): {norm_res['n']}")
    print(f"Correct (正确):   {norm_res['correct']}")
    print(f"Wrong   (错误):   {norm_res['wrong']}")
    print(f"Abstain (弃权):   {norm_res['abstain']} (both_zero={norm_res['abstain_both_zero']}, both_nonzero={norm_res['abstain_both_nonzero']})")
    print(f"Half-point sum:  {norm_res['half_sum']}")
    print(f"Mean score:      {norm_res['mean_score']:.6f} (exact fraction: {norm_res['exact_mean']})")


if __name__ == "__main__":
    main()
