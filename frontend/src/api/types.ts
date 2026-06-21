export type Settings = {
  global_enabled: boolean;
  risk_acknowledged: boolean;
  default_interval_minutes: number;
  jitter_percent: number;
  failure_cooldown_minutes: number;
  browser_profile_dir: string;
  browser_timeout_seconds: number;
  daily_brief_enabled: boolean;
  daily_brief_time: string;
  analysis_since_hours: number;
  analysis_max_posts: number;
  llm_provider: string;
  llm_model: string;
  quiet_hours: string;
};

export type AccountState = {
  handle?: string;
  last_fetch_at?: string | null;
  last_success_at?: string | null;
  next_fetch_at?: string | null;
  last_status?: string | null;
  consecutive_failures?: number;
  cooldown_until?: string | null;
};

export type Account = {
  handle: string;
  enabled: boolean;
  interval_minutes: number;
  max_posts_per_run: number;
  tags: string[];
  priority: string;
  state?: AccountState;
};

export type EventItem = {
  id: string;
  level: string;
  source: string;
  message: string;
  payload_json?: string;
  created_at: string;
};

export type StatusResponse = {
  settings: Settings;
  browser: {
    busy: boolean;
    current_task: string | null;
  };
  login_status: string;
  today: {
    runs: number;
    posts_new: number;
  };
  events: EventItem[];
  due_accounts: Account[];
};

export type Post = {
  id: string;
  source: string;
  author_handle: string;
  post_id: string | null;
  url: string | null;
  text: string;
  content_hash: string;
  posted_at: string | null;
  first_seen_at: string;
  last_seen_at: string;
  metrics: Record<string, unknown>;
  raw: Record<string, unknown>;
};

export type Report = {
  id: string;
  analysis_run_id?: string | null;
  report_type: string;
  title: string;
  markdown: string;
  json?: string;
  source_post_ids_json?: string;
  model?: string | null;
  prompt_version?: string | null;
  created_at: string;
};

export type ApiErrorBody = {
  detail?: string;
  code?: string;
};

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}
