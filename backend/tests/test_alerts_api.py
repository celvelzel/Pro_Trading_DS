"""
Tests for the alert store and the alert API contract.

The alert store is the single owner of the on-disk alert contract, so these
tests pin the file layout and the rule and history fields that the API
routes, the background monitor and strategy history all rely on.
"""

import os
import sys
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lobster_quant.src.storage.alert_store import AlertStore
from main import app
from services import alert_rules


client = TestClient(app)


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """Point the alert routes at an isolated data directory."""

    target = tmp_path / "data"
    target.mkdir()
    monkeypatch.setattr(alert_rules, "DEFAULT_ALERT_DATA_DIR", target)
    return target


def _triggered_payload(rule_id: str = "rule-1") -> dict:
    return {
        "ruleId": rule_id,
        "symbol": "AAPL",
        "condition": "price_above",
        "threshold": 100.0,
        "currentValue": 120.0,
        "message": "AAPL price $120.00 is above threshold $100.00",
    }


class TestAlertStore:
    def test_rules_and_history_use_the_documented_paths(self, data_dir):
        store = AlertStore(data_dir=str(data_dir))

        rule = store.create_rule(
            {"symbol": "aapl", "condition": "price_above", "threshold": 100.0}
        )

        assert (data_dir / "alerts" / "rules.json").exists()
        assert rule["symbol"] == "AAPL"
        assert rule["enabled"] is True
        assert rule["triggeredAt"] is None
        assert store.list_rules() == [rule]

        store.add_triggered(_triggered_payload(rule["id"]))

        assert (data_dir / "alerts" / "triggered_history.json").exists()
        assert store.get_unread_count() == 1

    def test_history_entries_carry_the_api_response_fields(self, data_dir):
        store = AlertStore(data_dir=str(data_dir))

        entry = store.add_triggered(_triggered_payload())

        assert entry["symbol"] == "AAPL"
        assert entry["condition"] == "price_above"
        assert entry["currentValue"] == 120.0
        assert entry["read"] is False
        assert entry["triggeredAt"]

        history = store.get_triggered_history()
        assert [item["id"] for item in history] == [entry["id"]]

    def test_mark_all_read_clears_the_unread_count(self, data_dir):
        store = AlertStore(data_dir=str(data_dir))
        store.add_triggered(_triggered_payload())

        store.mark_all_read()

        assert store.get_unread_count() == 0
        assert store.get_triggered_history()[0]["read"] is True

    def test_update_and_delete_report_whether_the_rule_existed(self, data_dir):
        store = AlertStore(data_dir=str(data_dir))
        rule = store.create_rule(
            {"symbol": "aapl", "condition": "price_above", "threshold": 100.0}
        )

        updated = store.update_rule(rule["id"], {"threshold": 120.0, "symbol": "msft"})

        assert updated["threshold"] == 120.0
        assert updated["symbol"] == "MSFT"
        assert store.update_rule("missing", {"threshold": 1.0}) is None
        assert store.delete_rule(rule["id"]) is True
        assert store.delete_rule(rule["id"]) is False
        assert store.list_rules() == []

    def test_unreadable_files_degrade_to_an_empty_state(self, data_dir):
        alerts_dir = data_dir / "alerts"
        alerts_dir.mkdir(parents=True)
        (alerts_dir / "rules.json").write_text("{not json", encoding="utf-8")

        store = AlertStore(data_dir=str(data_dir))

        assert store.list_rules() == []
        assert store.get_triggered_history() == []


class TestAlertsApi:
    def test_rule_endpoints_roundtrip(self, data_dir):
        created = client.post(
            "/api/alerts/rules",
            json={"symbol": "aapl", "condition": "price_above", "threshold": 100.0},
        )
        assert created.status_code == 200
        rule = created.json()
        assert rule["symbol"] == "AAPL"

        listed = client.get("/api/alerts/rules")
        assert listed.status_code == 200
        assert [item["id"] for item in listed.json()["rules"]] == [rule["id"]]

        updated = client.put(
            f"/api/alerts/rules/{rule['id']}", json={"threshold": 120.0}
        )
        assert updated.status_code == 200
        assert updated.json()["threshold"] == 120.0

        deleted = client.delete(f"/api/alerts/rules/{rule['id']}")
        assert deleted.status_code == 200
        assert client.get("/api/alerts/rules").json()["rules"] == []

    def test_triggered_endpoint_reports_the_empty_state(self, data_dir):
        response = client.get("/api/alerts/triggered")

        assert response.status_code == 200
        assert response.json() == {"alerts": [], "unreadCount": 0}

    def test_triggered_endpoint_returns_history_and_marks_it_read(self, data_dir):
        store = AlertStore(data_dir=str(data_dir))
        store.add_triggered(_triggered_payload())

        response = client.get("/api/alerts/triggered")

        assert response.status_code == 200
        body = response.json()
        assert body["unreadCount"] == 1
        assert body["alerts"][0]["symbol"] == "AAPL"

        marked = client.post("/api/alerts/read")
        assert marked.status_code == 200
        assert marked.json() == {"success": True}
        assert client.get("/api/alerts/triggered").json()["unreadCount"] == 0

    def test_triggered_endpoint_reports_unavailable_market_data(self, data_dir, monkeypatch):
        store = AlertStore(data_dir=str(data_dir))
        store.create_rule(
            {"symbol": "AAPL", "condition": "price_above", "threshold": 90.0}
        )
        monkeypatch.setattr(
            alert_rules, "_read_price", lambda symbol: (None, "No data available for AAPL")
        )

        response = client.get("/api/alerts/triggered")

        assert response.status_code == 503
        body = response.json()
        error = body["error"]
        assert error["code"] == "DATA_UNAVAILABLE"
        assert error["detail"] == "No data available for AAPL"
        assert error["source"] == "yfinance"
        assert body["request_id"]


class TestStrategySignalsEndpoint:
    def test_returns_alert_history_for_the_strategy(self, data_dir):
        store = AlertStore(data_dir=str(data_dir))
        store.add_triggered(_triggered_payload())

        manager = MagicMock()
        manager.get_strategy.return_value = MagicMock(id="strategy-1")

        with patch(
            "lobster_quant.src.core.strategy_manager.StrategyManager",
            return_value=manager,
        ):
            response = client.get("/api/strategy/strategy-1/signals")

        assert response.status_code == 200
        body = response.json()
        assert len(body) == 1
        assert body[0]["symbol"] == "AAPL"
        assert body[0]["condition"] == "price_above"

    def test_unknown_strategy_still_returns_not_found(self, data_dir):
        manager = MagicMock()
        manager.get_strategy.return_value = None

        with patch(
            "lobster_quant.src.core.strategy_manager.StrategyManager",
            return_value=manager,
        ):
            response = client.get("/api/strategy/missing/signals")

        assert response.status_code == 404
