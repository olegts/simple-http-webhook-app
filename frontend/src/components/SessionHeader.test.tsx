import { describe, it, expect, vi, afterEach } from "vitest";
import { render, screen, act, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SessionHeader } from "./SessionHeader";

const session = {
  id: "abc",
  url: "http://localhost:8000/api/v1/sessions/abc/requests",
  created_at: "2024-01-01T00:00:00Z",
  request_count: 0,
};

function stubClipboard() {
  const writeText = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", {
    value: { writeText },
    configurable: true,
  });
  return writeText;
}

afterEach(() => vi.restoreAllMocks());

describe("SessionHeader", () => {
  it("displays session URL", () => {
    render(<SessionHeader session={session} requestCount={0} />);
    expect(screen.getByText(session.url)).toBeInTheDocument();
  });

  it("shows request count badge", () => {
    render(<SessionHeader session={session} requestCount={7} />);
    expect(screen.getByText("7 requests")).toBeInTheDocument();
  });

  it("copies URL to clipboard and shows Copied! feedback", async () => {
    const writeText = stubClipboard();
    render(<SessionHeader session={session} requestCount={0} />);

    await userEvent.click(screen.getByRole("button", { name: "Copy URL" }));

    expect(writeText).toHaveBeenCalledWith(session.url);
    expect(screen.getByRole("button", { name: "Copied!" })).toBeInTheDocument();
  });

  it("resets Copied! label back to Copy URL after 2s", async () => {
    // Use fireEvent (not userEvent) to avoid its own timer management conflicting
    // with vi fake timers, then flush microtasks with act so the clipboard
    // promise resolves and setCopied(true) runs before we advance time.
    vi.useFakeTimers();
    stubClipboard();
    render(<SessionHeader session={session} requestCount={0} />);

    fireEvent.click(screen.getByRole("button", { name: "Copy URL" }));
    await act(async () => {}); // flush clipboard.writeText microtask

    expect(screen.getByRole("button", { name: "Copied!" })).toBeInTheDocument();

    await act(async () => { vi.advanceTimersByTime(2000); });

    expect(screen.getByRole("button", { name: "Copy URL" })).toBeInTheDocument();
    vi.useRealTimers();
  });

  it("clears the reset timeout on unmount", async () => {
    vi.useFakeTimers();
    stubClipboard();
    const clearTimeoutSpy = vi.spyOn(globalThis, "clearTimeout");

    const { unmount } = render(<SessionHeader session={session} requestCount={0} />);
    fireEvent.click(screen.getByRole("button", { name: "Copy URL" }));
    await act(async () => {}); // flush microtask so timeoutRef is populated

    unmount();

    expect(clearTimeoutSpy).toHaveBeenCalled();
    vi.useRealTimers();
  });
});
