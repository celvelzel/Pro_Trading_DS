import json
from datetime import timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tools.migrate_custom_strategies import PRESETS, preview, stage


def _record(directory: Path, name: str, updated: str, strategy_id: str = "migration-test") -> Path:
    directory.mkdir(exist_ok=True)
    fields = json.loads((PRESETS / "balanced.json").read_text(encoding="utf-8"))
    fields.update(id=strategy_id, name=name, isPreset=False, updatedAt=updated)
    path = directory / f"{strategy_id}.json"
    path.write_text(json.dumps(fields), encoding="utf-8")
    return path


def test_preview_conflicts_and_atomic_stage(tmp_path):
    old = tmp_path / "old"
    new = tmp_path / "new"
    old_file = _record(old, "Old", "2026-11-29T12:00:00")
    new_file = _record(new, "New", "2026-12-01T12:00:00")
    report, _ = preview([old, new], None)
    assert report["records"][0]["winner"] is None

    report, files = preview([old, new, old], timezone.utc)
    assert report["records"][0]["winner"] == str(new_file)
    destination = tmp_path / "custom"
    stage(destination, files)
    stage(destination, files)
    assert (destination / new_file.name).read_bytes() == new_file.read_bytes()
    (destination / new_file.name).write_text("edited since cutover", encoding="utf-8")
    with pytest.raises(ValueError, match="different data"):
        stage(destination, files)
    assert (destination / new_file.name).read_text(encoding="utf-8") == "edited since cutover"
    assert json.loads(old_file.read_text(encoding="utf-8"))["name"] == "Old"


def test_preview_reports_damaged_records_and_preset_collision(tmp_path):
    source = tmp_path / "old"
    _record(source, "Conflicting preset", "2026-12-01T12:00:00Z", strategy_id="balanced")
    (source / "broken.json").write_text("{", encoding="utf-8")
    report, files = preview([source], None)
    assert len(report["issues"]) == 2
    assert not files
    assert (source / "broken.json").read_text(encoding="utf-8") == "{"


def test_interrupted_stage_leaves_destination_unpublished(tmp_path, monkeypatch):
    source = tmp_path / "old"
    original = _record(source, "Original", "2026-12-01T12:00:00Z")
    _, files = preview([source], None)
    destination = tmp_path / "custom"

    def fail(*_args):
        raise PermissionError("simulated staging failure")

    with monkeypatch.context() as setting:
        setting.setattr(Path, "write_bytes", fail)
        with pytest.raises(PermissionError, match="simulated staging failure"):
            stage(destination, files)
    assert not destination.exists()
    assert original.read_bytes() == files[original.name]
    stage(destination, files)
    assert (destination / original.name).read_bytes() == files[original.name]


def test_configured_strategy_is_available_across_api_entry_points(tmp_path, monkeypatch):
    from api.routes import strategy_history
    from main import app

    from lobster_quant.src.config import settings
    from lobster_quant.src.core import data_engine
    from lobster_quant.src.core.scheduler import SimulationScheduler
    from lobster_quant.src.core.trade_simulator import TradeSimulator

    source = tmp_path / "old"
    record = _record(source, "Migrated", "2026-12-01T12:00:00Z")
    _, files = preview([source], None)
    destination = tmp_path / "custom"
    stage(destination, files)
    monkeypatch.setenv("STRATEGY_CUSTOM_DIR", str(destination))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(strategy_history, "DATA_DIR", str(tmp_path / "history"))
    monkeypatch.setattr(settings, "_settings", settings.Settings(
        us_data_sources="mock", hk_data_sources="mock", a_data_provider="mock"
    ))
    monkeypatch.setattr(data_engine, "_data_engine", None)
    monkeypatch.setitem(SimulationScheduler._MARKET_STOCK_LISTS, "US", ["AAPL"])
    client = TestClient(app)
    strategy_id = record.stem
    root = "/api/strategy/strategies"
    listing = client.get(root)
    assert listing.status_code == 200
    assert {entry["id"] for entry in listing.json()} >= {"balanced", strategy_id}

    edit = client.put(f"{root}/{strategy_id}", json={"name": "Updated after migration"})
    assert edit.status_code == 200
    assert client.get(f"{root}/{strategy_id}").json()["name"] == "Updated after migration"
    assert client.get(f"/api/strategy/{strategy_id}/simulations").status_code == 200

    single = client.post("/api/backtest/backtest/strategy", params={
        "symbol": "AAPL", "strategy_id": strategy_id,
    })
    assert single.status_code == 200, single.text
    assert single.json()["strategy_name"] == "Updated after migration"
    portfolio = client.post("/api/backtest/backtest/portfolio", params=[
        ("symbols", "AAPL"), ("symbols", "MSFT"), ("strategy_id", strategy_id),
    ])
    assert portfolio.status_code == 200, portfolio.text
    assert portfolio.json()["strategy_name"] == "Updated after migration"
    simulation = client.post("/api/simulation/run", json={"strategyId": strategy_id, "market": "US"})
    assert simulation.status_code == 200, simulation.text
    assert simulation.json()["status"] == "success", simulation.text
    assert client.get("/api/simulation/snapshots", params={"strategy_id": strategy_id}).json()

    scheduler = SimulationScheduler(strategy_custom_dir=destination)
    assert scheduler.strategy_manager.get_strategy(strategy_id).name == "Updated after migration"
    assert scheduler.simulator.strategy_manager.get_strategy(strategy_id).name == "Updated after migration"
    assert TradeSimulator(strategy_custom_dir=destination).store.data_dir == Path("data")
    assert json.loads(record.read_text(encoding="utf-8"))["name"] == "Migrated"
