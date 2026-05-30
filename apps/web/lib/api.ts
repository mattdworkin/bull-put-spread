export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Candidate = {
  id: string;
  underlying: string;
  expiration: string;
  expiration_type: string;
  dte: number;
  short_strike: number | string;
  long_strike: number | string;
  width: number | string;
  credit_mid: number | string;
  max_loss: number | string;
  breakeven: number | string;
  return_on_risk: number | string;
  short_delta: number | string;
  distance_to_short_strike_pct: number | string;
  liquidity_score: number | string;
  total_score: number | string;
  warnings: string[];
  status: string;
};

export type Position = {
  id: string;
  expiration: string;
  expiration_type: string;
  quantity: number;
  short_strike: number | string;
  long_strike: number | string;
  entry_credit: number | string;
  current_mark: number | string | null;
  unrealized_pnl: number | string | null;
  realized_pnl: number | string | null;
  percent_max_profit_captured: number | string | null;
  short_delta: number | string | null;
  net_delta: number | string | null;
  distance_to_short_strike_pct: number | string | null;
  max_loss: number | string | null;
  status: string;
  exit_signal: string | null;
};

export type RiskLimits = {
  id: string;
  max_loss_per_trade: number | string;
  max_portfolio_max_loss: number | string;
  max_open_positions: number;
  max_short_delta_abs: number | string;
  max_daily_loss: number | string;
  min_credit_pct_of_width: number | string;
  min_return_on_risk: number | string;
  target_short_delta_min: number | string;
  target_short_delta_max: number | string;
  target_dte: number;
  min_dte: number;
  max_dte: number;
  allowed_expiration_types: string[];
  live_trading_enabled: boolean;
  manual_approval_required: boolean;
  quote_stale_minutes: number;
  take_profit_min_pct: number | string;
  stop_loss_multiple: number | string;
  delta_exit_abs: number | string;
  expiration_risk_dte: number;
};

export type AuditLog = {
  id: string;
  event_type: string;
  entity_type: string | null;
  entity_id: string | null;
  details: Record<string, unknown>;
  created_at: string;
};

export type Order = {
  id: string;
  position_id: string | null;
  order_type: string;
  status: string;
  quantity: number;
  limit_price: number | string;
  fill_price: number | string | null;
  submitted_at: string;
};

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || response.statusText);
  }
  return response.json() as Promise<T>;
}

export function toNumber(value: number | string | null | undefined): number {
  if (value === null || value === undefined) return 0;
  return typeof value === "number" ? value : Number(value);
}

export function money(value: number | string | null | undefined): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(toNumber(value));
}

export function points(value: number | string | null | undefined): string {
  return toNumber(value).toFixed(2);
}

export function pct(value: number | string | null | undefined, alreadyPercent = false): string {
  const numeric = toNumber(value);
  return `${(alreadyPercent ? numeric : numeric * 100).toFixed(1)}%`;
}

