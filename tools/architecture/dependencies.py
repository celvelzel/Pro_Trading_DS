"""
The dependencies the repository declares and the ones its code imports.

Two files are the authority for what the repository needs:

* ``lobster_quant/pyproject.toml`` for the quant package;
* ``backend/requirements.txt`` for the service.

The Dockerfile installs both, so a package that only one of them names is a
package that a fresh environment is missing.
"""

from __future__ import annotations

import re
from pathlib import Path

import tomllib

QUANT_PYPROJECT = Path("lobster_quant") / "pyproject.toml"
BACKEND_REQUIREMENTS = Path("backend") / "requirements.txt"

#: The distribution that provides an imported module.
MODULE_TO_DISTRIBUTION = {
    "aiosqlite": "aiosqlite",
    "akshare": "akshare",
    "alembic": "alembic",
    "asyncpg": "asyncpg",
    "celery": "celery",
    "exchange_calendars": "exchange-calendars",
    "fastapi": "fastapi",
    "httpx": "httpx",
    "kombu": "kombu",
    "markdown_it": "markdown-it-py",
    "multipart": "python-multipart",
    "numpy": "numpy",
    "pandas": "pandas",
    "plotly": "plotly",
    "psycopg": "psycopg",
    "pgvector": "pgvector",
    "pydantic": "pydantic",
    "pydantic_settings": "pydantic-settings",
    "pytest": "pytest",
    "pypdf": "pypdf",
    "redis": "redis",
    "requests": "requests",
    "sqlalchemy": "SQLAlchemy",
    "starlette": "starlette",
    "streamlit": "streamlit",
    "uvicorn": "uvicorn",
    "yfinance": "yfinance",
}

_REQUIREMENT = re.compile(r"^\s*([A-Za-z0-9._-]+)")


def normalize(name: str) -> str:
    """Normalize a distribution name the way packaging does."""

    base = re.split(r"[<>=!~\[;\s]", name, maxsplit=1)[0]
    return re.sub(r"[-_.]+", "-", base).lower()


def _requirement_names(text: str) -> set[str]:
    names: set[str] = set()
    for line in text.splitlines():
        stripped = line.split("#", 1)[0].strip()
        if not stripped or stripped.startswith("-"):
            continue
        match = _REQUIREMENT.match(stripped)
        if match:
            names.add(normalize(match.group(1)))
    return names


def quant_dependencies(repo_root: Path) -> set[str]:
    """Return the runtime dependencies the quant package declares."""

    with (repo_root / QUANT_PYPROJECT).open("rb") as handle:
        project = tomllib.load(handle)["project"]
    return {normalize(name) for name in project.get("dependencies", [])}


def quant_dev_dependencies(repo_root: Path) -> set[str]:
    """Return the development dependencies the quant package declares."""

    with (repo_root / QUANT_PYPROJECT).open("rb") as handle:
        project = tomllib.load(handle)["project"]
    dev = project.get("optional-dependencies", {}).get("dev", [])
    return {normalize(name) for name in dev}


def backend_dependencies(repo_root: Path) -> set[str]:
    """Return the dependencies the backend service declares."""

    text = (repo_root / BACKEND_REQUIREMENTS).read_text(encoding="utf-8")
    return _requirement_names(text)


def declared_dependencies(repo_root: Path) -> set[str]:
    """Return every distribution the repository declares."""

    return (
        quant_dependencies(repo_root)
        | quant_dev_dependencies(repo_root)
        | backend_dependencies(repo_root)
    )


def distribution_for(module_root: str) -> str | None:
    """Return the distribution that provides a module, when it is known."""

    return MODULE_TO_DISTRIBUTION.get(module_root)
