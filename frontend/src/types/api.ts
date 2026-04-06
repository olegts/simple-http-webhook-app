// TypeScript interfaces mirroring backend Pydantic models exactly.
// Update here whenever backend models change.

export interface Session {
  id: string;
  url: string;
  created_at: string; // ISO 8601
  request_count: number;
}

export interface WebhookRequest {
  id: string;
  received_at: string; // ISO 8601
  method: string;
  headers: Record<string, string>;
  body: string;
  content_type: string | null;
  // Pre-parsed JSON body when content-type is application/json and body is valid JSON
  body_json: unknown | null;
}
