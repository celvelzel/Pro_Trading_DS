"""The compute queue is handed a job identifier, never a worker module."""

from __future__ import annotations


def test_the_queue_adapter_passes_the_job_to_the_dispatcher_it_is_given():
    from services.compute_queue import enqueue_backtest_job

    dispatched: list[str] = []
    enqueue_backtest_job("job-1", dispatcher=dispatched.append)

    assert dispatched == ["job-1"]


def test_the_queue_adapter_reaches_the_worker_only_when_it_has_to(monkeypatch):
    import workers.compute_tasks as compute_tasks
    from services.compute_queue import enqueue_backtest_job

    dispatched: list[str] = []
    monkeypatch.setattr(compute_tasks.run_backtest_job, "delay", dispatched.append)

    enqueue_backtest_job("job-2")

    assert dispatched == ["job-2"]


def test_the_agent_layer_does_not_import_the_worker_layer():
    from pathlib import Path

    from tools.architecture.module_graph import build_graph

    repo_root = Path(__file__).resolve().parents[2]
    _modules, edges, _imports = build_graph(repo_root)

    assert "workers.compute_tasks" not in edges.get("agent.tools.backtest", set())
