#!/usr/bin/env python3
"""End-to-end offline rebuild & clean evidence packager for LongHoldout (revised final).

Runs:
  1. analyze_longholdout.py
  2. build_longholdout.py
  3. test_longholdout.py
  4. Packages clean LongHoldout-evidence.zip (LongHoldout/* + SHA256SUMS, zero old drafts,
     zero scheduler files, zero private paths)
"""
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EVIDENCE_FILES = [
    "README.md",
    "README.zh-CN.md",
    "design.md",
    "LongHoldout.html",
    "analyze_longholdout.py",
    "build_longholdout.py",
    "test_longholdout.py",
    "rebuild_longholdout.py",
    "longholdout_systems.csv",
    "longholdout_summary.csv",
    "longholdout_item_predictions_4h.csv",
    "longholdout_lotfo_4h.csv",
    "longholdout_overlap_timing.csv",
    "longholdout_missing_scope.csv",
    "longholdout_fixed_test_systems.csv",
    "longholdout_fixed_test_summary.csv",
    "longholdout_decomp_2to4h.csv",
    "longholdout_lo24fo.csv",
    "longholdout_2to4h_items.csv",
    "agents.csv",
    "people.csv",
    "results.csv",
    "sources.csv",
]

FIXED_ZIP_DT = (2026, 4, 15, 0, 0, 0)


def run_step(script_name: str):
    print(f"--> Running {script_name} ...")
    subprocess.run([sys.executable, str(ROOT / script_name)], cwd=str(ROOT), check=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_zip():
    zip_path = ROOT / "LongHoldout-evidence.zip"
    sums_lines = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in EVIDENCE_FILES:
            p = ROOT / rel
            assert p.is_file(), f"Missing evidence file: {rel}"
            raw = p.read_bytes()
            arcname = f"LongHoldout/{rel}"
            sums_lines.append(f"{sha256_bytes(raw)}  {arcname}")
            zi = zipfile.ZipInfo(arcname, date_time=FIXED_ZIP_DT)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (0o755 if rel.endswith(".py") else 0o644) << 16
            zf.writestr(zi, raw)

        sums_bytes = ("\n".join(sums_lines) + "\n").encode("utf-8")
        zi_sums = zipfile.ZipInfo("SHA256SUMS", date_time=FIXED_ZIP_DT)
        zi_sums.compress_type = zipfile.ZIP_DEFLATED
        zi_sums.external_attr = 0o644 << 16
        zf.writestr(zi_sums, sums_bytes)

    print(f"Wrote LongHoldout-evidence.zip ({zip_path.stat().st_size:,d} bytes, {len(EVIDENCE_FILES)} packaged files + SHA256SUMS)")


def main():
    run_step("analyze_longholdout.py")
    run_step("build_longholdout.py")
    run_step("test_longholdout.py")
    build_zip()


if __name__ == "__main__":
    main()
