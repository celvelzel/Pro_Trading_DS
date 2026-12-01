"""
The contract the whole repository has to keep.

These checks look at every Python file of the repository, so they belong to
the backend test run: a change that breaks the shape of the code fails the
ordinary test command, not only a separate command somebody has to remember.

The checks are:

* every import points at a module that exists;
* every module has exactly one name, so the same file is never loaded twice;
* the import cycles are the recorded ones and no layer reaches across;
* every package the code imports is declared in one of the two dependency
  files.
"""

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
sys.path.insert(0, str(REPO_ROOT))

from tools.architecture.check_architecture import (  # noqa: E402
    check_cycles,
    check_dependencies,
    check_imports,
    check_layers,
    run,
)
from tools.architecture.module_graph import (  # noqa: E402
    build_graph,
    strongly_connected_groups,
)


class TestArchitecture:
    def test_the_repository_has_no_architecture_problems(self):
        problems = run(REPO_ROOT)

        assert not problems, "\n".join(str(problem) for problem in problems)

    def test_every_import_points_at_a_module_that_exists(self):
        modules, _edges, imports = build_graph(REPO_ROOT)
        problems, _third_party = check_imports(modules, imports)

        assert not problems, "\n".join(str(problem) for problem in problems)

    def test_no_module_is_loaded_under_two_names(self):
        modules, _edges, imports = build_graph(REPO_ROOT)
        problems, _third_party = check_imports(modules, imports)
        identity = [problem for problem in problems if problem.kind == "duplicate-identity"]

        assert not identity, "\n".join(str(problem) for problem in identity)

    def test_no_layer_reaches_across(self):
        _modules, edges, _imports = build_graph(REPO_ROOT)
        problems = check_layers(edges)

        assert not problems, "\n".join(str(problem) for problem in problems)

    def test_the_import_cycles_are_the_recorded_ones(self):
        _modules, edges, _imports = build_graph(REPO_ROOT)
        problems, _recorded = check_cycles(strongly_connected_groups(edges))

        assert not problems, "\n".join(str(problem) for problem in problems)

    def test_the_repository_has_no_runtime_import_cycle(self):
        """No group of modules imports each other while the program runs."""
        _modules, edges, _imports = build_graph(REPO_ROOT)

        assert strongly_connected_groups(edges) == []

    def test_a_type_only_import_is_not_a_runtime_edge(self):
        """An import behind TYPE_CHECKING is never executed, so it cannot
        make two modules depend on each other at runtime."""
        from tools.architecture.module_graph import discover_modules, read_imports

        modules = discover_modules(REPO_ROOT)
        kinds = {
            entry.target: entry.kind
            for entry in read_imports(modules["agent.shared.runtime"])
        }

        assert kinds["agent.shared.dispatch"] == "type_only"

    def test_every_imported_package_is_declared(self):
        modules, _edges, imports = build_graph(REPO_ROOT)
        _problems, third_party = check_imports(modules, imports)
        problems = check_dependencies(third_party, REPO_ROOT)

        assert not problems, "\n".join(str(problem) for problem in problems)

    def test_a_package_that_replaces_itself_is_still_found(self):
        """Kombu swaps its own module object and keeps no spec, so the import
        system cannot be asked about it a second time."""

        import kombu  # noqa: F401
        from tools.architecture.check_architecture import _is_installed

        assert _is_installed("kombu")


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
