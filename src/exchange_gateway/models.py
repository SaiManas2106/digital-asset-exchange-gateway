from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


Side = Literal["buy", "sell"]


@dataclass(frozen=True)
class MarketEvent:
    symbol: str
    sequence: int
    bid: Decimal
    ask: Decimal
    received_at: str

    def __post_init__(self) -> None:
        if self.sequence < 1:
            raise ValueError("sequence must be positive")
        if self.bid <= 0 or self.ask <= 0 or self.bid >= self.ask:
            raise ValueError("market event must contain a positive bid below ask")

    @classmethod
    def from_mapping(cls, payload: dict[str, object]) -> "MarketEvent":
        return cls(
            symbol=str(payload["symbol"]),
            sequence=int(payload["sequence"]),
            bid=Decimal(str(payload["bid"])),
            ask=Decimal(str(payload["ask"])),
            received_at=str(payload["received_at"]),
        )


@dataclass(frozen=True)
class OrderRequest:
    client_order_id: str
    symbol: str
    side: Side
    quantity: Decimal

    def __post_init__(self) -> None:
        if not self.client_order_id:
            raise ValueError("client_order_id is required")
        if self.side not in ("buy", "sell"):
            raise ValueError("side must be buy or sell")
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")


@dataclass(frozen=True)
class RiskLimits:
    max_order_notional: Decimal
    max_position_quantity: Decimal


@dataclass(frozen=True)
class OrderDecision:
    client_order_id: str
    accepted: bool
    reason: str
    reference_price: Decimal | None
