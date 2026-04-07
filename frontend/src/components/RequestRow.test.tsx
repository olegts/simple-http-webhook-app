import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { RequestRow } from "./RequestRow";
import type { WebhookRequest } from "../types/api";

const baseRequest: WebhookRequest = {
  id: "r1",
  received_at: "2024-01-15T10:30:45Z",
  method: "POST",
  headers: { "content-type": "application/json", "x-custom": "value" },
  body: '{"hello":"world"}',
  content_type: "application/json",
  body_json: { hello: "world" },
};

describe("RequestRow", () => {
  it("shows HTTP method badge", () => {
    render(<RequestRow request={baseRequest} />);
    expect(screen.getByText("POST")).toBeInTheDocument();
  });

  it("shows content-type when present", () => {
    render(<RequestRow request={baseRequest} />);
    expect(screen.getByText("application/json")).toBeInTheDocument();
  });

  it("hides content-type when null", () => {
    render(<RequestRow request={{ ...baseRequest, content_type: null }} />);
    // "application/json" should not appear in the summary bar
    // (it may appear in expanded headers — check summary only)
    expect(
      screen.queryByRole("button", { name: /application\/json/i }),
    ).not.toBeInTheDocument();
  });

  it("collapses detail section by default", () => {
    render(<RequestRow request={baseRequest} />);
    expect(screen.queryByText("Headers")).not.toBeInTheDocument();
  });

  it("expands detail on click to show headers", async () => {
    render(<RequestRow request={baseRequest} />);
    await userEvent.click(screen.getByRole("button"));
    expect(screen.getByText("Headers")).toBeInTheDocument();
    expect(screen.getByText("content-type")).toBeInTheDocument();
    expect(screen.getByText("x-custom")).toBeInTheDocument();
  });

  it("sets aria-expanded to true when expanded", async () => {
    render(<RequestRow request={baseRequest} />);
    const button = screen.getByRole("button");
    expect(button).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(button);
    expect(button).toHaveAttribute("aria-expanded", "true");
  });

  it("collapses again on second click", async () => {
    render(<RequestRow request={baseRequest} />);
    const button = screen.getByRole("button");
    await userEvent.click(button);
    await userEvent.click(button);
    expect(screen.queryByText("Headers")).not.toBeInTheDocument();
    expect(button).toHaveAttribute("aria-expanded", "false");
  });

  it("shows pretty-printed JSON body when body_json is available", async () => {
    render(<RequestRow request={baseRequest} />);
    await userEvent.click(screen.getByRole("button"));
    expect(screen.getByText(/"hello"/)).toBeInTheDocument();
  });

  it("shows raw body string when body_json is null", async () => {
    const req = { ...baseRequest, body_json: null, body: "raw body text" };
    render(<RequestRow request={req} />);
    await userEvent.click(screen.getByRole("button"));
    expect(screen.getByText("raw body text")).toBeInTheDocument();
  });

  it("hides body section when body is empty and body_json is null", async () => {
    const req = { ...baseRequest, body: "", body_json: null };
    render(<RequestRow request={req} />);
    await userEvent.click(screen.getByRole("button"));
    expect(screen.queryByText("Body")).not.toBeInTheDocument();
  });
});
