from abc import ABC, abstractmethod

from app.schemas import OptionContract, UnderlyingQuote


class MarketDataProvider(ABC):
    @abstractmethod
    def get_underlying_price(self, symbol: str) -> UnderlyingQuote:
        raise NotImplementedError

    @abstractmethod
    def get_option_chain(self, symbol: str) -> list[OptionContract]:
        raise NotImplementedError

