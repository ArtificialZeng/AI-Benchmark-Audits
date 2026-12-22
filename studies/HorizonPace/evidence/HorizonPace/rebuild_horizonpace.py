#!/usr/bin/env python3
"""End-to-end offline rebuild & clean evidence packager for HorizonPace.

Runs:
  1. analyze_horizonpace.py
  2. build_horizonpace.py
  3. test_horizonpace.py
  4. Packages clean HorizonPace-evidence.zip (HorizonPace/* + SHA256SUMS)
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
    "HorizonPace.html",
    "analyze_horizonpace.py",
    "build_horizonpace.py",
    "test_horizonpace.py",
    "rebuild_horizonpace.py",
    "horizonpace_published_trends.csv",
    "horizonpace_loso_systems.csv",
    "horizonpace_system_reconciliation.csv",
    "horizonpace_subset_trends.csv",
    "horizonpace_lofo_families.csv",
    "horizonpace_sync_bootstrap_summary.csv",
    "horizonpace_sync_bootstrap_systems.csv",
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
    zip_path = ROOT / "HorizonPace-evidence.zip"
    sums_lines = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in EVIDENCE_FILES:
            p = ROOT / rel
            assert p.is_file(), f"Missing evidence file: {rel}"
            raw = p.read_bytes()
            arcname = f"HorizonPace/{rel}"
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

    print(f"Wrote HorizonPace-evidence.zip ({zip_path.stat().st_size:,d} bytes, {len(EVIDENCE_FILES)} packaged files + SHA256SUMS)")


def main():
    run_step("analyze_horizonpace.py")
    run_step("build_horizonpace.py")
    run_step("test_horizonpace.py")
    build_zip()


if __name__ == "__main__":
    main()
