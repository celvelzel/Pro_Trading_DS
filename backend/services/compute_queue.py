"""The one place that hands a persisted compute job to the compute queue."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

JobDispatcher = Callable[[str], Any]


def enqueue_backtest_job(job_id: str, dispatcher: JobDispatcher | None = None) -> None:
    """Send a persisted backtest job to the compute queue.

    The caller owns the job; it does not know how the queue works. It hands
    over the job identifier and the queue adapter takes care of the rest.
    The worker module is imported at the point where the queue is really
    needed, so the agent layer never reaches into the worker layer.
    """

    if dispatcher is None:
        from workers.compute_tasks import run_backtest_job

        dispatcher = run_backtest_job.delay
    dispatcher(job_id)
