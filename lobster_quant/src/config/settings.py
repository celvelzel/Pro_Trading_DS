"""
Lobster Quant - Unified Configuration
Pydantic Settings with environment variable support.
"""

from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .defaults import (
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
    DEFAULT_MA_LONG_PERIOD,
    DEFAULT_MA_SHORT_PERIOD,
    DEFAULT_MACD_FAST,
    DEFAULT_MACD_SIGNAL,
    DEFAULT_MACD_SLOW,
    DEFAULT_OFF_ATR_PCT_THRESHOLD,
    DEFAULT_OFF_GAP_THRESHOLD,
    DEFAULT_OFF_MA200_RECOVERY_DAYS,
    DEFAULT_OFF_MIN_VOLUME_RATIO,
    DEFAULT_OFF_VIX_THRESHOLD,
    DEFAULT_RSI_PERIOD,
)
from .scoring import DEFAULT_SCORING_WEIGHTS, validate_scoring_weight_sum


class Settings(BaseSettings):
    """Unified application settings."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ============================================================
    # Application
    # ============================================================
    app_name: str = "Lobster Quant"
    app_version: str = "2.0.0"
    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Logging level")

    # ============================================================
    # Market Configuration
    # ============================================================
    enable_us_stock: bool = Field(
        default=DEFAULT_ENABLE_US_STOCK, description="Enable US stock market"
    )
    enable_hk_stock: bool = Field(
        default=DEFAULT_ENABLE_HK_STOCK, description="Enable HK stock market"
    )
    enable_a_stock: bool = Field(
        default=DEFAULT_ENABLE_A_STOCK, description="Enable A-share market"
    )

    # ============================================================
    # Data Configuration
    # ============================================================
    data_years: int = Field(
        default=DEFAULT_DATA_YEARS, ge=1, le=10, description="Years of historical data"
    )
    data_cache_dir: str = Field(default="./data/cache", description="Cache directory")
    data_cache_ttl: int = Field(
        default=DEFAULT_DATA_CACHE_TTL, ge=300, description="Cache TTL in seconds"
    )
    data_timeout: int = Field(default=10, ge=1, le=60, description="API timeout in seconds")
    data_cache_max_memory_items: int = Field(
        default=500, ge=10, le=10000, description="Max items in memory cache (LRU eviction)"
    )

    # Per-provider timeouts (overrides data_timeout when set)
    yfinance_timeout: int = Field(default=10, ge=1, le=60, description="YFinance timeout in seconds")
    alpha_vantage_timeout: int = Field(
        default=15, ge=1, le=60, description="Alpha Vantage timeout in seconds"
    )
    polygon_timeout: int = Field(default=15, ge=1, le=60, description="Polygon timeout in seconds")
    akshare_timeout: int = Field(default=15, ge=1, le=60, description="AkShare timeout in seconds")

    # Data providers
    us_data_provider: Literal["yfinance", "mock"] = Field(default="yfinance")
    hk_data_provider: Literal["yfinance", "mock"] = Field(default="yfinance")
    a_data_provider: Literal["akshare", "mock"] = Field(default="akshare")

    # Data source priority (comma-separated, highest priority first)
    us_data_sources: str = Field(
        default="yfinance,alpha_vantage,polygon",
        description="US stock data source priority (comma-separated)",
    )
    hk_data_sources: str = Field(
        default="yfinance,alpha_vantage,polygon",
        description="HK stock data source priority (comma-separated)",
    )

    # ============================================================
    # Technical Indicator Parameters
    # ============================================================
    ma_short_period: int = Field(default=DEFAULT_MA_SHORT_PERIOD, ge=5, le=100)
    ma_long_period: int = Field(default=DEFAULT_MA_LONG_PERIOD, ge=50, le=500)
    rsi_period: int = Field(default=DEFAULT_RSI_PERIOD, ge=5, le=50)
    atr_period: int = Field(default=DEFAULT_ATR_PERIOD, ge=5, le=50)
    macd_fast: int = Field(default=DEFAULT_MACD_FAST, ge=5, le=50)
    macd_slow: int = Field(default=DEFAULT_MACD_SLOW, ge=10, le=100)
    macd_signal: int = Field(default=DEFAULT_MACD_SIGNAL, ge=5, le=50)
    bb_period: int = Field(default=DEFAULT_BB_PERIOD, ge=5, le=100)
    bb_std: float = Field(default=DEFAULT_BB_STD, ge=1.0, le=4.0)

    # ============================================================
    # Scoring Weights (must sum to 1.0)
    # ============================================================
    score_weight_trend: float = Field(
        default=DEFAULT_SCORING_WEIGHTS["trend"], ge=0.0, le=1.0
    )
    score_weight_momentum: float = Field(
        default=DEFAULT_SCORING_WEIGHTS["momentum"], ge=0.0, le=1.0
    )
    score_weight_volume: float = Field(
        default=DEFAULT_SCORING_WEIGHTS["volume"], ge=0.0, le=1.0
    )
    score_weight_pattern: float = Field(
        default=DEFAULT_SCORING_WEIGHTS["pattern"], ge=0.0, le=1.0
    )

    # ============================================================
    # Backtest Parameters
    # ============================================================
    backtest_holding_days: int = Field(default=DEFAULT_BACKTEST_HOLDING_DAYS, ge=5, le=100)
    backtest_min_score: int = Field(default=DEFAULT_BACKTEST_MIN_SCORE, ge=0, le=100)
    backtest_lookback_days: int = Field(default=DEFAULT_BACKTEST_LOOKBACK_DAYS, ge=100, le=2000)
    backtest_slippage_pct: float = Field(
        default=DEFAULT_BACKTEST_SLIPPAGE_PCT, ge=0.0, le=0.01
    )
    backtest_commission_pct: float = Field(
        default=DEFAULT_BACKTEST_COMMISSION_PCT, ge=0.0, le=0.01
    )

    # ============================================================
    # OFF Filter Parameters
    # ============================================================
    off_vix_threshold: float = Field(default=DEFAULT_OFF_VIX_THRESHOLD, ge=10.0, le=100.0)
    off_atr_pct_threshold: float = Field(default=DEFAULT_OFF_ATR_PCT_THRESHOLD, ge=0.01, le=0.20)
    off_gap_threshold: float = Field(default=DEFAULT_OFF_GAP_THRESHOLD, ge=0.01, le=0.30)
    off_min_volume_ratio: float = Field(default=DEFAULT_OFF_MIN_VOLUME_RATIO, ge=0.0, le=1.0)
    off_ma200_recovery_days: int = Field(default=DEFAULT_OFF_MA200_RECOVERY_DAYS, ge=10, le=200)

    # ============================================================
    # Circuit Breaker Configuration
    # ============================================================
    circuit_breaker_failure_threshold: int = Field(
        default=5, ge=1, le=20, description="Circuit breaker failure threshold"
    )
    circuit_breaker_recovery_timeout: int = Field(
        default=60, ge=10, le=600, description="Circuit breaker recovery timeout in seconds"
    )

    # ============================================================
    # API Keys (optional, for fallback data sources)
    # ============================================================
    alpha_vantage_api_key: str | None = Field(default=None, description="Alpha Vantage API key")
    polygon_api_key: str | None = Field(default=None, description="Polygon.io API key")

    # ============================================================
    # Benchmark
    # ============================================================
    benchmark_symbol: str = Field(
        default=DEFAULT_BENCHMARK_SYMBOL, description="Benchmark symbol for market comparison"
    )

    # ============================================================
    # Computed Properties
    # ============================================================
    @property
    def scoring_weights(self) -> dict[str, float]:
        """Get scoring weights as a dictionary."""
        return {
            "trend": self.score_weight_trend,
            "momentum": self.score_weight_momentum,
            "volume": self.score_weight_volume,
            "pattern": self.score_weight_pattern,
        }

    @property
    def is_debug(self) -> bool:
        """Check if debug mode is enabled."""
        return self.debug

    @property
    def enabled_markets(self) -> list[str]:
        """Get list of enabled markets."""
        markets = []
        if self.enable_us_stock:
            markets.append("us_stock")
        if self.enable_hk_stock:
            markets.append("hk_stock")
        if self.enable_a_stock:
            markets.append("a_stock")
        return markets

    # ============================================================
    # Validators
    # ============================================================
    @field_validator(
        "score_weight_trend", "score_weight_momentum", "score_weight_volume", "score_weight_pattern"
    )
    @classmethod
    def validate_weights(cls, v: float) -> float:
        """Ensure individual weights are valid."""
        return round(v, 2)

    def validate_weight_sum(self) -> bool:
        """Check if weights sum to approximately 1.0."""
        return validate_scoring_weight_sum(self.scoring_weights)


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get global settings instance (singleton)."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment."""
    global _settings
    _settings = Settings()
    return _settings
