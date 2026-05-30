from app.config import get_settings
from app.services.market_data.base import MarketDataProvider
from app.services.market_data.mock import MockMarketDataProvider


def get_market_data_provider() -> MarketDataProvider:
    settings = get_settings()
    if settings.market_data_mode == "mock":
        return MockMarketDataProvider()
    raise ValueError(f"Unsupported MARKET_DATA_MODE={settings.market_data_mode}")

