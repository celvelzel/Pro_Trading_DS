"""
The Python module graph of this repository.

The graph is read from the source with the ast module, so the checks that
guard the architecture see the imports the code really has rather than what
someone remembers writing.

Two import roots exist in this repository and each one has a single name:

* the backend is imported as ``api``, ``services``, ``db`` ... with the
  ``backend`` directory on the path;
* the quant package is imported as ``lobster_quant.src`` with the repository
  root on the path.

``src`` and ``backend`` are also reachable as top level names when the
quant directory or the repository root is added to the path. Those aliases
load a second copy of the same file, so the graph records them as identity
violations instead of resolving them.

Every import is also marked as runtime or type only. An import behind a
``TYPE_CHECKING`` guard is never executed, so it is kept for the checks that
ask whether a module exists, but it does not become an edge of the runtime
graph. A module that only mentions another module in its type annotations
does not depend on it while the program runs.
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from pathlib import Path

BACKEND_ROOT = "backend"
QUANT_ROOT = "lobster_quant"
SOURCE_ROOTS = (BACKEND_ROOT, QUANT_ROOT)

#: Top level names that mean the same file under a second identity, and the
#: canonical name they really point at.
ALIAS_ROOTS = {"src": "lobster_quant.src", "backend": ""}


@dataclass(frozen=True)
class Module:
    """One Python file and the dotted name it is imported by."""

    path: Path
    name: str
    is_package: bool

    @property
    def relative_path(self) -> str:
        return self.path.as_posix()


@dataclass(frozen=True)
class Import:
    """One absolute import statement found in a module."""

    source: str
    target: str
    line: int
    kind: str = "runtime"


def _dotted_name(relative_path: Path) -> str:
    """Turn a path below a source root into the dotted name of the module."""

    parts = list(relative_path.parts)
    if parts[-1] == "__init__.py":
        parts = parts[:-1]
    else:
        parts[-1] = parts[-1][: -len(".py")]
    return ".".join(parts)


def canonical_name(path: Path, repo_root: Path) -> str | None:
    """Return the one name a file is imported by, or None when it is not code."""

    try:
        relative = path.relative_to(repo_root)
    except ValueError:
        return None

    parts = relative.parts
    if parts[0] == BACKEND_ROOT:
        return _dotted_name(Path(*parts[1:]))
    if parts[0] == QUANT_ROOT:
        return f"{QUANT_ROOT}.{_dotted_name(Path(*parts[1:]))}"
    return _dotted_name(relative)


def alias_name(dotted: str) -> str | None:
    """Return the canonical name an alias refers to, when it refers to one."""

    root = dotted.split(".")[0]
    target = ALIAS_ROOTS.get(root)
    if target is None:
        return None
    rest = dotted[len(root) + 1 :] if "." in dotted else ""
    if not target:
        return rest or None
    return f"{target}.{rest}" if rest else target


def discover_modules(repo_root: Path) -> dict[str, Module]:
    """Find every module of the two source roots."""

    modules: dict[str, Module] = {}
    for source_root in _source_roots(repo_root):
        base = repo_root / source_root
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            name = canonical_name(path, repo_root)
            if name is None:
                continue
            modules[name] = Module(
                path=path,
                name=name,
                is_package=path.name == "__init__.py",
            )
    return modules


def _source_roots(repo_root: Path) -> list[str]:
    """Return the directories of the repository that hold importable code."""

    roots = list(SOURCE_ROOTS)
    for child in sorted(repo_root.iterdir()):
        if not child.is_dir() or child.name in SOURCE_ROOTS:
            continue
        if child.name.startswith(".") or child.name in {"node_modules", "data", "logs"}:
            continue
        if (child / "__init__.py").exists():
            roots.append(child.name)
    return roots


def read_imports(module: Module) -> list[Import]:
    """Return the absolute imports of a module.

    A relative import is resolved against the package that owns the file, so
    every edge of the graph points at the module it really reaches.
    """

    source = module.path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(module.path))

    type_only = _type_only_imports(tree)
    found: list[Import] = []
    for node in ast.walk(tree):
        kind = "type_only" if id(node) in type_only else "runtime"
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append(Import(module.name, alias.name, node.lineno, kind))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                target = _resolve_relative(module, node.level, node.module)
                if target:
                    found.append(Import(module.name, target, node.lineno, kind))
                continue
            if node.module:
                found.append(Import(module.name, node.module, node.lineno, kind))
    return found


def _type_only_imports(tree: ast.Module) -> set[int]:
    """Return the ids of the imports that only a type checker ever sees.

    An import behind a ``TYPE_CHECKING`` guard is never executed, so it
    cannot make two modules depend on each other at runtime.
    """

    marked: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.If) or not _is_type_checking(node.test):
            continue
        for statement in node.body:
            for child in ast.walk(statement):
                if isinstance(child, (ast.Import, ast.ImportFrom)):
                    marked.add(id(child))
    return marked


def _is_type_checking(test: ast.expr) -> bool:
    """Tell whether a condition is the ``TYPE_CHECKING`` guard."""

    if isinstance(test, ast.Name):
        return test.id == "TYPE_CHECKING"
    if isinstance(test, ast.Attribute):
        return test.attr == "TYPE_CHECKING"
    return False


def _resolve_relative(module: Module, level: int, tail: str | None) -> str | None:
    """Turn a relative import into the dotted name it points at."""

    parts = module.name.split(".")
    if not module.is_package:
        parts = parts[:-1]
    # One level is the package the module lives in, each further level climbs.
    climb = level - 1
    if climb > len(parts):
        return None
    base = parts[: len(parts) - climb] if climb else parts
    if not base:
        return None
    name = ".".join(base)
    if tail:
        name = f"{name}.{tail}"
    return name


def is_package_import(dotted: str, modules: dict[str, Module]) -> bool:
    """Tell whether an import names a package rather than a module."""

    if dotted in modules:
        return modules[dotted].is_package
    return False


def resolve_import(target: str, modules: dict[str, Module]) -> str | None:
    """Resolve an imported name to the module it points at.

    ``from package import module`` names the module, while
    ``import package`` names the package. The longest matching prefix wins.
    """

    parts = target.split(".")
    for end in range(len(parts), 0, -1):
        candidate = ".".join(parts[:end])
        if candidate in modules:
            return candidate
    return None


def build_graph(
    repo_root: Path,
) -> tuple[dict[str, Module], dict[str, set[str]], list[Import]]:
    """Return the modules, the edges between them and every absolute import."""

    modules = discover_modules(repo_root)
    edges: dict[str, set[str]] = {name: set() for name in modules}
    imports: list[Import] = []

    for module in modules.values():
        for entry in read_imports(module):
            imports.append(entry)
            if entry.kind != "runtime":
                continue
            resolved = resolve_import(entry.target, modules)
            if resolved is not None and resolved != module.name:
                edges[module.name].add(resolved)

    return modules, edges, imports


def strongly_connected_groups(edges: dict[str, set[str]]) -> list[list[str]]:
    """Return the groups of modules that import each other.

    The algorithm is Kosaraju's, written without recursion so a long import
    chain cannot exhaust the stack.
    """

    reverse: dict[str, set[str]] = {name: set() for name in edges}
    for source, targets in edges.items():
        for target in targets:
            reverse.setdefault(target, set()).add(source)

    visited: set[str] = set()
    order: list[str] = []
    for start in edges:
        if start in visited:
            continue
        stack = [(start, iter(edges[start]))]
        visited.add(start)
        while stack:
            node, children = stack[-1]
            advanced = False
            for child in children:
                if child not in visited:
                    visited.add(child)
                    stack.append((child, iter(edges.get(child, ()))))
                    advanced = True
                    break
            if not advanced:
                order.append(node)
                stack.pop()

    assigned: set[str] = set()
    groups: list[list[str]] = []
    for node in reversed(order):
        if node in assigned:
            continue
        group: list[str] = []
        stack = [node]
        assigned.add(node)
        while stack:
            current = stack.pop()
            group.append(current)
            for parent in reverse.get(current, ()):
                if parent not in assigned:
                    assigned.add(parent)
                    stack.append(parent)
        if len(group) > 1:
            groups.append(sorted(group))
    return sorted(groups)


def is_stdlib_or_installed(root: str) -> bool:
    """Tell whether a top level name is provided by the standard library."""

    return root in sys.stdlib_module_names
