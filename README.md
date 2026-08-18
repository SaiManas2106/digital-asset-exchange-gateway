# Digital Asset Exchange Gateway

A production-style but deliberately simulated Python service for receiving real-time market data, tracking top-of-book state, applying order-risk controls, and recording auditable decisions.

It exists to demonstrate the backend concerns behind an exchange-connected platform without claiming connectivity to a live exchange, blockchain, or trading account.

## What it demonstrates

- Async Python event consumption with a deterministic simulated feed and an optional WebSocket feed adapter.
- FastAPI endpoints for market-event ingestion, order evaluation, health checks, and market metrics.
- Sequence-aware top-of-book processing with bid, ask, spread, and mid-price metrics.
- Order-notional and position risk limits before an order can be accepted.
- SQLite-backed ownership of market events and order decisions.
- Exponential reconnect-delay logic, Docker packaging, GitHub Actions CI, and automated tests.

## Architecture

```text
simulated or WebSocket feed
          |
          v
async event consumer -> sequence-aware order book -> SQL audit store
                                  |
                                  v
                            risk evaluation
                                  |
                                  v
                         FastAPI order endpoints
```

## Run locally

Requires Python 3.11 or later.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
uvicorn exchange_gateway.app:app --reload
```

On PowerShell, activate with `.venv\Scripts\Activate.ps1`.

## Try the API

```bash
curl -X POST http://127.0.0.1:8000/market-events \
  -H "Content-Type: application/json" \
  -d '{"symbol":"BTC-USD","sequence":1,"bid":"100.0","ask":"101.0","received_at":"2026-08-19T10:00:00Z"}'

curl -X POST http://127.0.0.1:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"client_order_id":"demo-1","symbol":"BTC-USD","side":"buy","quantity":"1"}'

curl http://127.0.0.1:8000/markets/BTC-USD
```

## Scope boundary

This repository is a portfolio project. It does not execute trades, connect to a live exchange, hold credentials, manage real funds, or provide investment advice. A production integration would require venue-specific authentication, durable PostgreSQL storage, replay and reconciliation handling, rate-limit controls, secrets management, monitoring, and operational approval.
