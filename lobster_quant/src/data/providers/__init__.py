"""
Lobster Quant - Data Providers
"""

from .akshare_provider import AkShareProvider
from .akshare_provider import _register as _akshare_register
from .alpha_vantage_provider import AlphaVantageProvider
from .alpha_vantage_provider import _register as _alpha_vantage_register
from .base import DataProvider, DataProviderFactory
from .mock_provider import MockProvider
from .mock_provider import _register as _mock_register
from .polygon_provider import PolygonProvider
from .polygon_provider import _register as _polygon_register
from .yfinance_provider import YFinanceProvider
from .yfinance_provider import _register as _yfinance_register

# Register all providers lazily on import
_yfinance_register()
_akshare_register()
_mock_register()
_alpha_vantage_register()
_polygon_register()

__all__ = [
    "DataProvider",
    "DataProviderFactory",
    "YFinanceProvider",
    "AkShareProvider",
    "MockProvider",
    "AlphaVantageProvider",
    "PolygonProvider",
]
