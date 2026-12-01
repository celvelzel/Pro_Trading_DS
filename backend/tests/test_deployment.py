"""
Contract tests for the deployment parameters.

The backend reads its deployment parameters in one module. These tests make
that a rule rather than a habit: no other module may read the environment
directly, every variable that is read has to be declared and explained, and
the example file has to mention each of them.
"""

import os
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deployment import DECLARED_VARIABLES


BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = BACKEND_ROOT.parent
ENVIRONMENT_EXAMPLE = REPOSITORY_ROOT / ".env.example"
COMPOSE_FILE = REPOSITORY_ROOT / "compose.yaml"
DEPLOYMENT_MODULE = BACKEND_ROOT / "deployment.py"

READ_PATTERN = re.compile(r"os\.getenv\(|os\.environ|environ\.get\(")
NAME_PATTERN = re.compile(r"""["']([A-Z][A-Z0-9_]*)["']""")


def _production_modules() -> list[Path]:
    """Return the backend modules that run in production."""

    modules = []
    for path in BACKEND_ROOT.rglob("*.py"):
        relative = path.relative_to(BACKEND_ROOT)
        if relative.parts[0] in {"tests", "migrations", "__pycache__"}:
            continue
        if path == DEPLOYMENT_MODULE:
            continue
        modules.append(path)
    return modules


def _documented_variables() -> set[str]:
    """Return the variable names the example file mentions."""

    names = set()
    for line in ENVIRONMENT_EXAMPLE.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        names.add(stripped.split("=", 1)[0].strip())
    return names


def _service_environment(service: str) -> dict[str, str]:
    """Return the environment of one service in the Compose file."""

    lines = COMPOSE_FILE.read_text(encoding="utf-8").splitlines()
    result: dict[str, str] = {}
    inside = False
    in_environment = False
    for line in lines:
        if line.startswith("  ") and not line.startswith("    ") and line.endswith(":"):
            inside = line.strip() == f"{service}:"
            in_environment = False
            continue
        if not inside:
            continue
        if line.strip() == "environment:":
            in_environment = True
            continue
        if in_environment:
            if not line.startswith("      ") or not line.strip():
                in_environment = False
                continue
            key, _, value = line.strip().partition(":")
            result[key.strip()] = value.strip()
    return result


class TestEnvironmentIsReadInOnePlace:
    def test_no_other_module_reads_the_environment(self):
        offenders = [
            str(path.relative_to(REPOSITORY_ROOT))
            for path in _production_modules()
            if READ_PATTERN.search(path.read_text(encoding="utf-8"))
        ]

        assert offenders == []

    def test_every_read_variable_is_declared(self):
        source = DEPLOYMENT_MODULE.read_text(encoding="utf-8")
        read_names = set(NAME_PATTERN.findall(source))

        assert read_names <= set(DECLARED_VARIABLES)

    def test_every_declared_variable_is_actually_read(self):
        source = DEPLOYMENT_MODULE.read_text(encoding="utf-8")
        read_names = set(NAME_PATTERN.findall(source))

        assert set(DECLARED_VARIABLES) <= read_names

    def test_every_declared_variable_has_a_purpose(self):
        for name, purpose in DECLARED_VARIABLES.items():
            assert purpose.strip(), f"{name} has no explanation"


class TestExampleFile:
    def test_the_example_file_exists(self):
        assert ENVIRONMENT_EXAMPLE.exists()

    def test_every_declared_variable_is_documented(self):
        documented = _documented_variables()

        missing = sorted(set(DECLARED_VARIABLES) - documented)

        assert missing == []


class TestComposePassesTheParameters:
    """A parameter that the Compose file does not forward never reaches the app."""

    @pytest.mark.parametrize(
        "service",
        ["api", "worker-agent", "worker-compute"],
    )
    def test_the_provider_variables_reach_every_service(self, service):
        environment = _service_environment(service)

        assert "AI_BASE_URL" in environment
        assert "AI_API_KEY" in environment
        assert "AI_EMBEDDING_MODEL" in environment
        assert "AI_EMBEDDING_DIMENSION" in environment
        assert "AI_EMBEDDING_TIMEOUT_SECONDS" in environment

    def test_the_financial_provider_reaches_the_services_that_use_it(self):
        for service in ["api", "worker-agent"]:
            environment = _service_environment(service)

            assert "FINANCIAL_CONFIG_PATH" in environment
            assert "FINANCIAL_AI_BASE_URL" in environment
            assert "FINANCIAL_AI_MODEL" in environment
            assert "FINANCIAL_AI_API_KEY" in environment

    def test_the_document_storage_reaches_the_workers(self):
        for service in ["worker-agent", "worker-compute"]:
            environment = _service_environment(service)

            assert "DOCUMENT_STORAGE_DIR" in environment

    def test_the_api_knows_where_the_alerts_live(self):
        environment = _service_environment("api")

        assert "ALERT_DATA_DIR" in environment

    def test_every_forwarded_variable_is_declared_or_known_to_compose(self):
        known = set(DECLARED_VARIABLES) | {
            "POSTGRES_DB",
            "POSTGRES_USER",
            "POSTGRES_PASSWORD",
            "NEXT_PUBLIC_API_URL",
        }

        for service in ["migrate", "api", "worker-agent", "worker-compute", "web"]:
            for name in _service_environment(service):
                assert name in known, f"{service} forwards the undeclared {name}"
