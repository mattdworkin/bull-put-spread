"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Play, RefreshCw, XCircle } from "lucide-react";
import { apiRequest, Candidate, money, pct, points } from "@/lib/api";
import { StatusPill } from "@/components/StatusPill";

export default function ScannerPage() {
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      setCandidates(await apiRequest<Candidate[]>("/api/candidates"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load candidates");
    } finally {
      setLoading(false);
    }
  }

  async function runScan() {
    setBusyId("scan");
    setError(null);
    try {
      const response = await apiRequest<{ candidates: Candidate[] }>("/api/scan", { method: "POST" });
      setCandidates(response.candidates);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scan failed");
    } finally {
      setBusyId(null);
    }
  }

  async function action(candidateId: string, path: string) {
    setBusyId(candidateId);
    setError(null);
    try {
      await apiRequest(`/api/candidates/${candidateId}/${path}`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setBusyId(null);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-ink">Scanner</h2>
          <p className="mt-1 text-sm text-slate-600">Ranked SPXW bull put spread candidates</p>
        </div>
        <button
          onClick={runScan}
          disabled={busyId === "scan"}
          className="inline-flex w-full items-center justify-center gap-2 rounded-md border border-pine bg-pine px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:opacity-60 sm:w-auto"
        >
          <RefreshCw aria-hidden className={`h-4 w-4 ${busyId === "scan" ? "animate-spin" : ""}`} />
          Run Scan
        </button>
      </div>

      {error ? <div className="rounded-md border border-berry bg-red-50 p-3 text-sm text-berry">{error}</div> : null}

      <section className="overflow-hidden rounded-md border border-line bg-white shadow-soft">
        <div className="overflow-x-auto">
          <table className="min-w-[1180px] text-left text-sm">
            <thead className="bg-panel text-xs uppercase text-slate-600">
              <tr>
                {[
                  "Expiration",
                  "DTE",
                  "Short",
                  "Long",
                  "Delta",
                  "Credit",
                  "Width",
                  "Max Loss",
                  "ROR",
                  "Breakeven",
                  "Distance",
                  "Liquidity",
                  "Score",
                  "Warnings",
                  "Status",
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
                  <td className="px-3 py-5 text-slate-600" colSpan={16}>
                    Loading candidates
                  </td>
                </tr>
              ) : candidates.length === 0 ? (
                <tr>
                  <td className="px-3 py-5 text-slate-600" colSpan={16}>
                    No candidates yet
                  </td>
                </tr>
              ) : (
                candidates.map((candidate) => (
                  <tr key={candidate.id} className="border-b border-line last:border-0">
                    <td className="px-3 py-3">{candidate.expiration}</td>
                    <td className="px-3 py-3">{candidate.dte}</td>
                    <td className="px-3 py-3">{points(candidate.short_strike)}</td>
                    <td className="px-3 py-3">{points(candidate.long_strike)}</td>
                    <td className="px-3 py-3">{points(candidate.short_delta)}</td>
                    <td className="px-3 py-3">{points(candidate.credit_mid)}</td>
                    <td className="px-3 py-3">{points(candidate.width)}</td>
                    <td className="px-3 py-3">{money(candidate.max_loss)}</td>
                    <td className="px-3 py-3">{pct(candidate.return_on_risk)}</td>
                    <td className="px-3 py-3">{points(candidate.breakeven)}</td>
                    <td className="px-3 py-3">{pct(candidate.distance_to_short_strike_pct, true)}</td>
                    <td className="px-3 py-3">{points(candidate.liquidity_score)}</td>
                    <td className="px-3 py-3 font-semibold">{points(candidate.total_score)}</td>
                    <td className="max-w-[180px] px-3 py-3 text-xs text-slate-600">{candidate.warnings.join(", ") || "None"}</td>
                    <td className="px-3 py-3">
                      <StatusPill value={candidate.status} />
                    </td>
                    <td className="px-3 py-3">
                      <div className="flex flex-wrap gap-2">
                        <button
                          onClick={() => action(candidate.id, "paper-trade")}
                          disabled={busyId === candidate.id}
                          className="inline-flex items-center gap-1 rounded-md border border-pine px-2 py-1 text-xs font-semibold text-pine hover:bg-emerald-50 disabled:opacity-60"
                        >
                          <Play aria-hidden className="h-3.5 w-3.5" />
                          Paper
                        </button>
                        <button
                          onClick={() => action(candidate.id, "approve")}
                          disabled={busyId === candidate.id}
                          className="inline-flex items-center gap-1 rounded-md border border-cobalt px-2 py-1 text-xs font-semibold text-cobalt hover:bg-blue-50 disabled:opacity-60"
                        >
                          <CheckCircle2 aria-hidden className="h-3.5 w-3.5" />
                          Approve
                        </button>
                        <button
                          onClick={() => action(candidate.id, "reject")}
                          disabled={busyId === candidate.id}
                          className="inline-flex items-center gap-1 rounded-md border border-berry px-2 py-1 text-xs font-semibold text-berry hover:bg-red-50 disabled:opacity-60"
                        >
                          <XCircle aria-hidden className="h-3.5 w-3.5" />
                          Reject
                        </button>
                      </div>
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

