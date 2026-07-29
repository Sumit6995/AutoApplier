import { useEffect, useState } from "react";
import { resumeApi } from "../services/api";

export function ResumesPage() {
  const [resumes, setResumes] = useState<any[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState("");

  const load = () => resumeApi.list().then(setResumes).catch(() => undefined);

  useEffect(() => {
    load();
  }, []);

  const upload = async () => {
    if (!file) return;
    try {
      await resumeApi.upload(file);
      setMsg("Uploaded");
      setFile(null);
      load();
    } catch {
      setMsg("Upload failed");
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-3xl font-semibold">Resume Manager</h1>
        <p className="mt-1 text-sm text-slate-400">
          Upload versions, optimize with AI, generate JD-specific PDFs.
        </p>
      </header>

      <div className="rounded-2xl border border-white/5 bg-ink-900/70 p-5">
        <input
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          className="text-sm"
        />
        <button
          onClick={upload}
          className="ml-3 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-ink-950"
        >
          Upload
        </button>
        {msg && <p className="mt-2 text-sm text-slate-300">{msg}</p>}
      </div>

      <div className="space-y-3">
        {resumes.map((r) => (
          <div
            key={r.id}
            className="flex items-center justify-between rounded-xl border border-white/5 bg-ink-900/50 px-4 py-3"
          >
            <div>
              <div className="font-medium">{r.title}</div>
              <div className="text-xs text-slate-500">
                {r.file_name} {r.is_primary && "· Primary"}{" "}
                {r.is_ai_generated && "· AI"}
              </div>
            </div>
            {r.file_path && (
              <a
                className="text-xs text-accent"
                href={`/api/resume/${r.id}/download`}
                target="_blank"
                rel="noreferrer"
              >
                Download PDF
              </a>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
