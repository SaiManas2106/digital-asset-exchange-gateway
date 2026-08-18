from decimal import Decimal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .gateway import ExchangeGateway
from .models import MarketEvent, OrderRequest, RiskLimits

app = FastAPI(title="Digital Asset Exchange Gateway", version="0.1.0")
gateway = ExchangeGateway(RiskLimits(max_order_notional=Decimal("100000"), max_position_quantity=Decimal("10")))


class MarketEventPayload(BaseModel):
    symbol: str
    sequence: int
    bid: Decimal
    ask: Decimal
    received_at: str


class OrderPayload(BaseModel):
    client_order_id: str
    symbol: str
    side: str
    quantity: Decimal


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/market-events")
async def ingest_market_event(payload: MarketEventPayload) -> dict[str, int]:
    event = MarketEvent.from_mapping(payload.model_dump())
    count = await gateway.consume(_one_event(event))
    return {"accepted_events": count}


@app.post("/orders")
def submit_order(payload: OrderPayload) -> dict[str, str | bool | None]:
    try:
        decision = gateway.evaluate(OrderRequest(**payload.model_dump()))
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {
        "accepted": decision.accepted,
        "reason": decision.reason,
        "reference_price": str(decision.reference_price) if decision.reference_price else None,
    }


@app.get("/markets/{symbol}")
def market_metrics(symbol: str) -> dict[str, str | int | None]:
    return gateway.metrics(symbol)


async def _one_event(event: MarketEvent):
    yield event
