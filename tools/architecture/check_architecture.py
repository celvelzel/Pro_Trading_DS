"""
The checks that guard the shape of the repository.

Run them from the repository root::

    python -m tools.architecture.check_architecture

The checks answer three questions:

* does every import point at a module that exists;
* does every module have exactly one name;
* does every dependency the code uses appear in a declaration.

The import cycles are not an error yet. They are recorded in
``cycle_baseline.json`` with the reason they exist, and the check fails when
a new cycle appears or an existing one grows.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from .dependencies import (
    declared_dependencies,
    distribution_for,
    normalize,
)
from .module_graph import (
    alias_name,
    build_graph,
    is_stdlib_or_installed,
    resolve_import,
    strongly_connected_groups,
)

CYCLE_BASELINE = Path(__file__).resolve().parent / "cycle_baseline.json"

#: Which layers must not reach into which. The domain talks to the service,
#: never the other way around.
LAYER_RULES = (
    ("agent.", ("workers.", "api.")),
    ("lobster_quant.", ("workers.", "api.", "services.", "db.")),
)


@dataclass(frozen=True)
class Problem:
    """One thing that violates an architecture rule."""

    kind: str
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.kind}: {self.where}: {self.message}"


def _is_installed(root: str) -> bool:
    """Tell whether a top level name can be imported from the environment."""

    # A package that has already been imported is installed, whatever the
    # import system says afterwards. Kombu replaces its own module object at
    # the end of its package initialisation and leaves no spec behind, so
    # asking the import system about it raises instead of answering.
    if root in sys.modules:
        return sys.modules[root] is not None
    try:
        return importlib.util.find_spec(root) is not None
    except (ImportError, ValueError):
        return False


def check_imports(
    modules: dict, imports: list
) -> tuple[list[Problem], set[str]]:
    """Check that every import resolves and that no module has two names."""

    problems: list[Problem] = []
    third_party: set[str] = set()

    for entry in imports:
        if resolve_import(entry.target, modules) is not None:
            continue

        alias = alias_name(entry.target)
        if alias is not None and resolve_import(alias, modules) is not None:
            problems.append(
                Problem(
                    kind="duplicate-identity",
                    where=f"{entry.source}:{entry.line}",
                    message=(
                        f"'{entry.target}' loads {alias} under a second name; "
                        "import the canonical name instead"
                    ),
                )
            )
            continue

        root = entry.target.split(".")[0]
        if is_stdlib_or_installed(root):
            continue
        if _is_installed(root):
            third_party.add(root)
            continue

        problems.append(
            Problem(
                kind="dangling-import",
                where=f"{entry.source}:{entry.line}",
                message=f"'{entry.target}' does not exist in this repository or the environment",
            )
        )

    return problems, third_party


def check_cycles(groups: list[list[str]]) -> tuple[list[Problem], list[dict]]:
    """Check that the import cycles are the ones that were recorded."""

    recorded = json.loads(CYCLE_BASELINE.read_text(encoding="utf-8"))
    known = {
        tuple(sorted(entry["modules"])): entry for entry in recorded.get("cycles", [])
    }

    problems: list[Problem] = []
    for group in groups:
        signature = tuple(group)
        if signature in known:
            continue
        problems.append(
            Problem(
                kind="new-import-cycle",
                where=", ".join(group),
                message=(
                    "these modules import each other; record the group in "
                    "cycle_baseline.json or break the cycle"
                ),
            )
        )

    return problems, list(known.values())


def check_layers(edges: dict[str, set[str]]) -> list[Problem]:
    """Check that no module reaches across a layer it must not know."""

    recorded = json.loads(CYCLE_BASELINE.read_text(encoding="utf-8"))
    allowed = {entry["edge"] for entry in recorded.get("layer_exceptions", [])}

    problems: list[Problem] = []
    for source, targets in edges.items():
        for prefix, forbidden in LAYER_RULES:
            if not source.startswith(prefix):
                continue
            for target in sorted(targets):
                if not target.startswith(forbidden):
                    continue
                edge = f"{source} -> {target}"
                if edge in allowed:
                    continue
                problems.append(
                    Problem(
                        kind="cross-layer-import",
                        where=source,
                        message=(
                            f"'{target}' belongs to another layer; "
                            "record the edge in cycle_baseline.json or move the call"
                        ),
                    )
                )
    return problems


def check_dependencies(third_party: set[str], repo_root: Path) -> list[Problem]:
    """Check that every imported package is declared somewhere."""

    declared = declared_dependencies(repo_root)
    problems: list[Problem] = []

    for root in sorted(third_party):
        distribution = distribution_for(root)
        if distribution is None:
            problems.append(
                Problem(
                    kind="unknown-distribution",
                    where=root,
                    message=(
                        "the module is imported but no distribution is known for it; "
                        "add it to MODULE_TO_DISTRIBUTION"
                    ),
                )
            )
            continue
        if normalize(distribution) not in declared:
            problems.append(
                Problem(
                    kind="undeclared-dependency",
                    where=root,
                    message=(
                        f"'{distribution}' is imported but not declared in "
                        f"{'lobster_quant/pyproject.toml'}"
                    ),
                )
            )

    return problems


def run(repo_root: Path) -> list[Problem]:
    """Run every check and return the problems they found."""

    modules, _edges, imports = build_graph(repo_root)

    import_problems, third_party = check_imports(modules, imports)
    cycle_problems, _recorded = check_cycles(strongly_connected_groups(_edges))
    layer_problems = check_layers(_edges)
    dependency_problems = check_dependencies(third_party, repo_root)

    return import_problems + cycle_problems + layer_problems + dependency_problems


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    problems = run(repo_root)

    if problems:
        for problem in problems:
            print(problem)
        print(f"\n{len(problems)} architecture problems found.")
        return 1

    print("Architecture checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
