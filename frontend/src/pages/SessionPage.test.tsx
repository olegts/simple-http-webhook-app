import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { SessionPage } from "./SessionPage";
import * as api from "../api/webhookApi";

vi.mock("../api/webhookApi");

// Stub out RequestSender — it's tested in isolation
vi.mock("../components/RequestSender", () => ({
  RequestSender: () => <div data-testid="request-sender" />,
}));

const mockSession = {
  id: "abc",
  url: "http://localhost:8000/api/v1/sessions/abc/requests",
  created_at: "2024-01-01T00:00:00Z",
  request_count: 0,
};

const mockRequests = [
  {
    id: "r1",
    received_at: "2024-01-01T10:00:00Z",
    method: "POST",
    headers: {},
    body: "",
    content_type: null,
    body_json: null,
  },
];

function renderSessionPage(sessionId = "abc") {
  return render(
    <MemoryRouter initialEntries={[`/${sessionId}`]}>
      <Routes>
        <Route path="/" element={<div>Home</div>} />
        <Route path="/:sessionId" element={<SessionPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  // Only fake setInterval/clearInterval; leave setTimeout real so RTL's
  // waitFor and findBy* queries continue to work normally.
  vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
  vi.resetAllMocks();
});

afterEach(() => {
  vi.clearAllTimers();
  vi.useRealTimers();
});

describe("SessionPage", () => {
  it("shows loading state before session resolves", () => {
    vi.mocked(api.getSession).mockReturnValue(new Promise(() => {}));
    vi.mocked(api.getRequests).mockResolvedValue([]);

    renderSessionPage();

    expect(screen.getByText(/loading/i)).toBeInTheDocument();
  });

  it("renders session URL after session loads", async () => {
    vi.mocked(api.getSession).mockResolvedValue(mockSession);
    vi.mocked(api.getRequests).mockResolvedValue([]);

    renderSessionPage();

    expect(await screen.findByText(mockSession.url)).toBeInTheDocument();
  });

  it("redirects to home when session is not found", async () => {
    vi.mocked(api.getSession).mockRejectedValue(new Error("404"));
    vi.mocked(api.getRequests).mockResolvedValue([]);

    renderSessionPage();

    await waitFor(() =>
      expect(screen.getByText("Home")).toBeInTheDocument(),
    );
  });

  it("shows requests after first poll tick", async () => {
    vi.mocked(api.getSession).mockResolvedValue(mockSession);
    vi.mocked(api.getRequests).mockResolvedValue(mockRequests);

    renderSessionPage();
    await screen.findByText(mockSession.url); // wait for session

    // Advance past the 2s poll interval and flush the resulting async state update
    await act(async () => {
      vi.advanceTimersByTime(2001);
    });

    expect(
      screen.getByRole("button", { name: /clear all/i }),
    ).toBeInTheDocument();
  });

  it("clears requests on successful clear", async () => {
    vi.mocked(api.getSession).mockResolvedValue(mockSession);
    vi.mocked(api.getRequests).mockResolvedValue(mockRequests);
    vi.mocked(api.clearRequests).mockResolvedValue(undefined);

    renderSessionPage();
    await screen.findByText(mockSession.url);

    await act(async () => {
      vi.advanceTimersByTime(2001);
    });

    await userEvent.click(screen.getByRole("button", { name: /clear all/i }));

    await waitFor(() =>
      expect(
        screen.queryByRole("button", { name: /clear all/i }),
      ).not.toBeInTheDocument(),
    );
  });

  it("shows error message when clear fails", async () => {
    vi.mocked(api.getSession).mockResolvedValue(mockSession);
    vi.mocked(api.getRequests).mockResolvedValue(mockRequests);
    vi.mocked(api.clearRequests).mockRejectedValue(new Error("server error"));

    renderSessionPage();
    await screen.findByText(mockSession.url);

    await act(async () => {
      vi.advanceTimersByTime(2001);
    });

    await userEvent.click(screen.getByRole("button", { name: /clear all/i }));

    expect(await screen.findByText(/failed to clear/i)).toBeInTheDocument();
  });

  it("does not clear local state when clear fails", async () => {
    vi.mocked(api.getSession).mockResolvedValue(mockSession);
    vi.mocked(api.getRequests).mockResolvedValue(mockRequests);
    vi.mocked(api.clearRequests).mockRejectedValue(new Error("server error"));

    renderSessionPage();
    await screen.findByText(mockSession.url);

    await act(async () => {
      vi.advanceTimersByTime(2001);
    });

    await userEvent.click(screen.getByRole("button", { name: /clear all/i }));

    await screen.findByText(/failed to clear/i);
    // Clear All button still visible — requests were NOT cleared from local state
    expect(
      screen.getByRole("button", { name: /clear all/i }),
    ).toBeInTheDocument();
  });
});
