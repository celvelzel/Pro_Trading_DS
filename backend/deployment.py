"""
Deployment parameters read from the environment.

Every environment variable the backend reads is declared here once, with its
default and its purpose. The example file, the Compose file and the contract
test all read this list, so a variable cannot be introduced without being
documented and a documented variable cannot quietly stop being read.

Call sites use the accessors below instead of reading ``os.environ``
directly; the contract test enforces that.
"""

import os
from pathlib import Path

#: Every environment variable the backend reads, with the reason it exists.
DECLARED_VARIABLES: dict[str, str] = {
    "DATABASE_URL": "SQLAlchemy URL for the API and the workers.",
    "REDIS_URL": "Redis URL for the queue; unset keeps the API in inline mode.",
    "AI_BASE_URL": "Base URL of the OpenAI compatible provider.",
    "AI_API_KEY": "Credential for the general assistant provider.",
    "AI_MODEL": "Model the general assistant talks to.",
    "AI_EMBEDDING_MODEL": "Embedding model; fake-384 keeps the search offline.",
    "AI_EMBEDDING_DIMENSION": "Number of dimensions of an embedding vector.",
    "AI_EMBEDDING_TIMEOUT_SECONDS": "Timeout of a single embedding request.",
    "AGENT_DATA_DIR": "Directory that holds the local SQLite database.",
    "AGENT_TASK_SOFT_TIMEOUT": "Soft time limit of a worker task, in seconds.",
    "AGENT_TASK_HARD_TIMEOUT": "Hard time limit of a worker task, in seconds.",
    "STRATEGY_CUSTOM_DIR": "Absolute directory for self-authored strategies after migration.",
    "ALERT_DATA_DIR": "Directory that holds the alert rules and their history.",
    "DOCUMENT_STORAGE_DIR": "Directory that holds the uploaded documents.",
    "FINANCIAL_CONFIG_PATH": "File with the financial model configuration.",
    "FINANCIAL_AI_BASE_URL": "Base URL of the financial model provider.",
    "FINANCIAL_AI_MODEL": "Model the financial workflows talk to.",
    "FINANCIAL_AI_API_KEY": "Credential for the financial model provider.",
    "FINANCIAL_PORTFOLIO_DIR": "Directory that holds the real holdings and cash.",
    "FINANCIAL_CLASSIFICATIONS_FILE": "File with the financial classifications.",
    "APP_COMMIT": "Version recorded with every job.",
}

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Database and queue
# ---------------------------------------------------------------------------


def database_url() -> str:
    """Return the configured database URL, or an empty string for local SQLite."""

    return os.getenv("DATABASE_URL", "").strip()


def agent_data_dir() -> Path:
    """Return the directory that holds the local SQLite database."""

    return Path(os.getenv("AGENT_DATA_DIR", "data"))


def redis_url() -> str:
    """Return the configured Redis URL, or an empty string for inline mode."""

    return os.getenv("REDIS_URL", "")


def celery_broker_url() -> str:
    """Return the Redis URL the workers use as broker and result backend."""

    return os.getenv("REDIS_URL", "redis://localhost:6379/0")


def agent_task_soft_timeout() -> int:
    """Return the soft time limit of a worker task, in seconds."""

    return int(os.getenv("AGENT_TASK_SOFT_TIMEOUT", "300"))


def agent_task_hard_timeout() -> int:
    """Return the hard time limit of a worker task, in seconds."""

    return int(os.getenv("AGENT_TASK_HARD_TIMEOUT", "360"))


def app_commit() -> str:
    """Return the version to record with a job."""

    return os.getenv("APP_COMMIT", "unknown")


# ---------------------------------------------------------------------------
# Model providers
# ---------------------------------------------------------------------------


def ai_base_url() -> str:
    """Return the base URL of the OpenAI compatible provider."""

    return os.getenv("AI_BASE_URL", "https://api.openai.com/v1")


def ai_api_key() -> str:
    """Return the credential of the general assistant provider."""

    return os.getenv("AI_API_KEY", "").strip()


def ai_model() -> str:
    """Return the model the general assistant talks to."""

    return os.getenv("AI_MODEL", "gpt-4o-mini")


def ai_embedding_model() -> str:
    """Return the embedding model; fake-384 keeps the search offline."""

    return os.getenv("AI_EMBEDDING_MODEL", "fake-384")


def ai_embedding_dimension() -> int:
    """Return the number of dimensions of an embedding vector."""

    return int(os.getenv("AI_EMBEDDING_DIMENSION", "384"))


def ai_embedding_timeout_seconds() -> float:
    """Return the timeout of a single embedding request."""

    return float(os.getenv("AI_EMBEDDING_TIMEOUT_SECONDS", "30"))


def financial_config_path() -> Path:
    """Return the file that holds the financial model configuration."""

    return Path(os.getenv("FINANCIAL_CONFIG_PATH", str(REPOSITORY_ROOT / "financial-mas.json")))


def financial_ai_base_url() -> str | None:
    """Return the base URL of the financial model provider, when set."""

    return os.getenv("FINANCIAL_AI_BASE_URL")


def financial_ai_model() -> str | None:
    """Return the model the financial workflows talk to, when set."""

    return os.getenv("FINANCIAL_AI_MODEL")


def financial_ai_api_key() -> str | None:
    """Return the credential of the financial model provider, when set."""

    return os.getenv("FINANCIAL_AI_API_KEY")


# ---------------------------------------------------------------------------
# File locations
# ---------------------------------------------------------------------------


def alert_data_dir_override() -> Path | None:
    """Return the directory that holds the alert rules, when overridden."""

    override = os.getenv("ALERT_DATA_DIR", "").strip()
    return Path(override) if override else None


def document_storage_dir() -> Path:
    """Return the directory that holds the uploaded documents."""

    return Path(os.getenv("DOCUMENT_STORAGE_DIR", "data/documents"))


def financial_portfolio_dir() -> Path:
    """Return the directory that holds the real holdings and cash."""

    return Path(os.getenv("FINANCIAL_PORTFOLIO_DIR", "data/portfolio"))


def financial_classifications_file() -> Path:
    """Return the file that holds the financial classifications."""

    return Path(
        os.getenv(
            "FINANCIAL_CLASSIFICATIONS_FILE",
            str(REPOSITORY_ROOT / "financial-classifications.json"),
        )
    )


def strategy_custom_dir() -> Path | None:
    """Enable the migrated custom strategy store only when explicitly configured."""
    value = os.getenv("STRATEGY_CUSTOM_DIR", "").strip()
    if not value:
        return None
    path = Path(value)
    if not path.is_absolute() or not path.is_dir():
        raise ValueError("STRATEGY_CUSTOM_DIR must be an existing absolute directory")
    return path.resolve()
