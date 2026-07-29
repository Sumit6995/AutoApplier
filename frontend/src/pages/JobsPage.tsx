import { useEffect, useState } from "react";
import { applyApi, jobsApi } from "../services/api";
import type { ApplyResponse, Job, MatchResult } from "../types";

const SOURCES = ["naukri", "linkedin", "indeed", "hirect", "foundit", "wellfound"];

export function JobsPage() {
  const [keywords, setKeywords] = useState("python fastapi");
  const [location, setLocation] = useState("Bengaluru");
  const [workMode, setWorkMode] = useState("any");
  const [sources, setSources] = useState<string[]>([...SOURCES]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [busy, setBusy] = useState(false);
  const [match, setMatch] = useState<MatchResult | null>(null);
  const [applyState, setApplyState] = useState<ApplyResponse | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    jobsApi.list().then((d) => setJobs(d.items)).catch(() => undefined);
  }, []);

  const toggleSource = (s: string) => {
    setSources((prev) => (prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]));
  };

  const search = async () => {
    setBusy(true);
    setMessage("");
    try {
      const results = await jobsApi.search({
        keywords,
        location,
        work_mode: workMode === "any" ? undefined : workMode,
        sources,
      });
      setJobs(results);
      setMessage(`Found ${results.length} listings (ToS-safe adapters).`);
    } catch {
      setMessage("Search failed");
    } finally {
      setBusy(false);
    }
  };

  const runMatch = async (jobId: string) => {
    try {
      const result = await jobsApi.match(jobId);
      setMatch(result);
    } catch {
      setMessage("Match failed — upload a resume first");
    }
  };

  const genMaterials = async (jobId: string) => {
    try {
      await applyApi.coverLetter(jobId);
      setMessage("Cover letter generated");
    } catch {
      setMessage("Cover letter generation failed");
    }
  };

  const prepareApply = async (jobId: string) => {
    try {
      const resp = await applyApi.apply(jobId, false);
      setApplyState(resp);
      setMessage(resp.message);
    } catch {
      setMessage("Apply prep failed");
    }
  };

  const confirmApplyForJob = async (jobId: string) => {
    if (!applyState) return;
    if (!window.confirm("Confirm final submit? CAPTCHA will never be bypassed.")) return;
    try {
      const resp = await applyApi.apply(jobId, true, applyState.application_id);
      setApplyState(resp);
      setMessage(resp.message);
    } catch {
      setMessage("Confirm submit failed");
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-3xl font-semibold">Job Search</h1>
        <p className="mt-1 text-sm text-slate-400">
          Multi-portal search with AI match. Apply assistant stops before submit.
        </p>
      </header>

      <div className="rounded-2xl border border-white/5 bg-ink-900/70 p-5">
        <div className="grid gap-3 md:grid-cols-3">
          <input
            className="rounded-lg border border-white/10 bg-ink-950 px-3 py-2 text-sm"
            value={keywords}
            onChange={(e) => setKeywords(e.target.value)}
            placeholder="Keywords"
          />
          <input
            className="rounded-lg border border-white/10 bg-ink-950 px-3 py-2 text-sm"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="Location"
          />
          <select
            className="rounded-lg border border-white/10 bg-ink-950 px-3 py-2 text-sm"
            value={workMode}
            onChange={(e) => setWorkMode(e.target.value)}
          >
            <option value="any">Any mode</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">Work from office</option>
          </select>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {SOURCES.map((s) => (
            <button
              key={s}
              onClick={() => toggleSource(s)}
              className={`rounded-lg px-3 py-1 text-xs capitalize ${
                sources.includes(s) ? "bg-accent/20 text-accent" : "bg-white/5 text-slate-400"
              }`}
            >
              {s}
            </button>
          ))}
        </div>
        <button
          onClick={search}
          disabled={busy}
          className="mt-4 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-ink-950 disabled:opacity-60"
        >
          {busy ? "Searching…" : "Search jobs"}
        </button>
        {message && <p className="mt-3 text-sm text-slate-300">{message}</p>}
      </div>

      {match && (
        <div className="rounded-2xl border border-accent/30 bg-accent/5 p-4 text-sm">
          <div className="font-display text-lg text-accent">Match {match.match_score}%</div>
          <p className="mt-1">{match.recommendation}</p>
          <p className="mt-2 text-slate-400">Missing: {match.missing_skills.join(", ") || "none"}</p>
        </div>
      )}

      {applyState?.requires_confirmation && (
        <div className="rounded-2xl border border-warn/40 bg-warn/10 p-4">
          <div className="flex items-center gap-2 font-display text-warn">
            <span className="material-icons-outlined">warning</span>
            Confirmation required
          </div>
          <p className="mt-2 text-sm text-slate-300">{applyState.message}</p>
          <ul className="mt-2 list-disc pl-5 text-xs text-slate-400">
            {((applyState.apply_session?.notes as string[]) || []).map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
          <button
            onClick={() => {
              const jid =
                (applyState.apply_session?.job_id as string) ||
                jobs[0]?.id;
              if (jid) confirmApplyForJob(jid);
            }}
            className="mt-3 rounded-lg bg-warn px-4 py-2 text-sm font-semibold text-ink-950"
          >
            Confirm & Submit
          </button>
        </div>
      )}

      <div className="space-y-3">
        {jobs.map((job) => (
          <article
            key={job.id}
            className="rounded-2xl border border-white/5 bg-ink-900/60 p-4"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h3 className="font-display text-lg">{job.title}</h3>
                <p className="text-sm text-slate-400">
                  {job.company} · {job.location || "—"} · {job.work_mode || "—"}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {job.source_name} · {job.salary_raw || "Salary N/A"} ·{" "}
                  {job.experience_raw || "Exp N/A"}
                  {job.match_score != null && ` · Score ${job.match_score}`}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => runMatch(job.id)}
                  className="rounded-lg bg-white/5 px-3 py-1.5 text-xs hover:bg-white/10"
                >
                  Match
                </button>
                <button
                  onClick={() => genMaterials(job.id)}
                  className="rounded-lg bg-white/5 px-3 py-1.5 text-xs hover:bg-white/10"
                >
                  Cover letter
                </button>
                <button
                  onClick={() => prepareApply(job.id)}
                  className="rounded-lg bg-accent/20 px-3 py-1.5 text-xs text-accent"
                >
                  Prepare apply
                </button>
                {applyState?.requires_confirmation &&
                  applyState.application_id && (
                    <button
                      onClick={() => confirmApplyForJob(job.id)}
                      className="rounded-lg bg-warn/20 px-3 py-1.5 text-xs text-warn"
                    >
                      Confirm submit
                    </button>
                  )}
              </div>
            </div>
            {job.description && (
              <p className="mt-3 line-clamp-3 text-sm text-slate-400">{job.description}</p>
            )}
          </article>
        ))}
        {jobs.length === 0 && (
          <p className="text-sm text-slate-500">No jobs yet — run a search.</p>
        )}
      </div>
    </div>
  );
}
