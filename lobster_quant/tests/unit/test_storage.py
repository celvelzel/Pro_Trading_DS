"""
Unit tests for storage layer.
"""

import json
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from lobster_quant.src.data.models import (
    BacktestResult,
    DailySnapshot,
    SimulatedTrade,
    Strategy,
    StrategyParams,
    Watchlist,
)
from lobster_quant.src.storage import BacktestStore, SimulationStore, StrategyStore
from lobster_quant.src.storage.json_io import read_json, write_json
from lobster_quant.src.storage.portfolio_store import PortfolioStore
from lobster_quant.src.storage.watchlist_store import WatchlistStore


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp_path = tempfile.mkdtemp()
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def sample_strategy():
    """Create a sample strategy for testing."""
    return Strategy(
        id="test_strategy_001",
        name="Test Strategy",
        description="A test strategy",
        params=StrategyParams(
            holdingDays=20,
            minScore=60,
            slippagePct=0.001,
            commissionPct=0.001,
            positionSizing="fixed",
            positionSize=0.1,
            initialCapital=100000,
            maxPositions=5,
        ),
        logic="default",
        isPreset=False,
        createdAt=datetime.now(),
    )


@pytest.fixture
def sample_backtest_result():
    """Create a sample backtest result for testing."""
    return BacktestResult(
        symbol="AAPL",
        win_rate=0.6,
        avg_return=0.05,
        profit_factor=1.5,
        max_drawdown=0.1,
        cumulative_return=0.25,
        best_trade=0.15,
        worst_trade=-0.05,
        start_date=datetime(2026, 1, 1),
        end_date=datetime(2026, 5, 26),
    )


@pytest.fixture
def sample_trade():
    """Create a sample simulated trade for testing."""
    return SimulatedTrade(
        id="trade_001",
        strategyId="test_strategy_001",
        symbol="AAPL",
        entryDate="2026-05-20",
        entryPrice=150.0,
        shares=100,
        status="open",
    )


@pytest.fixture
def sample_snapshot():
    """Create a sample daily snapshot for testing."""
    return DailySnapshot(
        date="2026-05-26",
        strategyId="test_strategy_001",
        selectedStocks=[{"symbol": "AAPL", "score": 85}],
        openTrades=[],
        closedTrades=[],
        portfolioValue=100000.0,
        cash=50000.0,
        invested=50000.0,
    )


class TestStrategyStore:
    """Tests for StrategyStore."""

    def test_init_creates_directories(self, temp_dir):
        """Test that initialization creates required directories."""
        _ = StrategyStore(data_dir=temp_dir)
        assert Path(temp_dir, "strategies", "presets").exists()
        assert Path(temp_dir, "strategies", "custom").exists()

    def test_save_and_get_strategy(self, temp_dir, sample_strategy):
        """Test saving and retrieving a strategy."""
        store = StrategyStore(data_dir=temp_dir)
        store.save_strategy(sample_strategy)

        retrieved = store.get_strategy("test_strategy_001")
        assert retrieved is not None
        assert retrieved.id == "test_strategy_001"
        assert retrieved.name == "Test Strategy"

    def test_list_strategies(self, temp_dir, sample_strategy):
        """Test listing all strategies."""
        store = StrategyStore(data_dir=temp_dir)
        store.save_strategy(sample_strategy)

        strategies = store.list_strategies()
        assert len(strategies) >= 1
        assert any(s.id == "test_strategy_001" for s in strategies)

    def test_delete_strategy(self, temp_dir, sample_strategy):
        """Test deleting a custom strategy."""
        store = StrategyStore(data_dir=temp_dir)
        store.save_strategy(sample_strategy)

        result = store.delete_strategy("test_strategy_001")
        assert result is True

        retrieved = store.get_strategy("test_strategy_001")
        assert retrieved is None

    def test_delete_nonexistent_strategy(self, temp_dir):
        """Test deleting a non-existent strategy."""
        store = StrategyStore(data_dir=temp_dir)
        result = store.delete_strategy("nonexistent")
        assert result is False

    def test_cannot_save_preset(self, temp_dir):
        """Test that preset strategies cannot be saved."""
        store = StrategyStore(data_dir=temp_dir)

        preset = Strategy(
            id="preset_001",
            name="Preset",
            description="A preset strategy",
            params=StrategyParams(),
            isPreset=True,
            createdAt=datetime.now(),
        )

        with pytest.raises(ValueError, match="Cannot save preset strategies"):
            store.save_strategy(preset)

    def test_cannot_delete_preset(self, temp_dir):
        """Test that preset strategies cannot be deleted."""
        store = StrategyStore(data_dir=temp_dir)

        # Create a preset file manually
        preset_file = Path(temp_dir, "strategies", "presets", "preset_001.json")
        preset_file.write_text('{"id": "preset_001", "isPreset": true}')

        with pytest.raises(ValueError, match="Cannot delete preset strategies"):
            store.delete_strategy("preset_001")


