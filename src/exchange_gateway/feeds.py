from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Iterable

from .models import MarketEvent


async def simulated_feed(events: Iterable[MarketEvent]) -> AsyncIterator[MarketEvent]:
    """Yield deterministic updates while preserving the same async boundary as a live feed."""
    for event in events:
        await asyncio.sleep(0)
        yield event


async def websocket_feed(url: str) -> AsyncIterator[MarketEvent]:
    """Connect to a WebSocket feed when a real venue URL is supplied by deployment configuration."""
    import websockets

    async with websockets.connect(url, ping_interval=20, ping_timeout=20) as socket:
        async for message in socket:
            yield MarketEvent.from_mapping(json.loads(message))


def reconnect_delay(attempt: int, maximum_seconds: int = 30) -> int:
    if attempt < 0:
        raise ValueError("attempt must not be negative")
    return min(2 ** attempt, maximum_seconds)
