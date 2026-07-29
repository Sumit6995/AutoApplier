import { useState } from "react";
import { authApi } from "../services/api";
import { useAuth } from "../store/auth";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    phone: user?.phone || "",
    experience_years: user?.experience_years ?? 0,
    preferred_job_titles: (user?.preferred_job_titles || []).join(", "),
    preferred_locations: (user?.preferred_locations || []).join(", "),
    search_interval_minutes: user?.search_interval_minutes || 30,
    auto_search_enabled: user?.auto_search_enabled || false,
  });
  const [msg, setMsg] = useState("");

  const save = async () => {
    try {
      await authApi.updateProfile({
        full_name: form.full_name,
        phone: form.phone,
        experience_years: Number(form.experience_years),
        preferred_job_titles: form.preferred_job_titles
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        preferred_locations: form.preferred_locations
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        search_interval_minutes: Number(form.search_interval_minutes) as 15 | 30 | 60,
        auto_search_enabled: form.auto_search_enabled,
      } as any);
      await refreshUser();
      setMsg("Profile saved");
    } catch {
      setMsg("Save failed");
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <header>
        <h1 className="font-display text-3xl font-semibold">Profile</h1>
        <p className="mt-1 text-sm text-slate-400">Preferences power scheduled search.</p>
      </header>

      <div className="space-y-3 rounded-2xl border border-white/5 bg-ink-900/70 p-5">
        {(
          [
            ["full_name", "Full name"],
            ["phone", "Phone"],
            ["experience_years", "Experience (years)"],
            ["preferred_job_titles", "Preferred titles (comma-separated)"],
            ["preferred_locations", "Preferred locations (comma-separated)"],
          ] as const
        ).map(([key, label]) => (
          <label key={key} className="block text-sm">
            <span className="text-slate-400">{label}</span>
            <input
              className="mt-1 w-full rounded-lg border border-white/10 bg-ink-950 px-3 py-2"
              value={(form as any)[key]}
              onChange={(e) => setForm({ ...form, [key]: e.target.value })}
            />
          </label>
        ))}

        <label className="block text-sm">
          <span className="text-slate-400">Search interval</span>
          <select
            className="mt-1 w-full rounded-lg border border-white/10 bg-ink-950 px-3 py-2"
            value={form.search_interval_minutes}
            onChange={(e) =>
              setForm({ ...form, search_interval_minutes: Number(e.target.value) })
            }
          >
            <option value={15}>Every 15 minutes</option>
            <option value={30}>Every 30 minutes</option>
            <option value={60}>Every 1 hour</option>
          </select>
        </label>

        <label className="flex items-center gap-2 text-sm text-slate-300">
          <input
            type="checkbox"
            checked={form.auto_search_enabled}
            onChange={(e) => setForm({ ...form, auto_search_enabled: e.target.checked })}
          />
          Enable automatic scheduled search
        </label>

        <button
          onClick={save}
          className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-ink-950"
        >
          Save profile
        </button>
        {msg && <p className="text-sm text-slate-300">{msg}</p>}
      </div>
    </div>
  );
}
