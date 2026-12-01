"""
Lobster Quant - API Models
Centralized Pydantic schemas for all API endpoints.
"""

from .backtest import (
    BacktestRequest,
    BacktestResponse,
    BacktestTrade,
    EquityPoint,
)
from .common import ApiError, ApiResponse
from .scanner import ScanRequest, ScanResponse, StockResult
from .settings import (
    AppSettings,
    BacktestSettings,
    DataSettings,
    IndicatorSettings,
    MarketSettings,
    OFFFilterSettings,
    ScoringWeights,
    SettingsResponse,
    SettingsUpdateRequest,
)
from .stocks import (
    Candle,
    Indicators,
    MACDData,
    OptionsAnalysis,
    RiskAssessment,
    Signal,
    StockData,
)
from .strategy import (
    CompareStrategiesRequest,
    CreateStrategyRequest,
    StrategyComparisonResponse,
    StrategyParamsRequest,
    StrategyResponse,
    UpdateStrategyRequest,
)

__all__ = [
    # Common
    "ApiResponse",
    "ApiError",
    # Stocks
    "Candle",
    "StockData",
    "Indicators",
    "MACDData",
    "Signal",
    "OptionsAnalysis",
    "RiskAssessment",
    # Scanner
    "ScanRequest",
    "StockResult",
    "ScanResponse",
    # Backtest
    "BacktestRequest",
    "BacktestTrade",
    "EquityPoint",
    "BacktestResponse",
    # Settings
    "MarketSettings",
    "DataSettings",
    "ScoringWeights",
    "BacktestSettings",
    "OFFFilterSettings",
    "IndicatorSettings",
    "AppSettings",
    "SettingsUpdateRequest",
    "SettingsResponse",
    # Strategy
    "StrategyParamsRequest",
    "CreateStrategyRequest",
    "UpdateStrategyRequest",
    "StrategyResponse",
    "CompareStrategiesRequest",
    "StrategyComparisonResponse",
]
