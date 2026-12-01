"""
Alert rule evaluation and alert data access.

This module owns the alert contract: where alert data is stored and what each
alert condition means. The alerts API route, the background monitor and
strategy history all go through it, so the five conditions are defined once
instead of once per caller.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from lobster_quant.src.storage.alert_store import AlertStore

logger = logging.getLogger("lobster_quant.alert_rules")

# Alert data lives beside the other quant JSON stores.
DEFAULT_ALERT_DATA_DIR = Path(__file__).resolve().parents[2] / "lobster_quant" / "data"

# Signal names map to the numeric value stored in a signal_change rule.
SIGNAL_VALUES = {"bullish": 1, "neutral": 0, "bearish": -1}

PRICE_CONDITIONS = ("price_above", "price_below")
SCORE_CONDITIONS = ("score_above", "score_below")
SIGNAL_CONDITIONS = ("signal_change",)


def alert_data_dir() -> Path:
    """Return the directory that holds the alert rule and history files."""

    override = os.getenv("ALERT_DATA_DIR", "").strip()
    if override:
        return Path(override)
    return DEFAULT_ALERT_DATA_DIR


def get_alert_store() -> AlertStore:
    """Return the store that owns alert rules and triggered history."""

    return AlertStore(data_dir=str(alert_data_dir()))


@dataclass(frozen=True)
class AlertEvaluation:
    """The outcome of checking one alert rule against current market data."""

    rule_id: str
    symbol: str
    condition: str
    threshold: float
    current_value: float
    triggered: bool
    message: str
    error: str | None = None

    def as_triggered_payload(self) -> dict:
        """Return the payload recorded in the triggered alert history."""

        return {
            "ruleId": self.rule_id,
            "symbol": self.symbol,
            "condition": self.condition,
            "threshold": self.threshold,
            "currentValue": self.current_value,
            "message": self.message,
        }


def _read_price(symbol: str) -> tuple[float | None, str | None]:
    """Read the latest close for a symbol."""

    try:
        from lobster_quant.src.core.data_engine import get_data_engine

        engine = get_data_engine()
        stock_data = engine.fetch_stock(symbol)
        if stock_data is None:
            return None, f"No data available for {symbol}"
        return float(stock_data.daily.iloc[-1]["close"]), None
    except Exception as exc:
        logger.error("Failed to get price for %s: %s", symbol, exc, exc_info=True)
        return None, f"Failed to fetch price: {exc}"


def _read_score(symbol: str) -> tuple[float | None, str | None]:
    """Read the current signal score for a symbol."""

    try:
        from lobster_quant.src.analysis.signals import SignalGenerator
        from lobster_quant.src.core.data_engine import get_data_engine
        from lobster_quant.src.core.indicator_engine import get_indicator_engine

        data_engine = get_data_engine()
        indicator_engine = get_indicator_engine()

        stock_data = data_engine.fetch_stock(symbol)
        if stock_data is None:
            return None, f"No data available for {symbol}"

        df = indicator_engine.compute_all(stock_data.daily)
        signal = SignalGenerator().generate(df, symbol)
        return float(signal.score), None
    except Exception as exc:
        logger.error("Failed to get score for %s: %s", symbol, exc, exc_info=True)
        return None, f"Failed to fetch score: {exc}"


def _read_signal_type(symbol: str) -> tuple[str | None, str | None]:
    """Read the current signal type for a symbol."""

    try:
        from lobster_quant.src.analysis.signals import SignalGenerator
        from lobster_quant.src.core.data_engine import get_data_engine
        from lobster_quant.src.core.indicator_engine import get_indicator_engine

        data_engine = get_data_engine()
        indicator_engine = get_indicator_engine()

        stock_data = data_engine.fetch_stock(symbol)
        if stock_data is None:
            return None, f"No data available for {symbol}"

        df = indicator_engine.compute_all(stock_data.daily)
        signal = SignalGenerator().generate(df, symbol)
        return str(signal.signal_type), None
    except Exception as exc:
        logger.error("Failed to get signal type for %s: %s", symbol, exc, exc_info=True)
        return None, f"Failed to fetch signal type: {exc}"


def evaluate_rule(rule: dict) -> AlertEvaluation:
    """Evaluate one alert rule against current market data.

    Only the market value the rule needs is read. When that value cannot be
    read the evaluation carries an error and is never triggered.
    """

    rule_id = str(rule.get("id", ""))
    symbol = str(rule.get("symbol", ""))
    condition = str(rule.get("condition", ""))
    threshold = float(rule.get("threshold", 0))

    if condition in PRICE_CONDITIONS:
        value, error = _read_price(symbol)
        if error is not None:
            return _failed_evaluation(rule_id, symbol, condition, threshold, error)
        above = condition == "price_above"
        triggered = value > threshold if above else value < threshold
        message = (
            f"{symbol} price ${value:.2f} is "
            f"{'above' if above else 'below'} threshold ${threshold:.2f}"
        )
        return AlertEvaluation(
            rule_id, symbol, condition, threshold, value, triggered, message
        )

    if condition in SCORE_CONDITIONS:
        value, error = _read_score(symbol)
        if error is not None:
            return _failed_evaluation(rule_id, symbol, condition, threshold, error)
        above = condition == "score_above"
        triggered = value > threshold if above else value < threshold
        message = (
            f"{symbol} score {value:.1f} is "
            f"{'above' if above else 'below'} threshold {threshold:.1f}"
        )
        return AlertEvaluation(
            rule_id, symbol, condition, threshold, value, triggered, message
        )

    if condition in SIGNAL_CONDITIONS:
        signal, error = _read_signal_type(symbol)
        if error is not None:
            return _failed_evaluation(rule_id, symbol, condition, threshold, error)
        # A signal_change rule stores the expected signal as a number, so it
        # triggers when the current signal no longer matches it.
        triggered = SIGNAL_VALUES.get(signal, 0) != threshold
        message = f"{symbol} signal changed to {signal}"
        return AlertEvaluation(
            rule_id, symbol, condition, threshold, 0.0, triggered, message
        )

    return _failed_evaluation(
        rule_id, symbol, condition, threshold, f"Unsupported condition: {condition}"
    )


def _failed_evaluation(
    rule_id: str, symbol: str, condition: str, threshold: float, error: str
) -> AlertEvaluation:
    """Return an evaluation that reports why the rule could not be checked."""

    return AlertEvaluation(
        rule_id=rule_id,
        symbol=symbol,
        condition=condition,
        threshold=threshold,
        current_value=0.0,
        triggered=False,
        message="",
        error=error,
    )
