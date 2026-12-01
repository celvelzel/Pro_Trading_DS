"""
Keep the Python lint findings from growing, one domain at a time.

The repository has a long history of lint findings, so the check does not
demand a clean run today. It records how many findings every domain has and
fails when a domain has more than it had, which means a new finding has to
be paid for by fixing an old one or by raising the recorded number on
purpose. A domain that is fixed has to have its recorded number lowered, so
the recorded numbers describe the state of the code rather than a number
that was written once and never checked again.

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

#: The roots every reported file belongs to. A file outside them is not
#: counted, because ruff is not asked to look at it either.
COUNTED_ROOTS = RUFF_PATHS


def domain_of(path: Path) -> str:
    """Return the domain a file belongs to.

    A domain is the directory a file lives in, one level below the root, so
    ``backend/db/session.py`` belongs to ``backend/db`` and
    ``backend/main.py`` is its own domain.
    """

    parts = path.relative_to(REPO_ROOT).parts
    if len(parts) > 2:
        return "/".join(parts[:2])
    return "/".join(parts)


def findings_by_domain() -> dict[str, int]:
    """Return how many findings ruff reports for every domain."""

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

    counts: dict[str, int] = {}
    for finding in json.loads(result.stdout):
        path = Path(finding["filename"]).resolve()
        try:
            domain = domain_of(path)
        except ValueError:
            continue
        if path.relative_to(REPO_ROOT).parts[0] not in COUNTED_ROOTS:
            continue
        counts[domain] = counts.get(domain, 0) + 1
    return counts


def main() -> int:
    baseline = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    recorded = baseline["domains"]
    current = findings_by_domain()

    problems = []
    for domain in sorted(set(recorded) | set(current)):
        expected = recorded.get(domain, 0)
        found = current.get(domain, 0)
        if found > expected:
            problems.append(
                f"{domain}: ruff reports {found} findings, {found - expected} more "
                f"than the recorded {expected}"
            )
        elif found < expected:
            problems.append(
                f"{domain}: ruff reports {found} findings, {expected - found} fewer "
                f"than the recorded {expected}"
            )

    if problems:
        print("\n".join(problems))
        print(
            "\nFix the new findings, or record the new numbers in",
            BASELINE_FILE,
            "to keep the gate tight.",
        )
        return 1

    total = sum(current.values())
    print(f"ruff reports {total} findings in {len(current)} domains, which is the recorded baseline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
