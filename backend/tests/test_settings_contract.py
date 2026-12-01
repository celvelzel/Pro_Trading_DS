"""
Contract tests for the settings defaults and the scoring weight rule.

The server owns the settings contract. The browser keeps a copy of the same
numbers so it can validate a form before a round trip, and this module makes
the copy verifiable: if the two ever drift apart, these tests fail instead of
the browser quietly showing different defaults than the engine uses.
"""

import json
import os
import re
import sys
import warnings
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lobster_quant.src.config.defaults import (
    DEFAULT_ATR_PERIOD,
    DEFAULT_BACKTEST_COMMISSION_PCT,
    DEFAULT_BACKTEST_HOLDING_DAYS,
    DEFAULT_BACKTEST_LOOKBACK_DAYS,
    DEFAULT_BACKTEST_MIN_SCORE,
    DEFAULT_BACKTEST_SLIPPAGE_PCT,
    DEFAULT_BB_PERIOD,
    DEFAULT_BB_STD,
    DEFAULT_BENCHMARK_SYMBOL,
    DEFAULT_DATA_CACHE_TTL,
    DEFAULT_DATA_YEARS,
    DEFAULT_ENABLE_A_STOCK,
    DEFAULT_ENABLE_HK_STOCK,
    DEFAULT_ENABLE_US_STOCK,
    DEFAULT_MACD_FAST,
    DEFAULT_MACD_SIGNAL,
    DEFAULT_MACD_SLOW,
    DEFAULT_MA_LONG_PERIOD,
    DEFAULT_MA_SHORT_PERIOD,
    DEFAULT_OFF_ATR_PCT_THRESHOLD,
    DEFAULT_OFF_GAP_THRESHOLD,
    DEFAULT_OFF_MA200_RECOVERY_DAYS,
    DEFAULT_OFF_MIN_VOLUME_RATIO,
    DEFAULT_OFF_VIX_THRESHOLD,
    DEFAULT_RSI_PERIOD,
)
from lobster_quant.src.config.scoring import (
    DEFAULT_SCORING_WEIGHTS,
    SCORING_WEIGHT_SUM_EPSILON,
    SCORING_WEIGHT_SUM_TOLERANCE,
    scoring_weight_sum,
    validate_scoring_weight_sum,
)
from lobster_quant.src.config.settings import Settings
from lobster_quant.src.config.validation import validate_weight_sum
from main import app


client = TestClient(app)

REPO_ROOT = Path(__file__).resolve().parents[2]
WEB_CONSTANTS = REPO_ROOT / "lobster-quant-web" / "src" / "lib" / "constants.ts"


