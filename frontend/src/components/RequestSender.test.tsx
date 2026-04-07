import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { RequestSender } from "./RequestSender";
import * as api from "../api/webhookApi";

vi.mock("../api/webhookApi");

const WEBHOOK_URL = "http://localhost:8000/api/v1/sessions/abc/requests";

beforeEach(() => vi.resetAllMocks());

describe("RequestSender", () => {
  it("renders content-type input and body textarea", () => {
    render(<RequestSender webhookUrl={WEBHOOK_URL} />);
    expect(screen.getByPlaceholderText("Content-Type")).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/request body/i)).toBeInTheDocument();
  });

  it("pre-fills content-type with application/json", () => {
    render(<RequestSender webhookUrl={WEBHOOK_URL} />);
    expect(screen.getByPlaceholderText("Content-Type")).toHaveValue(
      "application/json",
    );
  });

  it("sends request with default values and shows status", async () => {
    vi.mocked(api.sendTestRequest).mockResolvedValueOnce({
      status: 200,
      statusText: "OK",
    });
    render(<RequestSender webhookUrl={WEBHOOK_URL} />);

    await userEvent.click(screen.getByRole("button", { name: /^send$/i }));

    expect(api.sendTestRequest).toHaveBeenCalledWith(
      WEBHOOK_URL,
      "application/json",
      '{"test": 1}',
    );
    expect(await screen.findByText(/sent — 200 ok/i)).toBeInTheDocument();
  });

  it("shows error message on network failure", async () => {
    vi.mocked(api.sendTestRequest).mockRejectedValueOnce(new Error("network"));
    render(<RequestSender webhookUrl={WEBHOOK_URL} />);

    await userEvent.click(screen.getByRole("button", { name: /^send$/i }));

    expect(await screen.findByText(/failed to send/i)).toBeInTheDocument();
  });

  it("disables Send button while request is in-flight", async () => {
    let resolveRequest!: (val: { status: number; statusText: string }) => void;
    vi.mocked(api.sendTestRequest).mockImplementationOnce(
      () => new Promise((r) => { resolveRequest = r; }),
    );

    render(<RequestSender webhookUrl={WEBHOOK_URL} />);
    const button = screen.getByRole("button", { name: /^send$/i });

    await userEvent.click(button);
    expect(button).toBeDisabled();
    expect(screen.getByRole("button", { name: /sending/i })).toBeInTheDocument();

    // Resolve to flush the pending state update before the test ends
    await act(async () => {
      resolveRequest({ status: 200, statusText: "OK" });
    });
  });

  it("sends the edited content-type", async () => {
    vi.mocked(api.sendTestRequest).mockResolvedValueOnce({
      status: 200,
      statusText: "OK",
    });
    render(<RequestSender webhookUrl={WEBHOOK_URL} />);

    const input = screen.getByPlaceholderText("Content-Type");
    await userEvent.clear(input);
    await userEvent.type(input, "text/plain");
    await userEvent.click(screen.getByRole("button", { name: /^send$/i }));

    expect(api.sendTestRequest).toHaveBeenCalledWith(
      WEBHOOK_URL,
      "text/plain",
      expect.any(String),
    );
  });

  it("sends the edited body", async () => {
    vi.mocked(api.sendTestRequest).mockResolvedValueOnce({
      status: 200,
      statusText: "OK",
    });
    render(<RequestSender webhookUrl={WEBHOOK_URL} />);

    const textarea = screen.getByPlaceholderText(/request body/i);
    await userEvent.clear(textarea);
    await userEvent.type(textarea, "hello");
    await userEvent.click(screen.getByRole("button", { name: /^send$/i }));

    expect(api.sendTestRequest).toHaveBeenCalledWith(
      WEBHOOK_URL,
      expect.any(String),
      "hello",
    );
  });
});
