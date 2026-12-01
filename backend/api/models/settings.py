"""
Lobster Quant - Settings API Models
Pydantic schemas for application settings endpoints.

Aligned with:
  - lobster_quant/src/config/settings.py (Settings class)
  - lobster_quant/src/config/defaults.py (default values)
  - lobster_quant/src/config/scoring.py (scoring weight contract)
  - frontend src/lib/types.ts (AppSettings, MarketSettings, etc.)
  - frontend src/stores/settingsStore.ts (SettingsState)
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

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
    scoring_weight_sum_error,
)


# ============================================================================
# Settings Sub-Schemas
# ============================================================================


class MarketSettings(BaseModel):
    """Market enable/disable configuration."""

    enableUS: bool = Field(
        default=DEFAULT_ENABLE_US_STOCK, description="Enable US stock market"
    )
    enableHK: bool = Field(
        default=DEFAULT_ENABLE_HK_STOCK, description="Enable HK stock market"
    )
    enableA: bool = Field(
        default=DEFAULT_ENABLE_A_STOCK, description="Enable A-share market"
    )


class DataSettings(BaseModel):
    """Data fetching and caching configuration."""

    dataYears: int = Field(
        default=DEFAULT_DATA_YEARS,
        ge=1,
        le=10,
        description="Years of historical data to fetch",
    )
    cacheTTL: int = Field(
        default=DEFAULT_DATA_CACHE_TTL,
        ge=300,
        le=86400,
        description="Cache time-to-live in seconds",
    )


class ScoringWeights(BaseModel):
    """Signal scoring weights (must sum to ~1.0)."""

    trend: float = Field(
        default=DEFAULT_SCORING_WEIGHTS["trend"],
        ge=0.0,
        le=1.0,
        description="Weight for trend indicators",
    )
    momentum: float = Field(
        default=DEFAULT_SCORING_WEIGHTS["momentum"],
        ge=0.0,
        le=1.0,
        description="Weight for momentum indicators",
    )
    volume: float = Field(
        default=DEFAULT_SCORING_WEIGHTS["volume"],
        ge=0.0,
        le=1.0,
        description="Weight for volume indicators",
    )
    pattern: float = Field(
        default=DEFAULT_SCORING_WEIGHTS["pattern"],
        ge=0.0,
        le=1.0,
        description="Weight for pattern indicators",
    )

    @model_validator(mode="after")
    def validate_weight_sum(self) -> "ScoringWeights":
        """Warn if weights don't sum to ~1.0 (soft validation)."""
        error = scoring_weight_sum_error(
            {
                "trend": self.trend,
                "momentum": self.momentum,
                "volume": self.volume,
                "pattern": self.pattern,
            }
        )
        if error:
            import warnings

            warnings.warn(error, UserWarning, stacklevel=2)
        return self


class BacktestSettings(BaseModel):
    """Backtest engine parameters."""

    holdingDays: int = Field(
        default=DEFAULT_BACKTEST_HOLDING_DAYS,
        ge=5,
        le=100,
        description="Default holding period in days",
    )
    minScore: int = Field(
        default=DEFAULT_BACKTEST_MIN_SCORE,
        ge=0,
        le=100,
        description="Minimum score to enter a trade",
    )
    lookbackDays: int = Field(
        default=DEFAULT_BACKTEST_LOOKBACK_DAYS,
        ge=100,
        le=2000,
        description="Historical lookback window",
    )
    slippagePct: float = Field(
        default=DEFAULT_BACKTEST_SLIPPAGE_PCT,
        ge=0.0,
        le=0.01,
        description="Slippage per trade",
    )
    commissionPct: float = Field(
        default=DEFAULT_BACKTEST_COMMISSION_PCT,
        ge=0.0,
        le=0.01,
        description="Commission per trade",
    )


class OFFFilterSettings(BaseModel):
    """OFF (risk-off) filter parameters."""

    vixThreshold: float = Field(
        default=DEFAULT_OFF_VIX_THRESHOLD,
        ge=10.0,
        le=100.0,
        description="VIX threshold for OFF signal",
    )
    atrPctThreshold: float = Field(
        default=DEFAULT_OFF_ATR_PCT_THRESHOLD,
        ge=0.01,
        le=0.20,
        description="ATR percentage threshold",
    )
    gapThreshold: float = Field(
        default=DEFAULT_OFF_GAP_THRESHOLD,
        ge=0.01,
        le=0.30,
        description="Gap percentage threshold",
    )
    minVolumeRatio: float = Field(
        default=DEFAULT_OFF_MIN_VOLUME_RATIO,
        ge=0.0,
        le=1.0,
        description="Minimum volume ratio",
    )
    ma200RecoveryDays: int = Field(
        default=DEFAULT_OFF_MA200_RECOVERY_DAYS,
        ge=10,
        le=200,
        description="MA200 recovery lookback days",
    )


class IndicatorSettings(BaseModel):
    """Technical indicator parameters."""

    maShortPeriod: int = Field(default=DEFAULT_MA_SHORT_PERIOD, ge=5, le=100)
    maLongPeriod: int = Field(default=DEFAULT_MA_LONG_PERIOD, ge=50, le=500)
    rsiPeriod: int = Field(default=DEFAULT_RSI_PERIOD, ge=5, le=50)
    atrPeriod: int = Field(default=DEFAULT_ATR_PERIOD, ge=5, le=50)
    macdFast: int = Field(default=DEFAULT_MACD_FAST, ge=5, le=50)
    macdSlow: int = Field(default=DEFAULT_MACD_SLOW, ge=10, le=100)
    macdSignal: int = Field(default=DEFAULT_MACD_SIGNAL, ge=5, le=50)
    bbPeriod: int = Field(default=DEFAULT_BB_PERIOD, ge=5, le=100)
    bbStd: float = Field(default=DEFAULT_BB_STD, ge=1.0, le=4.0)


# ============================================================================
# Composite Settings
# ============================================================================


class AppSettings(BaseModel):
    """Complete application settings.

    Groups all configuration into logical sections matching the frontend
    AppSettings interface and the Streamlit settings page layout.
    """

    markets: MarketSettings = Field(default_factory=MarketSettings)
    data: DataSettings = Field(default_factory=DataSettings)
    scoring: ScoringWeights = Field(default_factory=ScoringWeights)
    backtest: BacktestSettings = Field(default_factory=BacktestSettings)
    offFilter: OFFFilterSettings = Field(default_factory=OFFFilterSettings)
    indicators: IndicatorSettings = Field(default_factory=IndicatorSettings)
    benchmarkSymbol: str = Field(
        default=DEFAULT_BENCHMARK_SYMBOL,
        description="Benchmark symbol for market comparison",
    )


# ============================================================================
# Request / Response
# ============================================================================


class SettingsUpdateRequest(BaseModel):
    """Partial settings update request.

    All fields are optional — only provided fields will be updated.
    Nested objects are merged, not replaced.
    """

    markets: Optional[MarketSettings] = None
    data: Optional[DataSettings] = None
    scoring: Optional[ScoringWeights] = None
    backtest: Optional[BacktestSettings] = None
    offFilter: Optional[OFFFilterSettings] = None
    indicators: Optional[IndicatorSettings] = None
    benchmarkSymbol: Optional[str] = None


class SettingsResponse(BaseModel):
    """Response body for settings endpoints."""

    settings: AppSettings
    success: bool = True
    message: Optional[str] = None
