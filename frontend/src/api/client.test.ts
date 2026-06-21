import { afterEach, describe, expect, it, vi } from "vitest";
import { api, resetApiClientForTests } from "./client";

const originalFetch = globalThis.fetch;

afterEach(() => {
  resetApiClientForTests();
  globalThis.fetch = originalFetch;
  vi.restoreAllMocks();
});

function mockFetch(responses: Array<{ status?: number; body: unknown }>) {
  const fetchMock = vi.fn(async () => {
    const response = responses.shift();
    if (!response) throw new Error("No mock response");
    const status = response.status || 200;
    return {
      ok: status >= 200 && status < 300,
      status,
      statusText: status >= 200 && status < 300 ? "OK" : "Error",
      text: async () => JSON.stringify(response.body)
    };
  });
  globalThis.fetch = fetchMock as unknown as typeof fetch;
  return fetchMock;
}

describe("api client", () => {
  it("sends JSON writes without auth or csrf headers", async () => {
    const fetchMock = mockFetch([{ body: { ok: true } }]);
    await api.pauseSystem();
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/system/pause",
      expect.objectContaining({
        method: "POST",
        headers: expect.any(Headers)
      })
    );
    const call = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    const headers = call[1].headers as Headers;
    expect(headers.get("Content-Type")).toBe("application/json");
    expect(headers.get("X-CSRF-Token")).toBeNull();
    expect(call[1].credentials).toBeUndefined();
  });

  it("throws readable API errors", async () => {
    mockFetch([{ status: 400, body: { detail: "Risk acknowledgement is required", code: "risk_required" } }]);
    await expect(api.resumeSystem()).rejects.toThrow("Risk acknowledgement is required");
  });
});
