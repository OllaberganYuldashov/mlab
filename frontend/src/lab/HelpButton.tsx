/**
 * MON-04: "✋ Yordam so'rash" — talaba qo'l ko'taradi yoki bekor qiladi. Server: `/api/labs/{code}/help`.
 * Ikkala amal ham serverda idempotent; so'rov ketayotganda tugma o'chiq (takroriy bosish yo'q).
 * So'rov navbatda turganda holat har HEARTBEAT_MS da yangilanadi: o'qituvchi "ko'rildi" qilsa, talaba ko'radi.
 */
import { useEffect, useState } from "react";
import { api } from "../api";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { HEARTBEAT_MS } from "./activity";

export interface HelpState {
  requested_at: string | null;
  seen_at: string | null;
}

export default function HelpButton({ code }: { code: string }) {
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
  }, [code, url, waiting]);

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

  return (
    <div className="lab-help">
      <button
        type="button"
        className={waiting ? "btn-danger" : "btn-help"}
        disabled={busy || state === null}
        onClick={() => void toggle()}
      >
        {waiting ? t("lab.help.cancel") : t("lab.help.ask")}
      </button>
      <p className="muted" aria-live="polite">
        {waiting
          ? t("lab.help.waiting", {
              time: showTime(state?.requested_at ?? null),
            })
          : state?.seen_at
            ? t("lab.help.seen")
            : null}
      </p>
      {failed && (
        <p role="alert" className="error">
          {failed}
        </p>
      )}
    </div>
  );
}