class TestBacktestStore:
    """Tests for BacktestStore."""

    def test_init_creates_directories(self, temp_dir):
        """Test that initialization creates required directories."""
        _ = BacktestStore(data_dir=temp_dir)
        assert Path(temp_dir, "backtest_results").exists()

    def test_save_and_get_result(self, temp_dir, sample_backtest_result):
        """Test saving and retrieving a backtest result."""
        store = BacktestStore(data_dir=temp_dir)
        result_id = store.save_result(sample_backtest_result)

        assert result_id is not None
        assert result_id.startswith("result_")

        retrieved = store.get_result(result_id)
        assert retrieved is not None
        assert retrieved.symbol == "AAPL"

    def test_list_results(self, temp_dir, sample_backtest_result):
        """Test listing backtest results."""
        store = BacktestStore(data_dir=temp_dir)
        store.save_result(sample_backtest_result)

        results = store.list_results()
        assert len(results) >= 1

    def test_get_nonexistent_result(self, temp_dir):
        """Test getting a non-existent result."""
        store = BacktestStore(data_dir=temp_dir)
        result = store.get_result("nonexistent")
        assert result is None


class TestSimulationStore:
    """Tests for SimulationStore."""

    def test_init_creates_directories(self, temp_dir):
        """Test that initialization creates required directories."""
        _ = SimulationStore(data_dir=temp_dir)
        assert Path(temp_dir, "simulation", "trades").exists()
        assert Path(temp_dir, "simulation", "snapshots").exists()

    def test_save_and_get_trades(self, temp_dir, sample_trade):
        """Test saving and retrieving trades."""
        store = SimulationStore(data_dir=temp_dir)
        store.save_trade(sample_trade)

        trades = store.get_trades("test_strategy_001")
        assert len(trades) == 1
        assert trades[0].id == "trade_001"

    def test_get_trades_by_status(self, temp_dir, sample_trade):
        """Test filtering trades by status."""
        store = SimulationStore(data_dir=temp_dir)
        store.save_trade(sample_trade)

        # Get open trades
        open_trades = store.get_trades("test_strategy_001", status="open")
        assert len(open_trades) == 1

        # Get closed trades (should be empty)
        closed_trades = store.get_trades("test_strategy_001", status="closed")
        assert len(closed_trades) == 0

    def test_save_and_get_snapshots(self, temp_dir, sample_snapshot):
        """Test saving and retrieving snapshots."""
        store = SimulationStore(data_dir=temp_dir)
        store.save_snapshot(sample_snapshot)

        snapshots = store.get_snapshots("test_strategy_001")
        assert len(snapshots) == 1
        assert snapshots[0].date == "2026-05-26"

    def test_update_trade(self, temp_dir, sample_trade):
        """Test updating an existing trade."""
        store = SimulationStore(data_dir=temp_dir)
        store.save_trade(sample_trade)

        # Update trade
        sample_trade.status = "closed"
        sample_trade.exitDate = "2026-05-26"
        sample_trade.exitPrice = 160.0
        sample_trade.pnl = 1000.0
        store.save_trade(sample_trade)

        trades = store.get_trades("test_strategy_001")
        assert len(trades) == 1
        assert trades[0].status == "closed"

    def test_get_trades_nonexistent_strategy(self, temp_dir):
        """Test getting trades for non-existent strategy."""
        store = SimulationStore(data_dir=temp_dir)
        trades = store.get_trades("nonexistent")
        assert trades == []

    def test_get_snapshots_nonexistent_strategy(self, temp_dir):
        """Test getting snapshots for non-existent strategy."""
        store = SimulationStore(data_dir=temp_dir)
        snapshots = store.get_snapshots("nonexistent")
        assert snapshots == []


