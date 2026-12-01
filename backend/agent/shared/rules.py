"""The pure financial rules that the shared services all need.

These rules decide nothing about state. They name the terminal states, read
a timepoint, and carry the failures the services agree on. They live in
their own module so that a service can use them without importing another
service, which is what keeps the shared package free of import cycles.
"""

from __future__ import annotations

from datetime import datetime, timezone

TERMINAL = frozenset({"completed", "failed", "cancelled", "expired"})


def utcnow() -> datetime:
    """Return the current time in UTC."""

    return datetime.now(timezone.utc)


def aware(value: datetime) -> datetime:
    """Return a timepoint in UTC, reading a naive value as UTC."""

    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class FinancialConflict(RuntimeError):  # noqa: N818 - the name is part of the published contract
    """The request conflicts with the state that is already persisted."""

    status_code = 409


class FinancialExecutionProfileError(ValueError):
    """The injected assembly cannot execute this run's immutable provenance."""


class BudgetExhausted(RuntimeError):  # noqa: N818 - the name is part of the published contract
    """The run has no budget left for the requested work."""

    code = "budget_exhausted"


class RunInterrupted(FinancialConflict):
    """The run lost its claim while it was working."""
