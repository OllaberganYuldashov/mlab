/** MON-04: yordam so'rash holati va toggle hook'i (Variant B #580). */
import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { t } from "../i18n";
import { HEARTBEAT_MS } from "./activity";

export type HelpState = ApiSchema<"LabHelp">;

export interface LabHelpController {
  state: HelpState | null;
  waiting: boolean;
  busy: boolean;
  failed: string | null;
  toggle: () => Promise<void>;
}

export function useLabHelp(code: string, enabled = true): LabHelpController {
  const [loaded, setLoaded] = useState<{
    code: string;
    data: HelpState;
  } | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  const url = `/api/labs/${encodeURIComponent(code)}/help`;

  const state = loaded?.code === code ? loaded.data : null;
  const waiting = state?.requested_at != null;
  useEffect(() => {
    if (!enabled) return;
    let active = true;
    const load = async () => {
      const res = await api<HelpState>(url);
      if (active && res.ok) setLoaded({ code, data: res.data });
    };
    if (!waiting) void load();
    const timer = waiting ? setInterval(() => void load(), HEARTBEAT_MS) : null;
    return () => {
      active = false;
      if (timer) clearInterval(timer);
    };
  }, [code, url, waiting, enabled]);

  async function toggle() {
    setBusy(true);
    setFailed(null);
    try {
      const res = await api<HelpState>(url, {
        method: waiting ? "DELETE" : "POST",
      });
      if (res.ok) setLoaded({ code, data: res.data });
      else if (res.networkError) setFailed(t("common.networkError"));
      else {
        const closed =
          (res.data as { code?: string } | null)?.code === "lab_closed";
        setFailed(closed ? t("lab.closed.now") : t("lab.help.failed"));
      }
    } finally {
      setBusy(false);
    }
  }

  return { state, waiting, busy, failed, toggle };
}
