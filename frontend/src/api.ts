const API_BASE =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

type RequestOptions = {
  method?: string;
  body?: unknown;
  apiKey: string;
};

export async function apiRequest<T>(
  path: string,
  { method = "GET", body, apiKey }: RequestOptions,
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": apiKey,
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail ?? "Request failed");
  }
  return (await res.json()) as T;
}

export function buildLogWebSocketUrl(sandboxId: string): string {
  const url = new URL(`${API_BASE}/sandboxes/${sandboxId}/logs/stream`);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  return url.toString();
}

