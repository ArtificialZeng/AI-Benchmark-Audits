"""Portable offline rebuild and verification driver for the OnePair evidence pack.

Requires Python 3.10+ and the Python standard library only.
Rebuilds derived tables from the five bundled base CSV tables, checks that the
base tables remain unchanged by SHA-256, and runs the independent verification
scripts. Optional HTML builder and test scripts (`build_onepair.py`,
`test_onepair.py`) are executed when present.
"""

import hashlib
import subprocess
import sys
from pathlib import Path

BASE_TABLES = [
    "agents.csv",
    "people.csv",
    "results.csv",
    "human_attempts.csv",
    "older.csv",
]

BUILD_SCRIPTS = [
    "coverage.py",
    "budget.py",
    "bridge.py",
    "compare.py",
    "analyze_matchbudget.py",
    "audit_onemark.py",
    "analyze_blindpick.py",
    "analyze_equalcost.py",
    "analyze_budgetshift.py",
    "analyze_fixedpanel.py",
    "analyze_crossselect.py",
    "analyze_maskgain.py",
    "analyze_twomarks.py",
]

VERIFY_SCRIPTS = [
    "verify.py",
    "check_draws.py",
    "check_mark.py",
    "check_blind.py",
    "check_equal.py",
    "check_panels.py",
    "check_cross.py",
    "check_outside.py",
]

OPTIONAL_SCRIPTS = [
    "build_onepair.py",
    "test_onepair.py",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_step(script: str, workdir: Path) -> None:
    print(f"[RUN] {script}", flush=True)
    proc = subprocess.run(
        [sys.executable, script],
        cwd=str(workdir),
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.stdout:
        print(proc.stdout.rstrip())
    if proc.stderr:
        print(proc.stderr.rstrip(), file=sys.stderr)
    if proc.returncode != 0:
        raise SystemExit(f"Step failed ({proc.returncode}): {script}")


def main() -> None:
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or newer is required.")

    workdir = Path(__file__).resolve().parent

    # 1. Verify required base tables exist and snapshot their hashes
    missing = [name for name in BASE_TABLES if not (workdir / name).is_file()]
    if missing:
        raise SystemExit(f"Missing base tables: {', '.join(missing)}")
    before_hashes = {name: sha256_file(workdir / name) for name in BASE_TABLES}

    # 2. Rebuild derived tables from base tables
    for script in BUILD_SCRIPTS:
        if not (workdir / script).is_file():
            raise SystemExit(f"Missing build script: {script}")
        run_step(script, workdir)

    # 3. Run independent audit checks
    for script in VERIFY_SCRIPTS:
        if not (workdir / script).is_file():
            raise SystemExit(f"Missing verification script: {script}")
        run_step(script, workdir)

    # 4. Run optional HTML build/test scripts when bundled
    for script in OPTIONAL_SCRIPTS:
        if (workdir / script).is_file():
            run_step(script, workdir)
        else:
            print(f"[SKIP] {script} (optional, not present)", flush=True)

    # 5. Verify base tables were not modified
    after_hashes = {name: sha256_file(workdir / name) for name in BASE_TABLES}
    changed = [name for name in BASE_TABLES if before_hashes[name] != after_hashes[name]]
    if changed:
        raise SystemExit(f"Base tables were modified: {', '.join(changed)}")

    print("[OK] Rebuild and all verification checks passed. Base tables unchanged.")


if __name__ == "__main__":
    main()
