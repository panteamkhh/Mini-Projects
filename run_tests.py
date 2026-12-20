"""Run the pytest suite of every project folder from the repo root."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def find_test_dirs() -> list[Path]:
    dirs = {
        path.parent
        for pattern in ("test_*.py", "*_test.py")
        for path in ROOT.rglob(pattern)
        if ".venv" not in path.parts and "__pycache__" not in path.parts
    }
    return sorted(dirs)


def run_suite(directory: Path) -> bool:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=directory,
        capture_output=True,
        text=True,
    )
    status = "PASS" if result.returncode == 0 else "FAIL"
    rel = directory.relative_to(ROOT)
    summary = (result.stdout.strip().splitlines() or [""])[-1]
    print(f"[{status}] {rel}: {summary}")
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
    return result.returncode == 0


def main() -> int:
    test_dirs = find_test_dirs()
    if not test_dirs:
        print("No test folders found.")
        return 1
    results = [run_suite(directory) for directory in test_dirs]
    passed = sum(results)
    print(f"\n{passed}/{len(results)} test folders passed.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
