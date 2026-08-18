import asyncio
from decimal import Decimal

import pytest

from exchange_gateway.feeds import reconnect_delay, simulated_feed
from exchange_gateway.gateway import ExchangeGateway
from exchange_gateway.models import MarketEvent, OrderRequest, RiskLimits
from exchange_gateway.order_book import OrderBook, SequenceGapError
from exchange_gateway.repository import GatewayRepository


def event(sequence: int, bid: str = "100.0", ask: str = "101.0") -> MarketEvent:
    return MarketEvent("BTC-USD", sequence, Decimal(bid), Decimal(ask), "2026-08-19T10:00:00Z")


def gateway() -> ExchangeGateway:
    return ExchangeGateway(
        RiskLimits(max_order_notional=Decimal("1000"), max_position_quantity=Decimal("3")),
        GatewayRepository(),
    )


def test_order_book_calculates_top_of_book_metrics() -> None:
    book = OrderBook()
    top = book.apply(event(1))
    assert top.mid == Decimal("100.5")
    assert top.spread == Decimal("1.0")


def test_order_book_rejects_sequence_gap() -> None:
    book = OrderBook()
    book.apply(event(1))
    with pytest.raises(SequenceGapError):
        book.apply(event(3))


def test_gateway_consumes_async_market_events() -> None:
    service = gateway()
    count = asyncio.run(service.consume(simulated_feed([event(1), event(2, "102.0", "103.0")])))
    assert count == 2
    assert service.metrics("BTC-USD")["sequence"] == 2


def test_gateway_accepts_order_inside_risk_limits() -> None:
    service = gateway()
    asyncio.run(service.consume(simulated_feed([event(1)])))
    decision = service.evaluate(OrderRequest("order-1", "BTC-USD", "buy", Decimal("2")))
    assert decision.accepted is True
    assert decision.reference_price == Decimal("101.0")


def test_gateway_rejects_order_when_market_data_is_missing() -> None:
    decision = gateway().evaluate(OrderRequest("order-1", "BTC-USD", "buy", Decimal("1")))
    assert decision.accepted is False
    assert decision.reason == "market data unavailable"


def test_gateway_rejects_order_above_notional_limit() -> None:
    service = gateway()
    asyncio.run(service.consume(simulated_feed([event(1)])))
    decision = service.evaluate(OrderRequest("order-1", "BTC-USD", "buy", Decimal("10")))
    assert decision.reason == "order notional exceeds limit"


def test_gateway_rejects_position_limit_breach() -> None:
    service = gateway()
    asyncio.run(service.consume(simulated_feed([event(1)])))
    assert service.evaluate(OrderRequest("order-1", "BTC-USD", "buy", Decimal("3"))).accepted
    decision = service.evaluate(OrderRequest("order-2", "BTC-USD", "buy", Decimal("1")))
    assert decision.reason == "position limit exceeded"


def test_repository_retains_latest_mid_price() -> None:
    repository = GatewayRepository()
    repository.record_event(event(1, "100.0", "102.0"))
    assert repository.latest_price("BTC-USD") == Decimal("101.0")


def test_reconnect_delay_is_bounded() -> None:
    assert reconnect_delay(0) == 1
    assert reconnect_delay(4) == 16
    assert reconnect_delay(10) == 30


def test_invalid_market_event_is_rejected() -> None:
    with pytest.raises(ValueError):
        event(1, "101.0", "100.0")
