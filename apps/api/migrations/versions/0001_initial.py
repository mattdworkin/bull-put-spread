"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-29
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def _uuid_pk():
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True)


def upgrade() -> None:
    op.create_table(
        "option_snapshots",
        _uuid_pk(),
        sa.Column("underlying", sa.String(16), nullable=False),
        sa.Column("spot_price", sa.Numeric(14, 4), nullable=False),
        sa.Column("expiration", sa.Date(), nullable=False),
        sa.Column("expiration_type", sa.String(16), nullable=False),
        sa.Column("strike", sa.Numeric(14, 4), nullable=False),
        sa.Column("option_type", sa.String(8), nullable=False),
        sa.Column("bid", sa.Numeric(14, 4)),
        sa.Column("ask", sa.Numeric(14, 4)),
        sa.Column("mid", sa.Numeric(14, 4)),
        sa.Column("delta", sa.Numeric(14, 6)),
        sa.Column("theta", sa.Numeric(14, 6)),
        sa.Column("vega", sa.Numeric(14, 6)),
        sa.Column("gamma", sa.Numeric(14, 8)),
        sa.Column("volume", sa.Integer()),
        sa.Column("open_interest", sa.Integer()),
        sa.Column("broker_contract_id", sa.String(128)),
        sa.Column("captured_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "spread_candidates",
        _uuid_pk(),
        sa.Column("underlying", sa.String(16), nullable=False),
        sa.Column("expiration", sa.Date(), nullable=False),
        sa.Column("expiration_type", sa.String(16), nullable=False),
        sa.Column("dte", sa.Integer(), nullable=False),
        sa.Column("short_put_contract_id", sa.String(128), nullable=False),
        sa.Column("long_put_contract_id", sa.String(128), nullable=False),
        sa.Column("short_strike", sa.Numeric(14, 4), nullable=False),
        sa.Column("long_strike", sa.Numeric(14, 4), nullable=False),
        sa.Column("width", sa.Numeric(14, 4), nullable=False),
        sa.Column("credit_mid", sa.Numeric(14, 4), nullable=False),
        sa.Column("credit_bid", sa.Numeric(14, 4), nullable=False),
        sa.Column("credit_ask", sa.Numeric(14, 4), nullable=False),
        sa.Column("max_profit", sa.Numeric(14, 4), nullable=False),
        sa.Column("max_loss", sa.Numeric(14, 4), nullable=False),
        sa.Column("breakeven", sa.Numeric(14, 4), nullable=False),
        sa.Column("return_on_risk", sa.Numeric(14, 6), nullable=False),
        sa.Column("short_delta", sa.Numeric(14, 6), nullable=False),
        sa.Column("net_delta", sa.Numeric(14, 6), nullable=False),
        sa.Column("distance_to_short_strike_pct", sa.Numeric(14, 6), nullable=False),
        sa.Column("liquidity_score", sa.Numeric(8, 4), nullable=False),
        sa.Column("risk_score", sa.Numeric(8, 4), nullable=False),
        sa.Column("total_score", sa.Numeric(8, 4), nullable=False),
        sa.Column("warnings", postgresql.JSONB(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "positions",
        _uuid_pk(),
        sa.Column("strategy", sa.String(64), nullable=False),
        sa.Column("underlying", sa.String(16), nullable=False),
        sa.Column("expiration", sa.Date(), nullable=False),
        sa.Column("expiration_type", sa.String(16), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("short_strike", sa.Numeric(14, 4), nullable=False),
        sa.Column("long_strike", sa.Numeric(14, 4), nullable=False),
        sa.Column("entry_credit", sa.Numeric(14, 4), nullable=False),
        sa.Column("entry_time", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("current_mark", sa.Numeric(14, 4)),
        sa.Column("unrealized_pnl", sa.Numeric(14, 4)),
        sa.Column("realized_pnl", sa.Numeric(14, 4)),
        sa.Column("percent_max_profit_captured", sa.Numeric(14, 6)),
        sa.Column("short_delta", sa.Numeric(14, 6)),
        sa.Column("net_delta", sa.Numeric(14, 6)),
        sa.Column("distance_to_short_strike_pct", sa.Numeric(14, 6)),
        sa.Column("max_loss", sa.Numeric(14, 4)),
        sa.Column("status", sa.String(64), nullable=False),
        sa.Column("exit_signal", sa.String(64)),
        sa.Column("broker_order_id", sa.String(128)),
        sa.Column("broker_position_id", sa.String(128)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "orders",
        _uuid_pk(),
        sa.Column("position_id", postgresql.UUID(as_uuid=True)),
        sa.Column("order_type", sa.String(64), nullable=False),
        sa.Column("status", sa.String(64), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("limit_price", sa.Numeric(14, 4), nullable=False),
        sa.Column("broker_order_id", sa.String(128)),
        sa.Column("legs", postgresql.JSONB(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("filled_at", sa.DateTime(timezone=True)),
        sa.Column("fill_price", sa.Numeric(14, 4)),
        sa.Column("error_message", sa.Text()),
    )
    op.create_table(
        "risk_limits",
        _uuid_pk(),
        sa.Column("max_loss_per_trade", sa.Numeric(14, 4), nullable=False),
        sa.Column("max_portfolio_max_loss", sa.Numeric(14, 4), nullable=False),
        sa.Column("max_open_positions", sa.Integer(), nullable=False),
        sa.Column("max_short_delta_abs", sa.Numeric(14, 6), nullable=False),
        sa.Column("max_daily_loss", sa.Numeric(14, 4), nullable=False),
        sa.Column("min_credit_pct_of_width", sa.Numeric(14, 6), nullable=False),
        sa.Column("min_return_on_risk", sa.Numeric(14, 6), nullable=False),
        sa.Column("target_short_delta_min", sa.Numeric(14, 6), nullable=False),
        sa.Column("target_short_delta_max", sa.Numeric(14, 6), nullable=False),
        sa.Column("target_dte", sa.Integer(), nullable=False),
        sa.Column("min_dte", sa.Integer(), nullable=False),
        sa.Column("max_dte", sa.Integer(), nullable=False),
        sa.Column("allowed_expiration_types", postgresql.JSONB(), nullable=False),
        sa.Column("live_trading_enabled", sa.Boolean(), nullable=False),
        sa.Column("manual_approval_required", sa.Boolean(), nullable=False),
        sa.Column("quote_stale_minutes", sa.Integer(), nullable=False),
        sa.Column("take_profit_min_pct", sa.Numeric(14, 6), nullable=False),
        sa.Column("take_profit_max_pct", sa.Numeric(14, 6), nullable=False),
        sa.Column("stop_loss_multiple", sa.Numeric(14, 6), nullable=False),
        sa.Column("delta_exit_abs", sa.Numeric(14, 6), nullable=False),
        sa.Column("expiration_risk_dte", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "audit_logs",
        _uuid_pk(),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("entity_type", sa.String(64)),
        sa.Column("entity_id", sa.String(128)),
        sa.Column("details", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("risk_limits")
    op.drop_table("orders")
    op.drop_table("positions")
    op.drop_table("spread_candidates")
    op.drop_table("option_snapshots")

