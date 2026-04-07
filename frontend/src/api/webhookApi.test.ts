import { describe, it, expect, vi, beforeEach } from "vitest";
import * as api from "./webhookApi";

const mockFetch = vi.fn();
vi.stubGlobal("fetch", mockFetch);

const session = {
  id: "abc",
  url: "http://localhost:8000/api/v1/sessions/abc/requests",
  created_at: "2024-01-01T00:00:00Z",
  request_count: 0,
};

const requests = [
  {
    id: "r1",
    received_at: "2024-01-01T00:00:00Z",
    method: "POST",
    headers: {},
    body: "",
    content_type: null,
    body_json: null,
  },
];

beforeEach(() => mockFetch.mockReset());

describe("createSession", () => {
  it("POSTs to /sessions and returns session", async () => {
    mockFetch.mockResolvedValueOnce({ ok: true, json: async () => session });
    const result = await api.createSession();
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/sessions"),
      { method: "POST" },
    );
    expect(result).toEqual(session);
  });

  it("throws on non-ok response", async () => {
    mockFetch.mockResolvedValueOnce({ ok: false, status: 500 });
    await expect(api.createSession()).rejects.toThrow("500");
  });
});

describe("getSession", () => {
  it("GETs /sessions/:id and returns session", async () => {
    mockFetch.mockResolvedValueOnce({ ok: true, json: async () => session });
    const result = await api.getSession("abc");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/sessions/abc"),
    );
    expect(result).toEqual(session);
  });

  it("throws on 404", async () => {
    mockFetch.mockResolvedValueOnce({ ok: false, status: 404 });
    await expect(api.getSession("missing")).rejects.toThrow("404");
  });
});

describe("getRequests", () => {
  it("GETs /sessions/:id/requests and returns list", async () => {
    mockFetch.mockResolvedValueOnce({ ok: true, json: async () => requests });
    const result = await api.getRequests("abc");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/sessions/abc/requests"),
      expect.objectContaining({}),
    );
    expect(result).toEqual(requests);
  });

  it("passes AbortSignal to fetch", async () => {
    const signal = new AbortController().signal;
    mockFetch.mockResolvedValueOnce({ ok: true, json: async () => [] });
    await api.getRequests("abc", signal);
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/sessions/abc/requests"),
      expect.objectContaining({ signal }),
    );
  });

  it("throws on non-ok response", async () => {
    mockFetch.mockResolvedValueOnce({ ok: false, status: 500 });
    await expect(api.getRequests("abc")).rejects.toThrow("500");
  });
});

describe("clearRequests", () => {
  it("DELETEs /sessions/:id/requests", async () => {
    mockFetch.mockResolvedValueOnce({ ok: true });
    await api.clearRequests("abc");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/sessions/abc/requests"),
      expect.objectContaining({ method: "DELETE" }),
    );
  });

  it("throws on non-ok response", async () => {
    mockFetch.mockResolvedValueOnce({ ok: false, status: 500 });
    await expect(api.clearRequests("abc")).rejects.toThrow("500");
  });
});

describe("deleteSession", () => {
  it("DELETEs /sessions/:id", async () => {
    mockFetch.mockResolvedValueOnce({ ok: true });
    await api.deleteSession("abc");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/sessions/abc"),
      expect.objectContaining({ method: "DELETE" }),
    );
  });

  it("throws on non-ok response", async () => {
    mockFetch.mockResolvedValueOnce({ ok: false, status: 404 });
    await expect(api.deleteSession("abc")).rejects.toThrow("404");
  });
});

describe("sendTestRequest", () => {
  it("POSTs to the relative pathname with body and content-type", async () => {
    mockFetch.mockResolvedValueOnce({ ok: true, status: 200, statusText: "OK" });
    const result = await api.sendTestRequest(
      "http://localhost:8000/api/v1/sessions/abc/requests",
      "application/json",
      '{"x":1}',
    );
    expect(mockFetch).toHaveBeenCalledWith(
      "/api/v1/sessions/abc/requests",
      expect.objectContaining({
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: '{"x":1}',
      }),
    );
    expect(result).toEqual({ status: 200, statusText: "OK" });
  });

  it("omits Content-Type header when contentType is empty string", async () => {
    mockFetch.mockResolvedValueOnce({ ok: true, status: 200, statusText: "OK" });
    await api.sendTestRequest(
      "http://localhost:8000/api/v1/sessions/abc/requests",
      "",
      "body",
    );
    expect(mockFetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({ headers: {} }),
    );
  });

  it("sends undefined body when body is empty string", async () => {
    mockFetch.mockResolvedValueOnce({ ok: true, status: 200, statusText: "OK" });
    await api.sendTestRequest(
      "http://localhost:8000/api/v1/sessions/abc/requests",
      "application/json",
      "",
    );
    expect(mockFetch).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({ body: undefined }),
    );
  });
});