def _extract_ts_object(source: str, name: str) -> dict:
    """Read a TypeScript object literal and return it as a Python dict."""

    match = re.search(rf"export const {name}(?:\s*:[^=]+)?\s*=\s*", source)
    assert match, f"{name} is missing from the web constants"
    start = source.index("{", match.end())
    depth = 0
    for index in range(start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                literal = source[start : index + 1]
                break
    else:  # pragma: no cover - only reached when the file is malformed
        raise AssertionError(f"{name} is not a balanced object literal")

    json_like = literal.replace("'", '"')
    json_like = re.sub(r"([{,]\s*)([A-Za-z_$][\w$]*)(\s*:)", r'\1"\2"\3', json_like)
    json_like = re.sub(r",(\s*[}\]])", r"\1", json_like)
    return json.loads(json_like)


def _extract_ts_number(source: str, name: str) -> float:
    """Read a TypeScript numeric constant and return it as a float."""

    match = re.search(
        rf"export const {name}(?:\s*:[^=]+)?\s*=\s*([0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]+)?)",
        source,
    )
    assert match, f"{name} is missing from the web constants"
    return float(match.group(1))


pytestmark = pytest.mark.skipif(
    not WEB_CONSTANTS.exists(),
    reason="the web workspace is not part of this checkout",
)


SERVER_APP_SETTINGS = {
    "markets": {
        "enableUS": DEFAULT_ENABLE_US_STOCK,
        "enableHK": DEFAULT_ENABLE_HK_STOCK,
        "enableA": DEFAULT_ENABLE_A_STOCK,
    },
    "data": {
        "dataYears": DEFAULT_DATA_YEARS,
        "cacheTTL": DEFAULT_DATA_CACHE_TTL,
    },
    "scoring": dict(DEFAULT_SCORING_WEIGHTS),
    "backtest": {
        "holdingDays": DEFAULT_BACKTEST_HOLDING_DAYS,
        "minScore": DEFAULT_BACKTEST_MIN_SCORE,
        "lookbackDays": DEFAULT_BACKTEST_LOOKBACK_DAYS,
        "slippagePct": DEFAULT_BACKTEST_SLIPPAGE_PCT,
        "commissionPct": DEFAULT_BACKTEST_COMMISSION_PCT,
    },
    "offFilter": {
        "vixThreshold": DEFAULT_OFF_VIX_THRESHOLD,
        "atrPctThreshold": DEFAULT_OFF_ATR_PCT_THRESHOLD,
        "gapThreshold": DEFAULT_OFF_GAP_THRESHOLD,
        "minVolumeRatio": DEFAULT_OFF_MIN_VOLUME_RATIO,
        "ma200RecoveryDays": DEFAULT_OFF_MA200_RECOVERY_DAYS,
    },
    "indicators": {
        "maShortPeriod": DEFAULT_MA_SHORT_PERIOD,
        "maLongPeriod": DEFAULT_MA_LONG_PERIOD,
        "rsiPeriod": DEFAULT_RSI_PERIOD,
        "atrPeriod": DEFAULT_ATR_PERIOD,
        "macdFast": DEFAULT_MACD_FAST,
        "macdSlow": DEFAULT_MACD_SLOW,
        "macdSignal": DEFAULT_MACD_SIGNAL,
        "bbPeriod": DEFAULT_BB_PERIOD,
        "bbStd": DEFAULT_BB_STD,
    },
    "benchmarkSymbol": DEFAULT_BENCHMARK_SYMBOL,
}


class TestBrowserMirrorOfTheServerContract:
    """The browser copy must stay identical to the server defaults."""

    @pytest.fixture(scope="class")
    def web_source(self):
        return WEB_CONSTANTS.read_text(encoding="utf-8")

    def test_default_app_settings_match(self, web_source):
        browser_defaults = _extract_ts_object(web_source, "DEFAULT_APP_SETTINGS")

        assert browser_defaults == SERVER_APP_SETTINGS

    def test_default_scoring_weights_match(self, web_source):
        browser_weights = _extract_ts_object(web_source, "DEFAULT_APP_SETTINGS")["scoring"]

        assert browser_weights == dict(DEFAULT_SCORING_WEIGHTS)

    def test_weight_sum_tolerance_matches(self, web_source):
        browser_tolerance = _extract_ts_number(web_source, "SCORING_WEIGHT_SUM_TOLERANCE")

        assert browser_tolerance == SCORING_WEIGHT_SUM_TOLERANCE

    def test_weight_sum_epsilon_matches(self, web_source):
        browser_epsilon = _extract_ts_number(web_source, "SCORING_WEIGHT_SUM_EPSILON")

        assert browser_epsilon == SCORING_WEIGHT_SUM_EPSILON


class TestSettingsDefaultsComeFromTheAuthority:
    """The engine and the API models read the same default values."""

    def test_engine_defaults_match_the_authority(self):
        settings = Settings()

        assert settings.scoring_weights == dict(DEFAULT_SCORING_WEIGHTS)
        assert settings.enable_us_stock is DEFAULT_ENABLE_US_STOCK
        assert settings.enable_hk_stock is DEFAULT_ENABLE_HK_STOCK
        assert settings.enable_a_stock is DEFAULT_ENABLE_A_STOCK
        assert settings.data_years == DEFAULT_DATA_YEARS
        assert settings.data_cache_ttl == DEFAULT_DATA_CACHE_TTL
        assert settings.backtest_holding_days == DEFAULT_BACKTEST_HOLDING_DAYS
        assert settings.backtest_min_score == DEFAULT_BACKTEST_MIN_SCORE
        assert settings.benchmark_symbol == DEFAULT_BENCHMARK_SYMBOL

    def test_api_models_use_the_same_defaults(self):
        from api.models.settings import AppSettings

        api_defaults = AppSettings().model_dump()

        assert api_defaults == SERVER_APP_SETTINGS


class TestWeightSumRule:
    """One rule, one tolerance, several entry points."""

    def test_defaults_are_accepted(self):
        assert validate_scoring_weight_sum(DEFAULT_SCORING_WEIGHTS) is True
        assert validate_weight_sum(DEFAULT_SCORING_WEIGHTS) is True
        assert Settings().validate_weight_sum() is True

    def test_the_tolerance_boundary_is_shared(self):
        # The weights are written the way a user would type them, so the sum
        # that reaches the comparison already carries a rounding error.
        inside = {"trend": 0.45, "momentum": 0.20, "volume": 0.15, "pattern": 0.25}
        outside = {
            "trend": 0.46,
            "momentum": 0.20,
            "volume": 0.15,
            "pattern": 0.25,
        }

        assert validate_scoring_weight_sum(inside) is True
        assert validate_weight_sum(inside) is True
        assert Settings(score_weight_trend=inside["trend"]).validate_weight_sum() is True

        assert validate_scoring_weight_sum(outside) is False
        assert validate_weight_sum(outside) is False

    def test_the_error_message_names_the_sum(self):
        from lobster_quant.src.config.scoring import scoring_weight_sum_error

        message = scoring_weight_sum_error(
            {"trend": 0.5, "momentum": 0.5, "volume": 0.5, "pattern": 0.5}
        )

        assert message == "Scoring weights sum to 2.00, expected ~1.0"
        assert scoring_weight_sum_error(DEFAULT_SCORING_WEIGHTS) is None


class TestSettingsApiContract:
    """The API keeps its current behaviour towards out-of-range weights."""

    @pytest.fixture(autouse=True)
    def restore_scoring_weights(self):
        """Leave the settings singleton as the test found it."""

        from lobster_quant.src.config.settings import get_settings

        settings = get_settings()
        before = dict(settings.scoring_weights)
        yield
        for name, value in before.items():
            setattr(settings, f"score_weight_{name}", value)

    @staticmethod
    def _put_scoring(payload: dict):
        """Send a scoring update and collect the warnings it raises."""

        with warnings.catch_warnings(record=True) as collected:
            warnings.simplefilter("always")
            response = client.put("/api/settings/", json={"scoring": payload})
        messages = [str(entry.message) for entry in collected]
        return response, messages

    def test_get_returns_the_authoritative_defaults(self):
        response = client.get("/api/settings/")

        assert response.status_code == 200
        assert response.json()["settings"] == SERVER_APP_SETTINGS

    def test_out_of_range_weights_are_warned_about_but_accepted(self):
        response, messages = self._put_scoring(
            {"trend": 0.5, "momentum": 0.5, "volume": 0.5, "pattern": 0.5}
        )

        assert response.status_code == 200
        assert response.json()["settings"]["scoring"]["trend"] == 0.5
        assert any("expected ~1.0" in message for message in messages)

    def test_a_partial_scoring_object_fills_the_missing_weights(self):
        response, _ = self._put_scoring({"trend": 0.55, "momentum": 0.2})

        assert response.status_code == 200
        scoring = response.json()["settings"]["scoring"]
        assert scoring["trend"] == 0.55
        assert scoring["volume"] == DEFAULT_SCORING_WEIGHTS["volume"]
        assert scoring["pattern"] == DEFAULT_SCORING_WEIGHTS["pattern"]
