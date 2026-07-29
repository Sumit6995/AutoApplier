import { useEffect, useState } from "react";
import { applyApi } from "../services/api";
import type { Application } from "../types";

export function ApplicationsPage() {
  const [apps, setApps] = useState<Application[]>([]);

  useEffect(() => {
    applyApi.applications().then(setApps).catch(() => undefined);
  }, []);

  const exportExcel = async () => {
    const blob = await applyApi.exportExcel();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "applications.xlsx";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-semibold">Applications</h1>
          <p className="mt-1 text-sm text-slate-400">Track status and export to Excel.</p>
        </div>
        <button
          onClick={exportExcel}
          className="rounded-lg border border-white/10 px-4 py-2 text-sm hover:bg-white/5"
        >
          Export Excel
        </button>
      </header>

      <div className="overflow-x-auto rounded-2xl border border-white/5">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-ink-900 text-slate-400">
            <tr>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Score</th>
              <th className="px-4 py-3">Recommendation</th>
              <th className="px-4 py-3">Applied</th>
            </tr>
          </thead>
          <tbody>
            {apps.map((a) => (
              <tr key={a.id} className="border-t border-white/5">
                <td className="px-4 py-3 capitalize text-accent">{a.status}</td>
                <td className="px-4 py-3">{a.match_score ?? "—"}</td>
                <td className="max-w-md truncate px-4 py-3 text-slate-300">
                  {a.recommendation || "—"}
                </td>
                <td className="px-4 py-3 text-slate-400">
                  {a.applied_at ? new Date(a.applied_at).toLocaleString() : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {apps.length === 0 && (
          <p className="p-4 text-sm text-slate-500">No applications yet.</p>
        )}
      </div>
    </div>
  );
}
