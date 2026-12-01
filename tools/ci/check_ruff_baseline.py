"""
Keep the Python lint findings from growing.

The repository has a long history of lint findings, so the check does not
demand a clean run today. It records how many findings exist and fails when
there are more, which means a new finding has to be paid for by fixing an
old one or by raising the recorded number on purpose.

Run it from the repository root::

    python tools/ci/check_ruff_baseline.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BASELINE_FILE = Path(__file__).resolve().parent / "ruff_baseline.json"
RUFF_CONFIG = "lobster_quant/pyproject.toml"
RUFF_PATHS = ("lobster_quant", "backend", "tools")


def finding_count() -> int:
    """Return how many findings ruff reports for the repository."""

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--config",
            RUFF_CONFIG,
            "--output-format",
            "json",
            *RUFF_PATHS,
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if not result.stdout.strip():
        raise SystemExit(f"ruff produced no report:\n{result.stderr}")
    return len(json.loads(result.stdout))


def main() -> int:
    baseline = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    recorded = baseline["findings"]
    current = finding_count()

    if current > recorded:
        print(
            f"ruff reports {current} findings, {current - recorded} more than the "
            f"recorded baseline of {recorded}."
        )
        print("Fix the new findings, or record the new number in", BASELINE_FILE)
        return 1

    if current < recorded:
        print(
            f"ruff reports {current} findings, {recorded - current} fewer than the "
            f"recorded baseline of {recorded}."
        )
        print("Lower the number in", BASELINE_FILE, "to keep the gate tight.")
        return 1

    print(f"ruff reports {current} findings, which is the recorded baseline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