class TestJsonIo:
    """Tests for the shared JSON read/write helpers."""

    def test_missing_file_returns_default(self, temp_dir):
        """A file that was never written reads back as the default."""
        assert read_json(Path(temp_dir) / "absent.json", default={"fallback": True}) == {
            "fallback": True
        }

    def test_corrupt_file_returns_default(self, temp_dir):
        """A file that is not valid JSON reads back as the default."""
        target = Path(temp_dir) / "broken.json"
        target.write_text("{not json at all", encoding="utf-8")

        assert read_json(target, default=[]) == []

    def test_bom_encoded_file_is_readable(self, temp_dir):
        """Files written with a UTF-8 BOM are readable."""
        target = Path(temp_dir) / "bom.json"
        target.write_text(json.dumps({"balance": 12.5}), encoding="utf-8-sig")

        assert read_json(target, default=None) == {"balance": 12.5}

    def test_write_json_replaces_content_atomically(self, temp_dir):
        """Writing replaces the previous content and leaves no temporary file."""
        target = Path(temp_dir) / "nested" / "payload.json"
        write_json(target, {"symbols": ["AAPL"], "count": 1})
        write_json(target, {"symbols": ["MSFT"], "count": 2})

        assert read_json(target, default=None) == {"symbols": ["MSFT"], "count": 2}
        assert sorted(p.name for p in target.parent.iterdir()) == ["payload.json"]

    def test_write_json_keeps_non_ascii_readable(self, temp_dir):
        """Non-ASCII content is stored as UTF-8 rather than escaped."""
        target = Path(temp_dir) / "unicode.json"
        write_json(target, {"name": "自选股"})

        assert json.loads(target.read_text(encoding="utf-8"))["name"] == "自选股"


class TestWatchlistStore:
    """Tests for WatchlistStore."""

    def test_roundtrip_preserves_symbols_groups_and_tags(self, temp_dir):
        """Saving then loading returns the same watchlist."""
        store = WatchlistStore(Path(temp_dir) / "watchlist.json")
        watchlist = Watchlist(
            symbols=["AAPL", "MSFT"],
            groups={"Core": ["AAPL"], "Tech": ["MSFT", "AAPL"]},
            tags={"AAPL": ["momentum"]},
        )

        store.save(watchlist)
        loaded = store.load()

        assert loaded.symbols == ["AAPL", "MSFT"]
        assert loaded.groups == {"Core": ["AAPL"], "Tech": ["MSFT", "AAPL"]}
        assert loaded.tags == {"AAPL": ["momentum"]}

    def test_missing_file_loads_empty_watchlist(self, temp_dir):
        """A watchlist that was never written loads as empty."""
        store = WatchlistStore(Path(temp_dir) / "absent.json")

        loaded = store.load()

        assert loaded.symbols == []
        assert loaded.groups == {}
        assert loaded.tags == {}

    def test_legacy_file_without_groups_is_upgraded_and_written_back(self, temp_dir):
        """A legacy file holding only symbols gains a Default group on disk."""
        target = Path(temp_dir) / "watchlist.json"
        target.write_text(json.dumps({"symbols": ["AAPL"], "groups": {}, "tags": {}}))
        store = WatchlistStore(target)

        upgraded = store.add_default_group(store.load())

        assert upgraded.groups == {"Default": ["AAPL"]}
        assert json.loads(target.read_text(encoding="utf-8"))["groups"] == {
            "Default": ["AAPL"]
        }

    def test_unreadable_file_degrades_to_empty_watchlist(self, temp_dir):
        """A file that cannot be parsed loads as empty instead of raising."""
        target = Path(temp_dir) / "watchlist.json"
        target.write_text("{broken", encoding="utf-8")

        loaded = WatchlistStore(target).load()

        assert loaded.symbols == []
        assert loaded.groups == {}

    def test_file_with_unexpected_shape_degrades_to_empty_watchlist(self, temp_dir):
        """A file holding a non-object payload loads as empty."""
        target = Path(temp_dir) / "watchlist.json"
        target.write_text(json.dumps(["AAPL"]), encoding="utf-8")

        loaded = WatchlistStore(target).load()

        assert loaded.symbols == []


