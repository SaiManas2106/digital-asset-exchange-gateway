from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from .models import MarketEvent


class SequenceGapError(ValueError):
    """Raised when a market-data update skips a sequence number."""


@dataclass(frozen=True)
class TopOfBook:
    bid: Decimal
    ask: Decimal
    sequence: int

    @property
    def mid(self) -> Decimal:
        return (self.bid + self.ask) / Decimal("2")

    @property
    def spread(self) -> Decimal:
        return self.ask - self.bid


class OrderBook:
    def __init__(self) -> None:
        self._books: dict[str, TopOfBook] = {}

    def apply(self, event: MarketEvent) -> TopOfBook:
        current = self._books.get(event.symbol)
        if current and event.sequence != current.sequence + 1:
            raise SequenceGapError(
                f"expected sequence {current.sequence + 1} for {event.symbol}, got {event.sequence}"
            )
        top = TopOfBook(event.bid, event.ask, event.sequence)
        self._books[event.symbol] = top
        return top

    def top(self, symbol: str) -> TopOfBook | None:
        return self._books.get(symbol)
