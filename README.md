# SPX Spread Trader

Paper-first SPX bull put spread scanner, risk engine, dashboard, and position monitor.

The app is safe by default:

- `BROKER_MODE=paper`
- `LIVE_TRADING_ENABLED=false`
- `REQUIRE_MANUAL_APPROVAL=true`
- no market orders
- no naked short puts
- no live broker submission path in v1

## Stack

- Backend: FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL, APScheduler
- Frontend: Next.js App Router, TypeScript, Tailwind
- Data/broker v1: mock SPX/SPXW market data and paper broker

## Repository Layout

```text
apps/
  api/      FastAPI backend, services, SQLAlchemy models, Alembic, tests
  web/      Next.js dashboard
packages/
  shared/   Shared TypeScript types
```

## Local Setup

Start PostgreSQL:

```bash
docker compose up -d postgres
```

Backend:

```bash
cd apps/api
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

On macOS/Linux: use `source .venv/bin/activate` instead of `.venv\Scripts\activate`, and `cp .env.example .env` instead of `copy .env.example .env`.

Frontend:

```bash
npm install
copy apps\web\.env.local.example apps\web\.env.local
npm run web:dev
```

On macOS/Linux: use `cp apps/web/.env.local.example apps/web/.env.local` instead of `copy apps\web\.env.local.example apps\web\.env.local`.

Then open `http://localhost:3000`.

## Tests

Backend:

```bash
cd apps/api
python -m pytest -q
```

Root shortcut:

```bash
npm test
```

Frontend build:

```bash
npm run web:build
```

## Paper Mode

`POST /api/scan` uses the mock market-data provider to generate SPX/SPXW option quotes, filters for roughly 45 DTE PM-settled put spreads, calculates spread economics, and stores candidates.

`POST /api/candidates/{id}/paper-trade` runs the candidate through the risk engine, builds a two-leg net-credit limit order, and records a simulated fill and paper position.

## Live Trading

Live trading is intentionally not implemented in v1. The broker abstraction includes `paper`, `dry_run_live`, and `live` modes so IBKR or tastytrade can be added later, but only `paper` is operational. A future live mode should first add dry-run broker previews using real account connectivity without order submission.

## API Highlights

- `GET /health`
- `POST /api/scan`
- `GET /api/candidates`
- `POST /api/candidates/{id}/paper-trade`
- `POST /api/candidates/{id}/approve`
- `POST /api/candidates/{id}/reject`
- `GET /api/positions`
- `POST /api/positions/{id}/close-paper`
- `GET /api/config/risk-limits`
- `PUT /api/config/risk-limits`
- `GET /api/orders`
- `GET /api/audit-logs`

