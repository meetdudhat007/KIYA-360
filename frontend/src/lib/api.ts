// Calls to the Django API through this app's /api proxy. Sends the CSRF
// token Django set, and turns a refusal into an ApiError carrying Django's
// own message and, for a form, its per-field errors.

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public fields: Record<string, string[]> = {},
  ) {
    super(message);
  }
}

function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

export async function api<T = unknown>(
  path: string,
  init: { method?: string; body?: unknown } = {},
): Promise<T> {
  const method = init.method ?? "GET";
  const headers: Record<string, string> = { Accept: "application/json" };
  let body: BodyInit | undefined;
  if (init.body instanceof FormData) {
    body = init.body;
  } else if (init.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(init.body);
  }
  if (method !== "GET") {
    if (!csrfToken()) await fetch("/api/auth/csrf", { credentials: "same-origin" });
    headers["X-CSRFToken"] = csrfToken();
  }

  const response = await fetch(`/api/${path}`, { method, headers, body, credentials: "same-origin" });
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const fields: Record<string, string[]> = {};
    for (const [key, value] of Object.entries(data ?? {})) {
      if (Array.isArray(value)) fields[key] = value.map(String);
    }
    const message =
      typeof data?.detail === "string"
        ? data.detail
        : (fields.non_field_errors?.[0] ?? "Something went wrong. Check the highlighted fields.");
    throw new ApiError(response.status, message, fields);
  }
  return data as T;
}

export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] };
