from __future__ import annotations

import sqlite3
from decimal import Decimal

from .models import MarketEvent, OrderDecision


class GatewayRepository:
    """Small SQL audit store that keeps event and decision ownership explicit."""

    def __init__(self, database_url: str = ":memory:") -> None:
        self._connection = sqlite3.connect(database_url)
        self._connection.execute(
            """CREATE TABLE IF NOT EXISTS market_events (
            symbol TEXT NOT NULL, sequence INTEGER NOT NULL, bid TEXT NOT NULL,
            ask TEXT NOT NULL, received_at TEXT NOT NULL, PRIMARY KEY(symbol, sequence))"""
        )
        self._connection.execute(
            """CREATE TABLE IF NOT EXISTS order_decisions (
            client_order_id TEXT PRIMARY KEY, accepted INTEGER NOT NULL,
            reason TEXT NOT NULL, reference_price TEXT)"""
        )

    def record_event(self, event: MarketEvent) -> None:
        self._connection.execute(
            "INSERT INTO market_events VALUES (?, ?, ?, ?, ?)",
            (event.symbol, event.sequence, str(event.bid), str(event.ask), event.received_at),
        )
        self._connection.commit()

    def record_decision(self, decision: OrderDecision) -> None:
        self._connection.execute(
            "INSERT INTO order_decisions VALUES (?, ?, ?, ?)",
            (decision.client_order_id, int(decision.accepted), decision.reason,
             str(decision.reference_price) if decision.reference_price else None),
        )
        self._connection.commit()

    def decision_count(self) -> int:
        return int(self._connection.execute("SELECT COUNT(*) FROM order_decisions").fetchone()[0])

    def latest_price(self, symbol: str) -> Decimal | None:
        row = self._connection.execute(
            "SELECT bid, ask FROM market_events WHERE symbol = ? ORDER BY sequence DESC LIMIT 1", (symbol,)
        ).fetchone()
        if not row:
            return None
        return (Decimal(row[0]) + Decimal(row[1])) / Decimal("2")
