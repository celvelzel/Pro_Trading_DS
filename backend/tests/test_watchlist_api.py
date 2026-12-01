"""
Tests for the watchlist API contract and the store that owns its file.

The watchlist store is the single owner of the on-disk watchlist contract,
so these tests pin the file path, the legacy upgrade behaviour and the
read/write round trip that the API routes rely on.
"""

import json
import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.routes import watchlist as watchlist_routes
from lobster_quant.src.data.models import Watchlist
from lobster_quant.src.storage.watchlist_store import WatchlistStore
from main import app


client = TestClient(app)


@pytest.fixture
def watchlist_file(tmp_path, monkeypatch):
    """Point the watchlist routes at an isolated file."""

    target = tmp_path / "watchlist.json"
    monkeypatch.setattr(watchlist_routes, "WATCHLIST_FILE", target)
    return target


class TestWatchlistFile:
    def test_store_writes_to_the_configured_path(self, watchlist_file):
        store = WatchlistStore(watchlist_file)

        store.save(Watchlist(symbols=["AAPL"]))

        assert watchlist_file.exists()
        assert json.loads(watchlist_file.read_text(encoding="utf-8"))["symbols"] == [
            "AAPL"
        ]


class TestWatchlistApi:
    def test_get_on_missing_file_returns_empty_watchlist(self, watchlist_file):
        response = client.get("/api/watchlist/")

        assert response.status_code == 200
        assert response.json() == {"symbols": [], "groups": {}, "tags": {}}

    def test_symbols_round_trip_through_the_api(self, watchlist_file):
        added = client.post("/api/watchlist/symbols", json={"symbol": "aapl"})

        assert added.status_code == 200
        assert added.json()["symbols"] == ["AAPL"]

        listed = client.get("/api/watchlist/")

        assert listed.status_code == 200
        assert listed.json()["symbols"] == ["AAPL"]

    def test_legacy_file_is_upgraded_on_get(self, watchlist_file):
        watchlist_file.write_text(
            json.dumps({"symbols": ["AAPL", "MSFT"], "groups": {}, "tags": {}})
        )

        response = client.get("/api/watchlist/")

        assert response.status_code == 200
        assert response.json()["groups"] == {"Default": ["AAPL", "MSFT"]}
        on_disk = json.loads(watchlist_file.read_text(encoding="utf-8"))
        assert on_disk["groups"] == {"Default": ["AAPL", "MSFT"]}

    def test_post_does_not_trigger_the_legacy_upgrade(self, watchlist_file):
        watchlist_file.write_text(
            json.dumps({"symbols": ["AAPL"], "groups": {}, "tags": {}})
        )

        response = client.post("/api/watchlist/symbols", json={"symbol": "MSFT"})

        assert response.status_code == 200
        assert response.json()["groups"] == {}
        on_disk = json.loads(watchlist_file.read_text(encoding="utf-8"))
        assert on_disk["groups"] == {}

    def test_bulk_add_populates_the_named_group(self, watchlist_file):
        response = client.post(
            "/api/watchlist/symbols/bulk",
            json={"symbols": ["aapl", "msft"], "group": "Core"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["symbols"] == ["AAPL", "MSFT"]
        assert body["groups"]["Core"] == ["AAPL", "MSFT"]

    def test_remove_symbol_clears_it_from_groups_and_tags(self, watchlist_file):
        client.post(
            "/api/watchlist/symbols/bulk",
            json={"symbols": ["AAPL"], "group": "Core"},
        )
        client.put("/api/watchlist/tags", json={"tags": {"AAPL": ["momentum"]}})

        response = client.delete("/api/watchlist/symbols/AAPL")

        assert response.status_code == 200
        body = response.json()
        assert body["symbols"] == []
        assert body["groups"]["Core"] == []
        assert body["tags"] == {}

    def test_clear_resets_everything(self, watchlist_file):
        client.post("/api/watchlist/symbols", json={"symbol": "AAPL"})

        response = client.delete("/api/watchlist/")

        assert response.status_code == 200
        assert response.json() == {"symbols": [], "groups": {}, "tags": {}}

    def test_unreadable_file_degrades_to_an_empty_watchlist(self, watchlist_file):
        watchlist_file.write_text("{broken", encoding="utf-8")

        response = client.get("/api/watchlist/")

        assert response.status_code == 200
        assert response.json() == {"symbols": [], "groups": {}, "tags": {}}
