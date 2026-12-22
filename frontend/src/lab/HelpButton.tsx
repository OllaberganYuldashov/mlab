/**
 * MON-04: "✋ Yordam so'rash" — talaba qo'l ko'taradi yoki bekor qiladi. Server: `/api/labs/{code}/help`.
 * Ikkala amal ham serverda idempotent; so'rov ketayotganda tugma o'chiq (takroriy bosish yo'q).
 * So'rov navbatda turganda holat har HEARTBEAT_MS da yangilanadi: o'qituvchi "ko'rildi" qilsa, talaba ko'radi.
 */
import { showTime } from "../datetime";
import { t } from "../i18n";
import { type HelpState, useLabHelp } from "./useLabHelp";

export type { HelpState };

export default function HelpButton({ code }: { code: string }) {
  const { state, waiting, busy, failed, toggle } = useLabHelp(code);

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
