import { NavLink } from "react-router-dom";
import { useAuth } from "../store/auth";

const links = [
  { to: "/", label: "Dashboard", icon: "dashboard" },
  { to: "/jobs", label: "Jobs", icon: "work" },
  { to: "/resumes", label: "Resumes", icon: "description" },
  { to: "/applications", label: "Applications", icon: "send" },
  { to: "/profile", label: "Profile", icon: "person" },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[240px_1fr]">
      <aside className="border-b border-white/5 bg-ink-900/80 backdrop-blur lg:border-b-0 lg:border-r">
        <div className="px-5 py-6">
          <div className="font-display text-xl font-semibold tracking-tight text-accent">
            Job Agent
          </div>
          <p className="mt-1 text-xs text-slate-400">AI apply assistant</p>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-4 lg:flex-col">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              end={l.to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-lg px-3 py-2 text-sm transition ${
                  isActive
                    ? "bg-accent/15 text-accent"
                    : "text-slate-300 hover:bg-white/5 hover:text-white"
                }`
              }
            >
              <span className="material-icons-outlined">{l.icon}</span>
              {l.label}
            </NavLink>
          ))}
        </nav>
        <div className="hidden border-t border-white/5 px-5 py-4 lg:block">
          <div className="truncate text-sm text-slate-200">{user?.full_name}</div>
          <div className="truncate text-xs text-slate-500">{user?.email}</div>
          <button
            onClick={logout}
            className="mt-3 text-xs text-slate-400 hover:text-accent"
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="px-4 py-6 sm:px-8">{children}</main>
    </div>
  );
}
