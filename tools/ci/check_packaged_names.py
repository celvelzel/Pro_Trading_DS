"""
Check that the quant distribution publishes exactly one name.

The quant package keeps its modules under ``lobster_quant/src`` and imports
them as ``lobster_quant.src.<module>``. A build that forgets that mapping
puts a top level package called ``src`` on the path, which takes a name that
belongs to no project in particular and gives the same file a second
identity.

The check inspects both a wheel built from the checkout and one built from
the source distribution. Run it from anywhere::

    python tools/ci/check_packaged_names.py

It needs the build backend, which the development dependencies declare.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
QUANT_ROOT = REPO_ROOT / "lobster_quant"

#: The one name the distribution is allowed to put on the path.
PUBLISHED_NAME = "lobster_quant"

#: Where the modules of the package live inside that name.
PACKAGE_PATH = f"{PUBLISHED_NAME}/src"


def build_sdist(output_dir: Path) -> Path:
    """Build the source archive without fetching build dependencies."""

    subprocess.run(
        [sys.executable, "-m", "hatchling", "build", "-t", "sdist", "-d", str(output_dir)],
        cwd=QUANT_ROOT,
        check=True,
    )
    archives = list(output_dir.glob("*.tar.gz"))
    if len(archives) != 1:
        raise SystemExit(f"expected one source archive, found {archives}")
    return archives[0]


def build_wheel(source: Path, output_dir: Path) -> Path:
    """Build a wheel from the checkout or a source archive."""

    command = [
        sys.executable,
        "-m",
        "pip",
        "wheel",
        "--no-deps",
        "--no-build-isolation",
        "--disable-pip-version-check",
        "--wheel-dir",
        str(output_dir),
        str(source),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)

    if completed.returncode != 0:
        sys.stderr.write(completed.stdout)
        sys.stderr.write(completed.stderr)
        raise SystemExit(
            "the wheel could not be built; the package has to declare which "
            "files it ships and the build backend has to be installed, for "
            "example with 'python tools/ci/install_python_dependencies.py'"
        )

    wheels = sorted(output_dir.glob("*.whl"))
    if len(wheels) != 1:
        raise SystemExit(f"expected one wheel, found {len(wheels)}: {wheels}")
    return wheels[0]


def source_modules() -> set[str]:
    """Return the modules of the package as they are named in the wheel."""

    package_dir = QUANT_ROOT / "src"
    names = set()
    for path in package_dir.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        relative = path.relative_to(package_dir).as_posix()
        names.add(f"{PACKAGE_PATH}/{relative}")
    return names


def wheel_modules(wheel: Path) -> set[str]:
    """Return the modules the wheel installs."""

    with zipfile.ZipFile(wheel) as archive:
        return {
            name
            for name in archive.namelist()
            if name.endswith(".py") and not name.startswith(f"{PUBLISHED_NAME}-")
        }


def top_level_names(wheel: Path) -> set[str]:
    """Return the names the wheel puts on the import path."""

    with zipfile.ZipFile(wheel) as archive:
        return {name.split("/", 1)[0] for name in archive.namelist() if name}


def check(wheel: Path) -> list[str]:
    """Return what is wrong with the wheel, as a list of messages."""

    problems: list[str] = []

    published = {
        name for name in top_level_names(wheel) if not name.endswith(".dist-info")
    }
    for name in sorted(published - {PUBLISHED_NAME}):
        problems.append(
            f"the wheel publishes the top level name '{name}'; only "
            f"'{PUBLISHED_NAME}' is allowed"
        )

    expected = source_modules()
    installed = wheel_modules(wheel)
    for name in sorted(expected - installed):
        problems.append(f"the wheel does not contain the module '{name}'")
    for name in sorted(installed - expected):
        problems.append(f"the wheel contains the unexpected module '{name}'")

    return problems


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory)
        archive = build_sdist(output)
        problems = [
            f"{label}: {problem}"
            for label, source in (("checkout", QUANT_ROOT), ("sdist", archive))
            for problem in check(build_wheel(source, output / label))
        ]

    if problems:
        for problem in problems:
            print(problem)
        print(f"\n{len(problems)} packaging problems found.")
        return 1

    print(
        f"Both wheels publish only '{PUBLISHED_NAME}' and hold every module "
        f"of the package under '{PACKAGE_PATH}'."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
