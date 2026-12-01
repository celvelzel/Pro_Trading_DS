"""
Tests for the options endpoint contract.

The endpoint serves a real options chain and nothing else. A number derived
from daily bars is not options data, so a missing chain has to be reported
as unavailable instead of being replaced by an estimate.
"""

import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import cache as api_cache
from main import app


client = TestClient(app)

PROVIDER_PATH = "lobster_quant.src.data.providers.options_provider"


@pytest.fixture(autouse=True)
def clear_options_cache():
    """Keep every test independent of the response cache."""

    api_cache.cache_clear("options")
    yield
    api_cache.cache_clear("options")


class _StubProvider:
    """Options provider stand-in that records how it was used."""

    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error
        self.calls: list[str] = []

    def fetch_options(self, symbol: str):
        self.calls.append(symbol)
        if self._error is not None:
            raise self._error
        return self._result


@pytest.fixture
def options_result():
    from lobster_quant.src.data.providers.options_provider import OptionsResult

    return OptionsResult(
        max_pain=187.5,
        put_call_ratio=0.85,
        support=[180.0, 175.0],
        resistance=[195.0],
        is_real=True,
        expiration="2026-01-16",
    )


class TestOptionsApi:
    def test_real_chain_is_served_without_an_estimate(
        self, monkeypatch, options_result
    ):
        provider = _StubProvider(result=options_result)
        monkeypatch.setattr(f"{PROVIDER_PATH}.get_options_provider", lambda: provider)

        response = client.get("/api/stocks/AAPL/options")

        assert response.status_code == 200
        body = response.json()
        assert body["maxPain"] == 187.5
        assert body["putCallRatio"] == 0.85
        assert body["support"] == [180.0, 175.0]
        assert body["resistance"] == [195.0]
        assert body["estimated"] is False
        assert body["estimationMethod"] == "yfinance-option-chain"

    def test_missing_chain_is_reported_as_unavailable(self, monkeypatch):
        provider = _StubProvider(result=None)
        monkeypatch.setattr(f"{PROVIDER_PATH}.get_options_provider", lambda: provider)

        response = client.get("/api/stocks/NOPE/options")

        assert response.status_code == 503
        body = response.json()
        assert body["error"]["code"] == "DATA_UNAVAILABLE"
        assert body["error"]["source"] == "yfinance"
        assert "期权链" in body["detail"]

    def test_missing_chain_does_not_consult_the_price_engine(
        self, monkeypatch
    ):
        """The price based fallback is gone: no daily bars are read."""

        provider = _StubProvider(result=None)
        monkeypatch.setattr(f"{PROVIDER_PATH}.get_options_provider", lambda: provider)

        def _fail(*args, **kwargs):
            raise AssertionError("the price engine must not be used for options")

        monkeypatch.setattr(
            "lobster_quant.src.core.data_engine.DataEngine.fetch_stock", _fail
        )

        response = client.get("/api/stocks/NOPE/options")

        assert response.status_code == 503
        assert provider.calls == ["NOPE"]

    def test_unexpected_failure_is_an_internal_error(self, monkeypatch):
        provider = _StubProvider(error=RuntimeError("provider exploded"))
        monkeypatch.setattr(f"{PROVIDER_PATH}.get_options_provider", lambda: provider)

        response = client.get("/api/stocks/AAPL/options")

        assert response.status_code == 500
        body = response.json()
        assert body["error"]["code"] == "INTERNAL_ERROR"

    def test_a_served_chain_is_cached(self, monkeypatch, options_result):
        provider = _StubProvider(result=options_result)
        monkeypatch.setattr(f"{PROVIDER_PATH}.get_options_provider", lambda: provider)

        first = client.get("/api/stocks/AAPL/options")
        second = client.get("/api/stocks/AAPL/options")

        assert first.status_code == 200
        assert second.status_code == 200
        assert second.json() == first.json()
        assert provider.calls == ["AAPL"]
