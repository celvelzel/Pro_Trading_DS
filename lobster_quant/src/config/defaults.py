"""
Application Setting Defaults.

These are the values an installation starts from. They are deliberately
independent of the environment so that the engine and the API models can
share one answer to "what is the default" without reading a `.env` file.

`Settings` uses them for its own field defaults and the API schemas use
them when a caller sends a partial settings object.
"""

# Market enablement.
DEFAULT_ENABLE_US_STOCK = True
DEFAULT_ENABLE_HK_STOCK = True
DEFAULT_ENABLE_A_STOCK = False

# Data window and cache.
DEFAULT_DATA_YEARS = 3
DEFAULT_DATA_CACHE_TTL = 3600

# Backtest engine parameters.
DEFAULT_BACKTEST_HOLDING_DAYS = 20
DEFAULT_BACKTEST_MIN_SCORE = 20
DEFAULT_BACKTEST_LOOKBACK_DAYS = 500
DEFAULT_BACKTEST_SLIPPAGE_PCT = 0.001
DEFAULT_BACKTEST_COMMISSION_PCT = 0.001

# OFF (risk-off) filter parameters.
DEFAULT_OFF_VIX_THRESHOLD = 35.0
DEFAULT_OFF_ATR_PCT_THRESHOLD = 0.05
DEFAULT_OFF_GAP_THRESHOLD = 0.08
DEFAULT_OFF_MIN_VOLUME_RATIO = 0.05
DEFAULT_OFF_MA200_RECOVERY_DAYS = 60

# Technical indicator parameters.
DEFAULT_MA_SHORT_PERIOD = 20
DEFAULT_MA_LONG_PERIOD = 200
DEFAULT_RSI_PERIOD = 14
DEFAULT_ATR_PERIOD = 14
DEFAULT_MACD_FAST = 12
DEFAULT_MACD_SLOW = 26
DEFAULT_MACD_SIGNAL = 9
DEFAULT_BB_PERIOD = 20
DEFAULT_BB_STD = 2.0

# Benchmark used for market comparison.
DEFAULT_BENCHMARK_SYMBOL = "SPY"
