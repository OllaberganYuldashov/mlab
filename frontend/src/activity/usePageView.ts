/** RPT-03 (#508): sahifa ko'rish va onlayn vaqt hodisalarini `/api/me/activity` ga yuborish. */
import { useEffect } from "react";
import { api, type ApiSchema } from "../api";

export const ACTIVITY_HEARTBEAT_MS = 60_000;

type PageViewPayload = ApiSchema<"PageViewInRequest">;

function stripQueryAndHash(raw: string): string {
  const clean = (raw.split("?")[0] ?? "").split("#")[0] ?? "";
  return clean.startsWith("/") ? clean : `/${clean}`;
}

async function sendPageView(cleanPath: string): Promise<void> {
  if (document.visibilityState !== "visible") return;
  const body: PageViewPayload = { path: cleanPath };
  try {
    await api("/api/me/activity", { method: "POST", body });
  } catch {
    // 429, 500 va tarmoq xatolari jim e'tiborsiz qoldiriladi — UI'ga ta'sir yo'q (RPT-03).
  }
}

export function usePageView(path: string, enabled: boolean): void {
  const cleanPath = stripQueryAndHash(path);

  useEffect(() => {
    if (!enabled) return;
    const report = () => {
      void sendPageView(cleanPath);
    };
    report();
    const timer = window.setInterval(report, ACTIVITY_HEARTBEAT_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [cleanPath, enabled]);
}
