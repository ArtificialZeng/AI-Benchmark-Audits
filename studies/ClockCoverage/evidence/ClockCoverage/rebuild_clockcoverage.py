#!/usr/bin/env python3
"""Master offline rebuild and audit runner for ClockCoverage.

Executes analyze_clockcoverage.py, build_clockcoverage.py, and test_clockcoverage.py
offline using only the Python 3 standard library, verifies inputs and outputs, and
writes clockcoverage_checks.csv.
"""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

REQUIRED_INPUTS = ["agents.csv", "people.csv", "results.csv", "sources.csv"]
SCRIPTS = ["analyze_clockcoverage.py", "build_clockcoverage.py", "test_clockcoverage.py"]
EXPECTED_OUTPUTS = [
    "clockcoverage_neighborhood.csv",
    "clockcoverage_slices.csv",
    "clockcoverage_sensitivity.csv",
    "clockcoverage_lofo.csv",
    "clockcoverage_high_end_items.csv",
    "ClockCoverage.html",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    rows = []
    for name in REQUIRED_INPUTS:
        p = ROOT / name
        ok = p.is_file() and p.stat().st_size > 0
        rows.append(("input", name, "PASS" if ok else "FAIL", f"bytes={p.stat().st_size if ok else 0} sha256={sha256_file(p)[:12] if ok else ''}"))
    if any(r[2] == "FAIL" for r in rows):
        print("Missing required inputs")
        return 1

    for sc in SCRIPTS:
        proc = subprocess.run([sys.executable, str(ROOT / sc)], cwd=str(ROOT), capture_output=True, text=True)
        ok = proc.returncode == 0
        last = (proc.stdout.strip().splitlines() or proc.stderr.strip().splitlines() or ["done"])[-1]
        rows.append(("script", sc, "PASS" if ok else "FAIL", f"exit={proc.returncode} {last[:100]}"))

    for out in EXPECTED_OUTPUTS:
        p = ROOT / out
        ok = p.is_file() and p.stat().st_size > 0
        detail = f"bytes={p.stat().st_size if ok else 0} sha256={sha256_file(p)[:12] if ok else ''}"
        rows.append(("output", out, "PASS" if ok else "FAIL", detail))

    with (ROOT / "clockcoverage_checks.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["category", "item", "status", "detail"])
        w.writerows(rows)

    n_pass = sum(1 for r in rows if r[2] == "PASS")
    n_fail = sum(1 for r in rows if r[2] == "FAIL")
    print(f"clockcoverage_checks.csv written: {n_pass} PASS, {n_fail} FAIL")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
