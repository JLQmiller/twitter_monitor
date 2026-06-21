import type {
  Account,
  EventItem,
  Post,
  Report,
  Settings,
  StatusResponse,
  ApiErrorBody
} from "./types";
import { ApiError } from "./types";

export function resetApiClientForTests() {
  // Kept for tests that reset module-level API state; there is no auth state.
}

async function parseResponse<T>(response: Response): Promise<T> {
  const text = await response.text();
  const data = text ? JSON.parse(text) : {};
  if (!response.ok) {
    const body = data as ApiErrorBody;
    throw new ApiError(body.detail || response.statusText || "Request failed", response.status, body.code);
  }
  return data as T;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  const method = (init.method || "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD") {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(path, {
    ...init,
    headers
  });
  return parseResponse<T>(response);
}

export type AccountInput = {
  handle: string;
  enabled: boolean;
  interval_minutes: number;
  max_posts_per_run: number;
  tags: string[];
  priority: string;
};

export const api = {
  status(): Promise<StatusResponse> {
    return request<StatusResponse>("/api/status");
  },

  accounts(): Promise<Account[]> {
    return request<Account[]>("/api/accounts");
  },

  createAccount(input: AccountInput): Promise<{ ok: boolean; account: Account }> {
    return request<{ ok: boolean; account: Account }>("/api/accounts", {
      method: "POST",
      body: JSON.stringify(input)
    });
  },

  updateAccount(handle: string, patch: Partial<AccountInput>): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>(`/api/accounts/${encodeURIComponent(handle)}`, {
      method: "PUT",
      body: JSON.stringify(patch)
    });
  },

  pauseAccount(handle: string): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>(`/api/accounts/${encodeURIComponent(handle)}/pause`, {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  resumeAccount(handle: string): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>(`/api/accounts/${encodeURIComponent(handle)}/resume`, {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  deleteAccount(handle: string): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>(`/api/accounts/${encodeURIComponent(handle)}`, {
      method: "DELETE",
      body: JSON.stringify({})
    });
  },

  fetchNow(handle: string): Promise<{ status: string; posts: number; error_message?: string | null }> {
    return request(`/api/accounts/${encodeURIComponent(handle)}/fetch-now`, {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  settings(): Promise<Settings> {
    return request<Settings>("/api/settings");
  },

  updateSettings(settings: Settings): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>("/api/settings", {
      method: "PUT",
      body: JSON.stringify(settings)
    });
  },

  pauseSystem(): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>("/api/system/pause", {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  resumeSystem(): Promise<{ ok: boolean }> {
    return request<{ ok: boolean }>("/api/system/resume", {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  posts(params: { q?: string; handle?: string }): Promise<Post[]> {
    const query = new URLSearchParams();
    if (params.q) query.set("q", params.q);
    if (params.handle) query.set("handle", params.handle);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return request<Post[]>(`/api/posts${suffix}`);
  },

  reports(): Promise<Report[]> {
    return request<Report[]>("/api/reports");
  },

  report(id: string): Promise<Report> {
    return request<Report>(`/api/reports/${encodeURIComponent(id)}`);
  },

  generateDailyBrief(): Promise<Report> {
    return request<Report>("/api/analysis/daily", {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  checkLogin(): Promise<{ status: string; message?: string | null }> {
    return request("/api/browser/check-login", {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  openLoginBrowser(): Promise<{ status: string; message: string }> {
    return request("/api/browser/open-login", {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  backupDb(): Promise<{ ok: boolean; path: string }> {
    return request("/api/db/backup", {
      method: "POST",
      body: JSON.stringify({})
    });
  },

  events(): Promise<EventItem[]> {
    return request<EventItem[]>("/api/events");
  }
};
