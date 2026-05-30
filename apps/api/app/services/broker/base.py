from abc import ABC, abstractmethod

from app.schemas import CancelResult, OrderPreview, OrderResult, PositionRead, SpreadOrder


class Broker(ABC):
    @abstractmethod
    def preview_order(self, order: SpreadOrder) -> OrderPreview:
        raise NotImplementedError

    @abstractmethod
    def place_order(self, order: SpreadOrder) -> OrderResult:
        raise NotImplementedError

    @abstractmethod
    def cancel_order(self, order_id: str) -> CancelResult:
        raise NotImplementedError

    @abstractmethod
    def get_order_status(self, order_id: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_positions(self) -> list[PositionRead]:
        raise NotImplementedError

