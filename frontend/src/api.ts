/**
 * Backend bilan aloqa (ARCHITECTURE: sessiya cookie + CSRF).
 * Xavfli metodlar `X-CSRFToken` sarlavhasi bilan ketadi; token `/api/auth/csrf` o'rnatgan cookie'dan olinadi.
 */
import type { components, paths } from "./api/schema";

export type { components, paths };
export type ApiSchema<K extends keyof components["schemas"]> = components["schemas"][K];

export type ApiResult<T> =
  | { ok: true; status: number; data: T; networkError?: false }
  | { ok: false; status: number; data: unknown; networkError?: boolean };

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

/**
 * #595 (AUTH-02): server sessiyani tanimadi (401/403 `not_authenticated`, backend AUTH-10 #574).
 * `window` hodisasi — App kirgan foydalanuvchini login'ga `?next=` bilan yuboradi. Mehmonning
 * o'z so'rovlari (masalan, `/api/auth/me`) ham shu kodni oladi — App ularni e'tiborsiz qoldiradi.
 */
export const SESSION_EXPIRED = "mlab:session-expired";

function isNotAuthenticated(status: number, data: unknown): boolean {
  return (
    (status === 401 || status === 403) &&
    typeof data === "object" &&
    data !== null &&
    (data as { code?: unknown }).code === "not_authenticated"
  );
}

function readCookie(name: string): string | null {
  for (const part of document.cookie.split("; ")) {
    const [key, ...rest] = part.split("=");
    if (key === name) {
      try {
        return decodeURIComponent(rest.join("="));
      } catch {
        return null;
      }
    }
  }
  return null;
}

async function ensureCsrf(): Promise<string> {
  const existing = readCookie("csrftoken");
  if (existing) return existing;
  await fetch("/api/auth/csrf", { credentials: "same-origin" });
  return readCookie("csrftoken") ?? "";
}

export async function api<T = unknown>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<ApiResult<T>> {
  const method = options.method ?? "GET";
  const headers: Record<string, string> = { Accept: "application/json" };
  try {
    if (!SAFE_METHODS.has(method)) {
      headers["X-CSRFToken"] = await ensureCsrf();
    }
    const init: RequestInit = { method, headers, credentials: "same-origin" };
    if (options.body !== undefined) {
      if (options.body instanceof FormData) {
        init.body = options.body;
      } else {
        headers["Content-Type"] = "application/json";
        init.body = JSON.stringify(options.body);
      }
    }
    const response = await fetch(path, init);
    const text = await response.text();
    let data: unknown = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = null;
      }
    }
    if (response.ok) return { ok: true, status: response.status, data: data as T };
    if (isNotAuthenticated(response.status, data)) window.dispatchEvent(new Event(SESSION_EXPIRED));
    return { ok: false, status: response.status, data };
  } catch {
    return { ok: false, status: 0, data: null, networkError: true };
  }
}

/** DRF maydon xatolari: `{field: ["xabar", ...]}` → `{field: "xabar"}` (faqat satrlar). */
export function fieldErrors(data: unknown): Record<string, string> {
  const result: Record<string, string> = {};
  if (data && typeof data === "object") {
    for (const [key, value] of Object.entries(data as Record<string, unknown>)) {
      if (Array.isArray(value) && typeof value[0] === "string") result[key] = value[0];
      else if (typeof value === "string") result[key] = value;
    }
  }
  return result;
}

export type Me = ApiSchema<"Me">;
export type Profile = ApiSchema<"Profile">;
export type Direction = ApiSchema<"Direction">;
export type PolicyVersion = ApiSchema<"PolicyVersion">;
export type DatasetOut = ApiSchema<"DatasetOut">;
