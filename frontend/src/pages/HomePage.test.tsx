import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { HomePage } from "./HomePage";
import * as api from "../api/webhookApi";

vi.mock("../api/webhookApi");

const mockNavigate = vi.fn();
vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>(
    "react-router-dom",
  );
  return { ...actual, useNavigate: () => mockNavigate };
});

beforeEach(() => {
  vi.resetAllMocks();
  mockNavigate.mockReset();
});

function renderHomePage() {
  return render(
    <MemoryRouter>
      <HomePage />
    </MemoryRouter>,
  );
}

describe("HomePage", () => {
  it("renders title and Create button", () => {
    renderHomePage();
    expect(screen.getByText("Webhook Inspector")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /create new session/i }),
    ).toBeInTheDocument();
  });

  it("navigates to session page on successful create", async () => {
    vi.mocked(api.createSession).mockResolvedValueOnce({
      id: "abc",
      url: "http://localhost:8000/api/v1/sessions/abc/requests",
      created_at: "2024-01-01T00:00:00Z",
      request_count: 0,
    });
    renderHomePage();

    await userEvent.click(
      screen.getByRole("button", { name: /create new session/i }),
    );

    expect(mockNavigate).toHaveBeenCalledWith("/abc");
  });

  it("shows error message when create fails", async () => {
    vi.mocked(api.createSession).mockRejectedValueOnce(new Error("network"));
    renderHomePage();

    await userEvent.click(
      screen.getByRole("button", { name: /create new session/i }),
    );

    expect(await screen.findByText(/failed to create session/i)).toBeInTheDocument();
  });

  it("disables button and shows loading text while request is in-flight", async () => {
    let resolveCreate!: (val: (typeof api.createSession) extends () => Promise<infer T> ? T : never) => void;
    vi.mocked(api.createSession).mockImplementationOnce(
      () => new Promise((r) => { resolveCreate = r; }),
    );
    renderHomePage();

    const button = screen.getByRole("button", { name: /create new session/i });
    await userEvent.click(button);

    expect(button).toBeDisabled();
    expect(screen.getByRole("button", { name: /creating/i })).toBeInTheDocument();

    // Resolve to flush the pending state update before the test ends
    await act(async () => {
      resolveCreate({
        id: "abc",
        url: "http://localhost:8000/api/v1/sessions/abc/requests",
        created_at: "2024-01-01T00:00:00Z",
        request_count: 0,
      });
    });
  });

  it("does not navigate when create fails", async () => {
    vi.mocked(api.createSession).mockRejectedValueOnce(new Error("err"));
    renderHomePage();

    await userEvent.click(
      screen.getByRole("button", { name: /create new session/i }),
    );

    await screen.findByText(/failed to create session/i);
    expect(mockNavigate).not.toHaveBeenCalled();
  });
});
