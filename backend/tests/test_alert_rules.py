"""
Tests for the canonical alert rule evaluation.

The alerts API route and the background monitor both evaluate rules through
``services.alert_rules``, so these tests pin the condition semantics once and
check that both callers agree on them.
"""

import os
import sys
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import alert_monitor, alert_rules
from services.alert_rules import evaluate_rule


def _rule(condition: str, threshold: float, rule_id: str = "rule-1") -> dict:
    return {
        "id": rule_id,
        "symbol": "AAPL",
        "condition": condition,
        "threshold": threshold,
        "enabled": True,
    }


@pytest.fixture
def price(monkeypatch):
    """Serve a fixed price to the evaluator."""

    holder = {"value": 100.0, "error": None}

    def _reader(symbol):
        return holder["value"], holder["error"]

    monkeypatch.setattr(alert_rules, "_read_price", _reader)
    return holder


@pytest.fixture
def score(monkeypatch):
    """Serve a fixed score to the evaluator."""

    holder = {"value": 50.0, "error": None}

    def _reader(symbol):
        return holder["value"], holder["error"]

    monkeypatch.setattr(alert_rules, "_read_score", _reader)
    return holder


@pytest.fixture
def signal(monkeypatch):
    """Serve a fixed signal type to the evaluator."""

    holder = {"value": "neutral", "error": None}

    def _reader(symbol):
        return holder["value"], holder["error"]

    monkeypatch.setattr(alert_rules, "_read_signal_type", _reader)
    return holder


class TestPriceConditions:
    @pytest.mark.parametrize(
        "condition,threshold,expected",
        [
            ("price_above", 99.0, True),
            ("price_above", 100.0, False),
            ("price_above", 101.0, False),
            ("price_below", 101.0, True),
            ("price_below", 100.0, False),
            ("price_below", 99.0, False),
        ],
    )
    def test_threshold_is_compared_strictly(self, price, condition, threshold, expected):
        evaluation = evaluate_rule(_rule(condition, threshold))

        assert evaluation.triggered is expected
        assert evaluation.current_value == 100.0
        assert evaluation.error is None

    def test_triggered_message_states_the_price_and_threshold(self, price):
        evaluation = evaluate_rule(_rule("price_above", 90.0))

        assert evaluation.message == "AAPL price $100.00 is above threshold $90.00"

    def test_unavailable_price_is_reported_and_never_triggers(self, price):
        price["value"] = None
        price["error"] = "No data available for AAPL"

        evaluation = evaluate_rule(_rule("price_above", 90.0))

        assert evaluation.triggered is False
        assert evaluation.error == "No data available for AAPL"


class TestScoreConditions:
    @pytest.mark.parametrize(
        "condition,threshold,expected",
        [
            ("score_above", 49.0, True),
            ("score_above", 50.0, False),
            ("score_below", 51.0, True),
            ("score_below", 50.0, False),
        ],
    )
    def test_threshold_is_compared_strictly(self, score, condition, threshold, expected):
        evaluation = evaluate_rule(_rule(condition, threshold))

        assert evaluation.triggered is expected
        assert evaluation.current_value == 50.0

    def test_triggered_message_states_the_score_and_threshold(self, score):
        evaluation = evaluate_rule(_rule("score_below", 60.0))

        assert evaluation.message == "AAPL score 50.0 is below threshold 60.0"

    def test_unavailable_score_is_reported_and_never_triggers(self, score):
        score["value"] = None
        score["error"] = "Failed to fetch score: timeout"

        evaluation = evaluate_rule(_rule("score_above", 10.0))

        assert evaluation.triggered is False
        assert evaluation.error == "Failed to fetch score: timeout"


