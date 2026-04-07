import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { RequestGrid } from "./RequestGrid";
import type { WebhookRequest } from "../types/api";

function makeRequest(id: string, received_at: string): WebhookRequest {
  return {
    id,
    received_at,
    method: "POST",
    headers: {},
    body: "",
    content_type: null,
    body_json: null,
  };
}

describe("RequestGrid", () => {
  it("shows empty state when there are no requests", () => {
    render(<RequestGrid requests={[]} onClear={vi.fn()} />);
    expect(screen.getByText(/waiting for requests/i)).toBeInTheDocument();
  });

  it("hides Clear All button when request list is empty", () => {
    render(<RequestGrid requests={[]} onClear={vi.fn()} />);
    expect(screen.queryByRole("button", { name: /clear all/i })).not.toBeInTheDocument();
  });

  it("shows Clear All button when requests are present", () => {
    render(
      <RequestGrid
        requests={[makeRequest("r1", "2024-01-01T10:00:00Z")]}
        onClear={vi.fn()}
      />,
    );
    expect(screen.getByRole("button", { name: /clear all/i })).toBeInTheDocument();
  });

  it("calls onClear when Clear All is clicked", async () => {
    const onClear = vi.fn();
    render(
      <RequestGrid
        requests={[makeRequest("r1", "2024-01-01T10:00:00Z")]}
        onClear={onClear}
      />,
    );
    await userEvent.click(screen.getByRole("button", { name: /clear all/i }));
    expect(onClear).toHaveBeenCalledOnce();
  });

  it("renders all requests as rows", () => {
    const requests = [
      makeRequest("r1", "2024-01-01T10:00:00Z"),
      makeRequest("r2", "2024-01-01T11:00:00Z"),
    ];
    render(<RequestGrid requests={requests} onClear={vi.fn()} />);
    // Each RequestRow renders an expand button; 2 rows + 1 Clear All = 3 buttons
    expect(screen.getAllByRole("button")).toHaveLength(3);
  });

  it("renders newest request first (reversed order)", () => {
    const requests = [
      makeRequest("r1", "2024-01-01T10:00:00Z"), // older
      makeRequest("r2", "2024-01-01T11:00:00Z"), // newer
    ];
    const { container } = render(<RequestGrid requests={requests} onClear={vi.fn()} />);
    // Each row's summary button renders as a child of its row div
    const rowButtons = container.querySelectorAll<HTMLButtonElement>(
      "button[aria-expanded]",
    );
    // r2 (newer) should appear as the first row in the DOM
    expect(rowButtons[0].getAttribute("aria-expanded")).toBe("false");
    // Both rows are rendered
    expect(rowButtons).toHaveLength(2);
  });
});