class TestPortfolioStoreReads:
    """Tests for the strict reads that the live financial agent relies on."""

    def test_missing_files_read_as_none(self, temp_dir):
        """Missing position and cash files read back as None."""
        store = PortfolioStore(data_dir=temp_dir)

        assert store.read_positions() is None
        assert store.read_cash() is None

    def test_unparseable_file_reads_as_none(self, temp_dir):
        """A corrupt file reads back as None rather than a partial value."""
        portfolio_dir = Path(temp_dir) / "portfolio"
        portfolio_dir.mkdir()
        (portfolio_dir / "positions.json").write_text("{broken", encoding="utf-8")
        store = PortfolioStore(data_dir=temp_dir)

        assert store.read_positions() is None

    def test_explicit_portfolio_dir_is_used(self, temp_dir):
        """The portfolio directory can be pointed somewhere else."""
        portfolio_dir = Path(temp_dir) / "elsewhere"
        portfolio_dir.mkdir()
        (portfolio_dir / "positions.json").write_text(
            json.dumps([{"symbol": "MU", "shares": 10}]), encoding="utf-8"
        )
        store = PortfolioStore(data_dir=temp_dir, portfolio_dir=portfolio_dir)

        assert store.read_positions() == [{"symbol": "MU", "shares": 10}]

    def test_bom_encoded_files_are_readable(self, temp_dir):
        """Portfolio files written with a UTF-8 BOM are readable."""
        portfolio_dir = Path(temp_dir) / "portfolio"
        portfolio_dir.mkdir()
        (portfolio_dir / "positions.json").write_text(
            json.dumps([{"symbol": "MU", "shares": 10}]), encoding="utf-8-sig"
        )
        (portfolio_dir / "cash.json").write_text(
            json.dumps({"balance": 2000}), encoding="utf-8-sig"
        )
        store = PortfolioStore(data_dir=temp_dir, portfolio_dir=portfolio_dir)

        assert store.read_positions() == [{"symbol": "MU", "shares": 10}]
        assert store.read_cash() == {"balance": 2000}

    def test_zero_cash_balance_is_preserved(self, temp_dir):
        """A zero cash balance is a real value, not a missing file."""
        portfolio_dir = Path(temp_dir) / "portfolio"
        portfolio_dir.mkdir()
        (portfolio_dir / "positions.json").write_text("[]", encoding="utf-8")
        (portfolio_dir / "cash.json").write_text(
            json.dumps({"balance": 0}), encoding="utf-8"
        )
        store = PortfolioStore(data_dir=temp_dir, portfolio_dir=portfolio_dir)

        assert store.read_cash() == {"balance": 0}

    def test_write_leaves_no_temporary_files(self, temp_dir):
        """Writing the portfolio leaves only the two contract files behind."""
        store = PortfolioStore(data_dir=temp_dir)
        store.set_cash_balance(1500)
        store.add_position("MU", 10, 120.0)

        assert sorted(p.name for p in store.portfolio_dir.iterdir()) == [
            "cash.json",
            "positions.json",
        ]
