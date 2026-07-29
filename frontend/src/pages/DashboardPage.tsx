import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StatCard } from "../components/StatCard";
import { applyApi } from "../services/api";
import type { DashboardData } from "../types";

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    applyApi
      .dashboard()
      .then(setData)
      .catch(() => setError("Could not load dashboard"));
  }, []);

  if (error) return <p className="text-danger">{error}</p>;
  if (!data) return <p className="text-slate-400">Loading dashboard…</p>;

  return (
    <div className="space-y-8">
      <header>
        <h1 className="font-display text-3xl font-semibold">Dashboard</h1>
        <p className="mt-1 text-sm text-slate-400">
          Pipeline health across search, match, and applications.
        </p>
      </header>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <StatCard label="Total Jobs" value={data.total_jobs} icon="work_outline" />
        <StatCard label="Applied" value={data.applied} icon="send" />
        <StatCard label="Interview" value={data.interview} icon="event" />
        <StatCard label="Offer" value={data.offer} icon="emoji_events" />
        <StatCard label="Rejected" value={data.rejected} icon="cancel" />
        <StatCard label="Saved" value={data.saved} icon="bookmark" />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-white/5 bg-ink-900/70 p-5">
          <h2 className="font-display text-lg">Applications / day</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.applications_per_day}>
                <CartesianGrid stroke="rgba(255,255,255,0.06)" vertical={false} />
                <XAxis dataKey="day" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ background: "#111821", border: "1px solid #243044" }}
                />
                <Bar dataKey="count" fill="#3dd6c6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-2xl border border-white/5 bg-ink-900/70 p-5">
          <h2 className="font-display text-lg">Success rate</h2>
          <div className="mt-6 flex items-end gap-3">
            <span className="font-display text-5xl font-semibold text-accent">
              {data.success_rate}%
            </span>
            <span className="pb-2 text-sm text-slate-400">interview + offer / decided</span>
          </div>
          <ul className="mt-6 space-y-2">
            {data.company_distribution.map((c) => (
              <li key={c.company} className="flex justify-between text-sm text-slate-300">
                <span>{c.company}</span>
                <span className="text-accent">{c.count}</span>
              </li>
            ))}
            {data.company_distribution.length === 0 && (
              <li className="text-sm text-slate-500">No applications yet</li>
            )}
          </ul>
        </section>
      </div>
    </div>
  );
}
