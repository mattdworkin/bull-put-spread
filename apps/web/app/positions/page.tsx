"use client";

import { useEffect, useState } from "react";
import { RefreshCw, XCircle } from "lucide-react";
import { apiRequest, money, pct, points, Position } from "@/lib/api";
import { StatusPill } from "@/components/StatusPill";

export default function PositionsPage() {
  const [positions, setPositions] = useState<Position[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load(refresh = false) {
    setLoading(true);
    setError(null);
    try {
      setPositions(await apiRequest<Position[]>(`/api/positions${refresh ? "?refresh=true" : ""}`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load positions");
    } finally {
      setLoading(false);
    }
  }

  async function closePosition(positionId: string) {
    setBusyId(positionId);
    setError(null);
    try {
      await apiRequest(`/api/positions/${positionId}/close-paper`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to close position");
    } finally {
      setBusyId(null);
    }
  }

  useEffect(() => {
    load(true);
  }, []);

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-ink">Open Positions</h2>
          <p className="mt-1 text-sm text-slate-600">Paper positions with exit signals</p>
        </div>
        <button
          onClick={() => load(true)}
          className="inline-flex w-full items-center justify-center gap-2 rounded-md border border-cobalt bg-white px-4 py-2 text-sm font-semibold text-cobalt transition hover:bg-blue-50 sm:w-auto"
        >
          <RefreshCw aria-hidden className="h-4 w-4" />
          Refresh Marks
        </button>
      </div>
      {error ? <div className="rounded-md border border-berry bg-red-50 p-3 text-sm text-berry">{error}</div> : null}
      <section className="overflow-hidden rounded-md border border-line bg-white shadow-soft">
        <div className="overflow-x-auto">
          <table className="min-w-[1060px] text-left text-sm">
            <thead className="bg-panel text-xs uppercase text-slate-600">
              <tr>
                {[
                  "Expiration",
                  "DTE",
                  "Strikes",
                  "Qty",
                  "Entry Credit",
                  "Current Value",
                  "P/L",
                  "Captured",
                  "Short Delta",
                  "Distance",
                  "Status",
                  "Exit Signal",
                  "Actions"
                ].map((heading) => (
                  <th key={heading} className="border-b border-line px-3 py-3 font-semibold">
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td className="px-3 py-5 text-slate-600" colSpan={13}>
                    Loading positions
                  </td>
                </tr>
              ) : positions.length === 0 ? (
                <tr>
                  <td className="px-3 py-5 text-slate-600" colSpan={13}>
                    No positions yet
                  </td>
                </tr>
              ) : (
                positions.map((position) => (
                  <tr key={position.id} className="border-b border-line last:border-0">
                    <td className="px-3 py-3">{position.expiration}</td>
                    <td className="px-3 py-3">{daysToExpiration(position.expiration)}</td>
                    <td className="px-3 py-3">
                      {points(position.short_strike)} / {points(position.long_strike)}
                    </td>
                    <td className="px-3 py-3">{position.quantity}</td>
                    <td className="px-3 py-3">{points(position.entry_credit)}</td>
                    <td className="px-3 py-3">{points(position.current_mark)}</td>
                    <td className={`px-3 py-3 font-semibold ${Number(position.unrealized_pnl ?? 0) >= 0 ? "text-pine" : "text-berry"}`}>
                      {money(position.unrealized_pnl)}
                    </td>
                    <td className="px-3 py-3">{pct(position.percent_max_profit_captured)}</td>
                    <td className="px-3 py-3">{points(position.short_delta)}</td>
                    <td className="px-3 py-3">{pct(position.distance_to_short_strike_pct, true)}</td>
                    <td className="px-3 py-3">
                      <StatusPill value={position.status} />
                    </td>
                    <td className="px-3 py-3">
                      <StatusPill value={position.exit_signal} />
                    </td>
                    <td className="px-3 py-3">
                      <button
                        onClick={() => closePosition(position.id)}
                        disabled={position.status === "CLOSED" || busyId === position.id}
                        className="inline-flex items-center gap-1 rounded-md border border-berry px-2 py-1 text-xs font-semibold text-berry hover:bg-red-50 disabled:opacity-60"
                      >
                        <XCircle aria-hidden className="h-3.5 w-3.5" />
                        Close
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

function daysToExpiration(expiration: string): number {
  const today = new Date();
  const exp = new Date(`${expiration}T16:00:00`);
  return Math.max(0, Math.ceil((exp.getTime() - today.getTime()) / 86_400_000));
}

