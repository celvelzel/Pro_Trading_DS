"""
Install every dependency the repository declares.

The quant package declares its dependencies in ``lobster_quant/pyproject.toml``
and the service declares its own in ``backend/requirements.txt``. A fresh
environment needs both, so this script installs the union and nothing else.

Run it from anywhere::

    python tools/ci/install_python_dependencies.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import tomllib

REPO_ROOT = Path(__file__).resolve().parents[2]
QUANT_PYPROJECT = REPO_ROOT / "lobster_quant" / "pyproject.toml"
BACKEND_REQUIREMENTS = REPO_ROOT / "backend" / "requirements.txt"

#: The tools the repository needs to run its tests and its checks.
TEST_TOOLS = ["pytest", "pytest-asyncio", "pytest-cov"]


def requirement_lines(text: str) -> list[str]:
    """Return the requirement lines of a requirements file."""

    lines = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if line and not line.startswith("-"):
            lines.append(line)
    return lines


def declared_packages() -> list[str]:
    """Return every package the repository needs to run its checks."""

    with QUANT_PYPROJECT.open("rb") as handle:
        project = tomllib.load(handle)["project"]

    packages = list(project.get("dependencies", []))
    packages += project.get("optional-dependencies", {}).get("dev", [])
    packages += requirement_lines(BACKEND_REQUIREMENTS.read_text(encoding="utf-8"))
    packages += TEST_TOOLS

    seen: set[str] = set()
    unique: list[str] = []
    for package in packages:
        name = package.split(">")[0].split("=")[0].split("[")[0].split("<")[0].strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        unique.append(package)
    return unique


def main() -> int:
    packages = declared_packages()
    print(f"Installing {len(packages)} declared packages")
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *packages]
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
