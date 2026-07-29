import axios from "axios";
import type {
  ApplyResponse,
  DashboardData,
  Job,
  MatchResult,
  TokenResponse,
  User,
} from "../types";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  login: async (email: string, password: string) => {
    const { data } = await api.post<TokenResponse>("/login", { email, password });
    return data;
  },
  register: async (full_name: string, email: string, password: string) => {
    const { data } = await api.post("/auth/register", { full_name, email, password });
    return data;
  },
  me: async () => {
    const { data } = await api.get<User>("/auth/me");
    return data;
  },
  updateProfile: async (payload: Partial<User>) => {
    const { data } = await api.patch<User>("/auth/me", payload);
    return data;
  },
};

export const jobsApi = {
  list: async (params?: Record<string, string | number>) => {
    const { data } = await api.get<{ items: Job[]; total: number }>("/jobs", { params });
    return data;
  },
  search: async (payload: {
    keywords: string;
    location?: string;
    work_mode?: string;
    sources?: string[];
  }) => {
    const { data } = await api.post<Job[]>("/jobs/search", payload);
    return data;
  },
  match: async (job_id: string) => {
    const { data } = await api.post<MatchResult>("/jobs/match", { job_id });
    return data;
  },
};

export const resumeApi = {
  upload: async (file: File, title?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (title) form.append("title", title);
    form.append("set_primary", "true");
    const { data } = await api.post("/resume/upload", form);
    return data;
  },
  generate: async (job_id: string) => {
    const { data } = await api.post("/resume/generate", { job_id });
    return data;
  },
  list: async () => {
    const { data } = await api.get("/resume");
    return data;
  },
};

export const applyApi = {
  coverLetter: async (job_id: string) => {
    const { data } = await api.post("/cover-letter", { job_id });
    return data;
  },
  apply: async (job_id: string, confirm_submit = false, application_id?: string) => {
    const { data } = await api.post<ApplyResponse>("/apply", {
      job_id,
      confirm_submit,
      application_id,
    });
    return data;
  },
  dashboard: async () => {
    const { data } = await api.get<DashboardData>("/dashboard");
    return data;
  },
  applications: async () => {
    const { data } = await api.get("/applications");
    return data;
  },
  runAgent: async (keywords: string, location?: string) => {
    const { data } = await api.post("/agent/run", null, {
      params: { keywords, location },
    });
    return data;
  },
  exportExcel: async () => {
    const { data } = await api.get("/applications/export", { responseType: "blob" });
    return data as Blob;
  },
};

export default api;
