"""The typed financial API is additive to the existing General agent router."""

from main import app


def test_financial_routes_are_registered_without_replacing_general_routes():
    paths = app.openapi()["paths"]
    operations = {
        (path, method.upper())
        for path, methods in paths.items()
        for method in methods
    }

    assert {
        ("/api/financial/market-investigations", "POST"),
        ("/api/financial/portfolio-reviews", "POST"),
        ("/api/financial/combined-reviews", "POST"),
        ("/api/financial/runs/{run_id}", "GET"),
        ("/api/financial/runs/{run_id}/approve", "POST"),
        ("/api/financial/runs/{run_id}/pause", "POST"),
        ("/api/financial/runs/{run_id}/resume", "POST"),
        ("/api/financial/runs/{run_id}/cancel", "POST"),
    } <= operations
    assert ("/api/agent/runs", "POST") in operations
    assert ("/api/agent/runs/{run_id}/events", "GET") in operations
