import { useState } from "react";
import { useAuth } from "../store/auth";

export function LoginPage() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (mode === "login") await login(email, password);
      else await register(name, email, password);
    } catch (err: unknown) {
      setError("Authentication failed. Check credentials.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl border border-white/10 bg-ink-900/80 p-8 shadow-glow">
        <h1 className="font-display text-3xl font-semibold text-accent">Job Agent</h1>
        <p className="mt-2 text-sm text-slate-400">
          Search, match, tailor, and apply — with confirmation before every submit.
        </p>
        <form onSubmit={submit} className="mt-8 space-y-4">
          {mode === "register" && (
            <input
              className="w-full rounded-lg border border-white/10 bg-ink-950 px-3 py-2 text-sm outline-none focus:border-accent"
              placeholder="Full name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          )}
          <input
            className="w-full rounded-lg border border-white/10 bg-ink-950 px-3 py-2 text-sm outline-none focus:border-accent"
            placeholder="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <input
            className="w-full rounded-lg border border-white/10 bg-ink-950 px-3 py-2 text-sm outline-none focus:border-accent"
            placeholder="Password (min 8)"
            type="password"
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          {error && <p className="text-sm text-danger">{error}</p>}
          <button
            disabled={busy}
            className="w-full rounded-lg bg-accent px-4 py-2.5 text-sm font-semibold text-ink-950 transition hover:bg-accent/90 disabled:opacity-60"
          >
            {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>
        <button
          className="mt-4 text-xs text-slate-400 hover:text-accent"
          onClick={() => setMode(mode === "login" ? "register" : "login")}
        >
          {mode === "login" ? "Need an account? Register" : "Have an account? Sign in"}
        </button>
      </div>
    </div>
  );
}
