"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { Save, ShieldCheck } from "lucide-react";
import { MetricCard } from "@/components/MetricCard";
import { apiRequest, money, pct, points, Position, RiskLimits, toNumber } from "@/lib/api";

const editableFields: Array<keyof RiskLimits> = [
  "max_loss_per_trade",
  "max_portfolio_max_loss",
  "max_open_positions",
  "max_short_delta_abs",
  "max_daily_loss",
  "min_credit_pct_of_width",
  "min_return_on_risk",
  "target_short_delta_min",
  "target_short_delta_max",
  "target_dte",
  "min_dte",
  "max_dte",
  "quote_stale_minutes",
  "take_profit_min_pct",
  "stop_loss_multiple",
  "delta_exit_abs",
  "expiration_risk_dte"
];

export default function RiskPage() {
  const [limits, setLimits] = useState<RiskLimits | null>(null);
  const [positions, setPositions] = useState<Position[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setError(null);
    try {
      const [riskLimits, openPositions] = await Promise.all([
        apiRequest<RiskLimits>("/api/config/risk-limits"),
        apiRequest<Position[]>("/api/positions")
      ]);
      setLimits(riskLimits);
      setPositions(openPositions);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load risk dashboard");
    }
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!limits) return;
    setSaving(true);
    setError(null);
    try {
      const payload: Record<string, string | number | boolean> = Object.fromEntries(
        editableFields.map((field) => [field, field.includes("dte") || field.includes("positions") || field.includes("minutes") ? Number(limits[field]) : String(limits[field])])
      );
      payload.manual_approval_required = limits.manual_approval_required;
      payload.live_trading_enabled = limits.live_trading_enabled;
      const updated = await apiRequest<RiskLimits>("/api/config/risk-limits", {
        method: "PUT",
        body: JSON.stringify(payload)
      });
      setLimits(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save limits");
    } finally {
      setSaving(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  const metrics = useMemo(() => {
    const open = positions.filter((position) => position.status !== "CLOSED");
    return {
      totalMaxLoss: open.reduce((sum, position) => sum + toNumber(position.max_loss), 0),
      netDelta: open.reduce((sum, position) => sum + toNumber(position.net_delta) * position.quantity, 0),
      openCount: open.length,
      dailyRealized: positions.reduce((sum, position) => sum + toNumber(position.realized_pnl), 0),
      dailyUnrealized: open.reduce((sum, position) => sum + toNumber(position.unrealized_pnl), 0),
      byExpiration: groupRisk(open, "expiration"),
      byStrike: groupRisk(open, "short_strike")
    };
  }, [positions]);

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-ink">Risk Dashboard</h2>
        <p className="mt-1 text-sm text-slate-600">Portfolio exposure and guardrails</p>
      </div>
      {error ? <div className="rounded-md border border-berry bg-red-50 p-3 text-sm text-berry">{error}</div> : null}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <MetricCard label="Total Max Loss" value={money(metrics.totalMaxLoss)} tone="bad" />
        <MetricCard label="Net Delta" value={points(metrics.netDelta)} />
        <MetricCard label="Open Spreads" value={String(metrics.openCount)} />
        <MetricCard label="Daily Realized P/L" value={money(metrics.dailyRealized)} tone={metrics.dailyRealized >= 0 ? "good" : "bad"} />
        <MetricCard label="Daily Unrealized P/L" value={money(metrics.dailyUnrealized)} tone={metrics.dailyUnrealized >= 0 ? "good" : "bad"} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <RiskBreakdown title="Risk By Expiration" rows={metrics.byExpiration} />
        <RiskBreakdown title="Risk By Strike Zone" rows={metrics.byStrike} />
      </div>

      {limits ? (
        <form onSubmit={save} className="rounded-md border border-line bg-white p-4 shadow-soft">
          <div className="mb-4 flex items-center gap-2">
            <ShieldCheck aria-hidden className="h-5 w-5 text-pine" />
            <h3 className="text-base font-semibold">Risk Limit Settings</h3>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {editableFields.map((field) => (
              <label key={field} className="text-sm font-medium text-slate-700">
                {field.replaceAll("_", " ")}
                <input
                  className="mt-1 w-full rounded-md border border-line bg-white px-3 py-2 text-ink outline-none focus:border-cobalt"
                  value={String(limits[field])}
                  onChange={(event) => setLimits({ ...limits, [field]: event.target.value })}
                />
              </label>
            ))}
          </div>
          <label className="mt-4 flex items-center gap-2 text-sm font-medium text-slate-700">
            <input
              type="checkbox"
              checked={limits.manual_approval_required}
              onChange={(event) => setLimits({ ...limits, manual_approval_required: event.target.checked })}
            />
            Manual approval required
          </label>
          <label className="mt-2 flex items-center gap-2 text-sm font-medium text-slate-700">
            <input
              type="checkbox"
              checked={limits.live_trading_enabled}
              onChange={(event) => setLimits({ ...limits, live_trading_enabled: event.target.checked })}
            />
            Live trading enabled
          </label>
          <div className="mt-4">
            <button
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-md border border-pine bg-pine px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-60"
            >
              <Save aria-hidden className="h-4 w-4" />
              Save Limits
            </button>
          </div>
          <div className="mt-3 text-sm text-slate-600">
            Live trading remains inactive unless the backend broker mode is changed from paper.
          </div>
        </form>
      ) : null}
    </div>
  );
}

function groupRisk(positions: Position[], key: "expiration" | "short_strike") {
  return Object.entries(
    positions.reduce<Record<string, number>>((acc, position) => {
      const group = String(position[key]);
      acc[group] = (acc[group] ?? 0) + toNumber(position.max_loss);
      return acc;
    }, {})
  ).map(([label, value]) => ({ label, value }));
}

function RiskBreakdown({ title, rows }: { title: string; rows: Array<{ label: string; value: number }> }) {
  return (
    <section className="rounded-md border border-line bg-white p-4 shadow-soft">
      <h3 className="mb-3 text-base font-semibold">{title}</h3>
      {rows.length === 0 ? (
        <div className="text-sm text-slate-600">No open risk</div>
      ) : (
        <div className="space-y-2">
          {rows.map((row) => (
            <div key={row.label} className="flex items-center justify-between border-b border-line py-2 text-sm last:border-0">
              <span>{row.label}</span>
              <span className="font-semibold">{money(row.value)}</span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