class TestSignalChangeCondition:
    @pytest.mark.parametrize(
        "current_signal,threshold,expected",
        [
            ("bullish", 1, False),
            ("bullish", 0, True),
            ("neutral", 0, False),
            ("neutral", 1, True),
            ("bearish", -1, False),
            ("bearish", 0, True),
        ],
    )
    def test_triggers_when_the_signal_no_longer_matches(
        self, signal, current_signal, threshold, expected
    ):
        signal["value"] = current_signal

        evaluation = evaluate_rule(_rule("signal_change", threshold))

        assert evaluation.triggered is expected
        assert evaluation.current_value == 0.0

    def test_triggered_message_states_the_new_signal(self, signal):
        signal["value"] = "bearish"

        evaluation = evaluate_rule(_rule("signal_change", 1))

        assert evaluation.message == "AAPL signal changed to bearish"

    def test_unavailable_signal_is_reported_and_never_triggers(self, signal):
        signal["value"] = None
        signal["error"] = "Failed to fetch signal type: timeout"

        evaluation = evaluate_rule(_rule("signal_change", 1))

        assert evaluation.triggered is False
        assert evaluation.error == "Failed to fetch signal type: timeout"


class TestUnsupportedCondition:
    def test_unknown_condition_is_reported_as_an_error(self):
        evaluation = evaluate_rule(_rule("moon_phase", 1))

        assert evaluation.triggered is False
        assert evaluation.error == "Unsupported condition: moon_phase"


class TestTriggeredPayload:
    def test_payload_carries_the_history_fields(self, price):
        evaluation = evaluate_rule(_rule("price_above", 90.0))

        payload = evaluation.as_triggered_payload()

        assert payload == {
            "ruleId": "rule-1",
            "symbol": "AAPL",
            "condition": "price_above",
            "threshold": 90.0,
            "currentValue": 100.0,
            "message": "AAPL price $100.00 is above threshold $90.00",
        }


class TestMonitorAgreesWithTheEvaluator:
    @pytest.mark.asyncio
    async def test_monitor_records_the_same_entry_the_evaluator_produces(
        self, tmp_path, monkeypatch, price
    ):
        data_dir = tmp_path / "data"
        data_dir.mkdir()
        monkeypatch.setattr(alert_rules, "DEFAULT_ALERT_DATA_DIR", data_dir)

        store = alert_rules.get_alert_store()
        store.create_rule(
            {"symbol": "AAPL", "condition": "price_above", "threshold": 90.0}
        )

        with patch.object(alert_monitor, "broadcast_alert") as broadcast:
            await alert_monitor._check_and_broadcast()

        expected = evaluate_rule(store.list_rules()[0])
        history = store.get_triggered_history()

        assert len(history) == 1
        assert history[0]["message"] == expected.message
        assert history[0]["currentValue"] == expected.current_value
        assert broadcast.await_count == 1

    @pytest.mark.asyncio
    async def test_monitor_skips_rules_whose_market_data_is_unavailable(
        self, tmp_path, monkeypatch, price
    ):
        data_dir = tmp_path / "data"
        data_dir.mkdir()
        monkeypatch.setattr(alert_rules, "DEFAULT_ALERT_DATA_DIR", data_dir)
        price["value"] = None
        price["error"] = "No data available for AAPL"

        store = alert_rules.get_alert_store()
        store.create_rule(
            {"symbol": "AAPL", "condition": "price_above", "threshold": 90.0}
        )

        with patch.object(alert_monitor, "broadcast_alert") as broadcast:
            await alert_monitor._check_and_broadcast()

        assert store.get_triggered_history() == []
        assert broadcast.await_count == 0

    @pytest.mark.asyncio
    async def test_monitor_skips_disabled_rules(self, tmp_path, monkeypatch, price):
        data_dir = tmp_path / "data"
        data_dir.mkdir()
        monkeypatch.setattr(alert_rules, "DEFAULT_ALERT_DATA_DIR", data_dir)

        store = alert_rules.get_alert_store()
        store.create_rule(
            {
                "symbol": "AAPL",
                "condition": "price_above",
                "threshold": 90.0,
                "enabled": False,
            }
        )

        with patch.object(alert_monitor, "broadcast_alert") as broadcast:
            await alert_monitor._check_and_broadcast()

        assert store.get_triggered_history() == []
        assert broadcast.await_count == 0
