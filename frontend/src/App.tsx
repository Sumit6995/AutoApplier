import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ApplicationsPage } from "./pages/ApplicationsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { JobsPage } from "./pages/JobsPage";
import { LoginPage } from "./pages/LoginPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ResumesPage } from "./pages/ResumesPage";
import { useAuth } from "./store/auth";

function Private({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8 text-slate-400">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Layout>{children}</Layout>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <Private>
            <DashboardPage />
          </Private>
        }
      />
      <Route
        path="/jobs"
        element={
          <Private>
            <JobsPage />
          </Private>
        }
      />
      <Route
        path="/resumes"
        element={
          <Private>
            <ResumesPage />
          </Private>
        }
      />
      <Route
        path="/applications"
        element={
          <Private>
            <ApplicationsPage />
          </Private>
        }
      />
      <Route
        path="/profile"
        element={
          <Private>
            <ProfilePage />
          </Private>
        }
      />
    </Routes>
  );
}
