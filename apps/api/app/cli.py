"""Command-line tool: SPX bull put spread entry/exit timing indicator.

Usage (from apps/api):
    python -m app.cli signal        # fresh scan + entry verdict
    python -m app.cli scan          # fresh scan, candidate table
    python -m app.cli candidates    # latest stored candidates
    python -m app.cli approve <id>
    python -m app.cli reject <id>
    python -m app.cli paper-trade <id> [--quantity N]
    python -m app.cli positions     # refresh marks + exit signals
    python -m app.cli close <id>

Paper only. Market data is mock in v1; every command says so.
"""

import argparse
import sys
from uuid import UUID

from fastapi import HTTPException

from app.database import SessionLocal, init_db
from app.routers import candidates as candidates_router
from app.routers import positions as positions_router
from app.services.risk import get_or_create_risk_limits
from app.services.signals import entry_signal, exit_signal

BANNER = "MOCK DATA - simulated quotes, paper trading only, no live orders."


def _short_id(value) -> str:
    return str(value)[:8]


def _resolve_id(db, model, prefix: str):
    """Accept a full UUID or the 8-char prefix shown in tables."""
    try:
        return UUID(prefix)
    except ValueError:
        pass
    matches = [row.id for row in db.query(model).all() if str(row.id).startswith(prefix.lower())]
    if len(matches) == 1:
        return matches[0]
    raise SystemExit(f"no unique match for id prefix {prefix!r} ({len(matches)} matches)")


def _print_candidates(rows, limit: int) -> None:
    if not rows:
        print("No candidates.")
        return
    print(f"{'ID':<10}{'SPREAD':<14}{'DTE':<5}{'CREDIT':<9}{'RoR':<8}{'DELTA':<9}{'SCORE':<7}STATUS")
    for row in rows[:limit]:
        spread = f"{row.short_strike:.0f}/{row.long_strike:.0f}P"
        ror = f"{(row.return_on_risk * 100):.1f}%"
        print(
            f"{_short_id(row.id):<10}{spread:<14}{row.dte:<5}{row.credit_mid:<9.2f}"
            f"{ror:<8}{row.short_delta:<9.2f}{row.total_score:<7.0f}{row.status}"
        )


def _print_entry_signal(rows) -> None:
    signal = entry_signal(rows)
    print(f"\nENTRY SIGNAL: {signal.verdict}")
    for reason in signal.reasons:
        print(f"  - {reason}")
    if signal.verdict == "ENTER":
        print("  Paper-trade the top candidate only after your own approval:")
        print(f"  python -m app.cli approve {_short_id(max(rows, key=lambda c: c.total_score).id)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bps", description="SPX bull put spread entry/exit timing tool (mock data, paper only)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("signal", help="fresh scan + entry verdict")
    sub.add_parser("scan", help="fresh scan, candidate table")
    cand = sub.add_parser("candidates", help="latest stored candidates")
    cand.add_argument("--limit", type=int, default=15)
    for name in ("approve", "reject", "close"):
        p = sub.add_parser(name)
        p.add_argument("id")
    trade = sub.add_parser("paper-trade")
    trade.add_argument("id")
    trade.add_argument("--quantity", type=int, default=1)
    sub.add_parser("positions", help="refresh marks + exit signals")
    sub.add_parser("init-db", help="create tables")
    args = parser.parse_args(argv)

    print(BANNER)
    init_db()
    db = SessionLocal()
    try:
        if args.command == "init-db":
            print("Tables ready.")
        elif args.command in ("signal", "scan"):
            result = candidates_router.scan(db)
            print(f"SPX spot {result.spot_price} (mock), {result.candidates_created} candidate(s) stored.")
            _print_candidates(result.candidates, 15)
            _print_entry_signal(result.candidates)
        elif args.command == "candidates":
            _print_candidates(candidates_router.list_candidates(db), args.limit)
        elif args.command in ("approve", "reject"):
            from app.models import SpreadCandidate

            candidate_id = _resolve_id(db, SpreadCandidate, args.id)
            fn = candidates_router.approve_candidate if args.command == "approve" else candidates_router.reject_candidate
            row = fn(candidate_id, db)
            print(f"Candidate {_short_id(row.id)} -> {row.status}")
        elif args.command == "paper-trade":
            from app.models import SpreadCandidate

            candidate_id = _resolve_id(db, SpreadCandidate, args.id)
            result = candidates_router.paper_trade_candidate(candidate_id, quantity=args.quantity, db=db)
            print(f"Paper order accepted={result.accepted} status={result.status} fill={result.fill_price}")
            if result.errors:
                print("Errors:", "; ".join(result.errors))
        elif args.command == "positions":
            rows = positions_router.list_positions(refresh=True, db=db)
            limits = get_or_create_risk_limits(db)
            open_rows = [r for r in rows if r.status != "CLOSED"]
            if not open_rows:
                print("No open paper positions. Run `signal` to check entry conditions.")
            for row in open_rows:
                signal = exit_signal(row, limits)
                print(
                    f"{_short_id(row.id)} {row.short_strike:.0f}/{row.long_strike:.0f}P exp {row.expiration} "
                    f"qty {row.quantity} entry {row.entry_credit} mark {row.current_mark} "
                    f"uPnL {row.unrealized_pnl} -> EXIT: {signal.verdict}"
                )
                for reason in signal.reasons:
                    print(f"  - {reason}")
        elif args.command == "close":
            from app.models import Position

            position_id = _resolve_id(db, Position, args.id)
            row = positions_router.close_paper_position(position_id, db)
            print(f"Position {_short_id(row.id)} -> {row.status}, realized PnL {row.realized_pnl}")
    except HTTPException as exc:
        print(f"Blocked: {exc.detail}", file=sys.stderr)
        return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
