export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone?: string;
  experience_years?: number;
  preferred_locations?: string[];
  preferred_job_titles?: string[];
  search_interval_minutes: number;
  auto_search_enabled: boolean;
}

export interface Job {
  id: string;
  title: string;
  company: string;
  location?: string;
  work_mode?: string;
  salary_raw?: string;
  experience_raw?: string;
  description?: string;
  required_skills?: string[];
  apply_url?: string;
  job_url?: string;
  is_easy_apply: boolean;
  match_score?: number;
  source_name?: string;
}

export interface MatchResult {
  job_id: string;
  match_score: number;
  missing_skills: string[];
  pros: string[];
  cons: string[];
  recommendation: string;
}

export interface DashboardData {
  total_jobs: number;
  applied: number;
  rejected: number;
  interview: number;
  offer: number;
  saved: number;
  success_rate: number;
  applications_per_day: { day: string; count: number }[];
  company_distribution: { company: string; count: number }[];
  status_breakdown: { status: string; count: number }[];
}

export interface Application {
  id: string;
  job_id: string;
  status: string;
  match_score?: number;
  recommendation?: string;
  cover_letter?: string;
  applied_at?: string;
}

export interface ApplyResponse {
  application_id: string;
  status: string;
  message: string;
  requires_confirmation: boolean;
  apply_session?: Record<string, unknown>;
}
