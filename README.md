# Bull Put Spread Timing Tool

An entry/exit indicator for SPX bull put spreads. It answers two questions:

1. **Is now a good time to enter?** `signal` scans for spreads that pass the
   entry filters and grades the best setup: `ENTER`, `WATCH`, or `NO_TRADE`,
   with the reasons.
2. **When should I exit?** `positions` marks open paper positions and reports
   `HOLD`, `TAKE_PROFIT`, `STOP_LOSS`, `DELTA_BREACH`, or `EXPIRATION_RISK`,
   with the actual price levels.

## Honest status

- **Market data is mock.** The indicator logic, filters, scoring, risk checks,
  and exit triggers are real; the quotes feeding them are simulated
  (`MARKET_DATA_MODE=mock` is the only mode). Every command prints this.
- **Paper only.** There is no live-trading or real-broker submission path.
  Safety defaults: `BROKER_MODE=paper`, `LIVE_TRADING_ENABLED=false`,
  `REQUIRE_MANUAL_APPROVAL=true`, no market orders, no naked short puts.
- A FastAPI backend and Next.js dashboard are included for browsing the same
  data, but the CLI is the tool; the dashboard is optional.

## Quickstart (one command)

macOS/Linux:

```bash
./scripts/setup.sh        # or: make setup
cd apps/api && .venv/bin/python -m app.cli signal
```

Windows PowerShell:

```powershell
.\scripts\setup.ps1
cd apps\api; .venv\Scripts\python.exe -m app.cli signal
```

No Docker, no env files: the database defaults to a local SQLite file
(`apps/api/bps.db`, created automatically). To use Postgres instead, start
`docker compose up -d postgres` and set
`DATABASE_URL=postgresql+psycopg://spx:spx@localhost:5432/spx_spread_trader`.

## Day-to-day use

```bash
cd apps/api
.venv/bin/python -m app.cli signal                 # fresh scan + entry verdict
.venv/bin/python -m app.cli candidates             # latest stored candidates
.venv/bin/python -m app.cli approve <id>           # ids accept the 8-char prefix shown
.venv/bin/python -m app.cli paper-trade <id>       # risk-checked simulated fill
.venv/bin/python -m app.cli positions              # marks + exit signals
.venv/bin/python -m app.cli close <id>             # close a paper position
```

`make signal`, `make positions`, and `make test` wrap the common ones.

## How the indicator decides

Entry filters (a candidate must pass all of them): 35-55 DTE (target 45),
PM-settled, short-put delta -0.20 to -0.10, credit at least 20% of spread
width, return on risk at least 8%, widths 25/50/100. Survivors are scored
0-100 on delta fit, return on risk, liquidity, distance to the short strike,
DTE, and width. Verdict: best score >= 70 `ENTER`, 55-69 `WATCH`, below that
or no candidates `NO_TRADE`.

Exit triggers (from the risk limits, editable via the API): take profit at
50-75% of max profit captured, stop loss when the mark reaches 2x entry
credit, delta breach when |short delta| exceeds 0.30, expiration risk at
7 DTE. `positions` shows the take-profit and stop prices before they trigger.

## Configuration

Environment variables (all optional; defaults are the safe ones):
`DATABASE_URL`, `BROKER_MODE=paper`, `LIVE_TRADING_ENABLED=false`,
`MARKET_DATA_MODE=mock`, `REQUIRE_MANUAL_APPROVAL=true`,
`API_CORS_ORIGINS=http://localhost:3000`, `ENABLE_SCHEDULER=false`.
See `apps/api/.env.example`. Risk limits (max loss per trade, position caps,
exit thresholds) live in the database and are read/updated through
`GET|PUT /api/config/risk-limits`.

## Optional dashboard

```bash
make api        # FastAPI on :8000
npm install && npm run web:dev   # Next.js on :3000
```

API: `GET /health`, `POST /api/scan`, `GET /api/candidates`,
`POST /api/candidates/{id}/approve|reject|paper-trade`, `GET /api/positions`,
`POST /api/positions/{id}/close-paper`, `GET|PUT /api/config/risk-limits`,
`GET /api/orders`, `GET /api/audit-logs`.

## Tests

```bash
make test       # backend pytest suite
```

## Layout

```text
apps/api/    FastAPI backend, scanner, risk engine, signals, CLI, tests
apps/web/    optional Next.js dashboard
packages/    shared TypeScript types
scripts/     one-command setup (setup.sh / setup.ps1)
```
