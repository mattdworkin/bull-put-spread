"use client";

import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { apiRequest, AuditLog } from "@/lib/api";
import { StatusPill } from "@/components/StatusPill";

export default function AuditLogPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      setLogs(await apiRequest<AuditLog[]>("/api/audit-logs"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load audit log");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-ink">Audit Log</h2>
          <p className="mt-1 text-sm text-slate-600">Scans, approvals, orders, fills, and risk blocks</p>
        </div>
        <button
          onClick={load}
          className="inline-flex w-full items-center justify-center gap-2 rounded-md border border-cobalt bg-white px-4 py-2 text-sm font-semibold text-cobalt transition hover:bg-blue-50 sm:w-auto"
        >
          <RefreshCw aria-hidden className="h-4 w-4" />
          Refresh
        </button>
      </div>
      {error ? <div className="rounded-md border border-berry bg-red-50 p-3 text-sm text-berry">{error}</div> : null}
      <section className="overflow-hidden rounded-md border border-line bg-white shadow-soft">
        <div className="overflow-x-auto">
          <table className="min-w-[900px] text-left text-sm">
            <thead className="bg-panel text-xs uppercase text-slate-600">
              <tr>
                <th className="border-b border-line px-3 py-3 font-semibold">Timestamp</th>
                <th className="border-b border-line px-3 py-3 font-semibold">Event</th>
                <th className="border-b border-line px-3 py-3 font-semibold">Entity</th>
                <th className="border-b border-line px-3 py-3 font-semibold">Details</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td className="px-3 py-5 text-slate-600" colSpan={4}>
                    Loading audit log
                  </td>
                </tr>
              ) : logs.length === 0 ? (
                <tr>
                  <td className="px-3 py-5 text-slate-600" colSpan={4}>
                    No audit entries yet
                  </td>
                </tr>
              ) : (
                logs.map((log) => (
                  <tr key={log.id} className="border-b border-line last:border-0">
                    <td className="px-3 py-3">{new Date(log.created_at).toLocaleString()}</td>
                    <td className="px-3 py-3">
                      <StatusPill value={log.event_type} />
                    </td>
                    <td className="px-3 py-3">
                      {log.entity_type || "system"}
                      {log.entity_id ? <span className="block max-w-[260px] truncate text-xs text-slate-500">{log.entity_id}</span> : null}
                    </td>
                    <td className="px-3 py-3">
                      <pre className="max-w-[520px] overflow-x-auto whitespace-pre-wrap rounded-md bg-panel p-2 text-xs text-slate-700">
                        {JSON.stringify(log.details, null, 2)}
                      </pre>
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

