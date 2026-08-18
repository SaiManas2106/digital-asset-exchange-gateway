from __future__ import annotations

from collections.abc import AsyncIterable
from decimal import Decimal

from .models import MarketEvent, OrderDecision, OrderRequest, RiskLimits
from .order_book import OrderBook
from .repository import GatewayRepository


class ExchangeGateway:
    """Coordinates market data, risk decisions, and SQL-backed audit records."""

    def __init__(self, limits: RiskLimits, repository: GatewayRepository | None = None) -> None:
        self._limits = limits
        self._repository = repository or GatewayRepository()
        self._book = OrderBook()
        self._positions: dict[str, Decimal] = {}

    async def consume(self, events: AsyncIterable[MarketEvent]) -> int:
        count = 0
        async for event in events:
            self._book.apply(event)
            self._repository.record_event(event)
            count += 1
        return count

    def evaluate(self, order: OrderRequest) -> OrderDecision:
        top = self._book.top(order.symbol)
        if not top:
            return self._record(order, False, "market data unavailable", None)
        reference_price = top.ask if order.side == "buy" else top.bid
        notional = reference_price * order.quantity
        if notional > self._limits.max_order_notional:
            return self._record(order, False, "order notional exceeds limit", reference_price)
        direction = Decimal("1") if order.side == "buy" else Decimal("-1")
        next_position = self._positions.get(order.symbol, Decimal("0")) + direction * order.quantity
        if abs(next_position) > self._limits.max_position_quantity:
            return self._record(order, False, "position limit exceeded", reference_price)
        self._positions[order.symbol] = next_position
        return self._record(order, True, "accepted", reference_price)

    def metrics(self, symbol: str) -> dict[str, str | int | None]:
        top = self._book.top(symbol)
        return {
            "symbol": symbol,
            "sequence": top.sequence if top else None,
            "mid": str(top.mid) if top else None,
            "spread": str(top.spread) if top else None,
            "position": str(self._positions.get(symbol, Decimal("0"))),
            "audited_decisions": self._repository.decision_count(),
        }

    def _record(self, order: OrderRequest, accepted: bool, reason: str, price: Decimal | None) -> OrderDecision:
        decision = OrderDecision(order.client_order_id, accepted, reason, price)
        self._repository.record_decision(decision)
        return decision
