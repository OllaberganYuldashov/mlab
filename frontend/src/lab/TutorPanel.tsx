/**
 * AI-01, AI-03, LAB-07 (I4-15, #231): laboratoriyadagi Ustoz-AI paneli.
 *
 * Xavfsizlik qoidalari:
 * - AI javobi ishonchsiz matn — faqat oddiy matn (React text node) sifatida chiqariladi;
 *   `dangerouslySetInnerHTML` yoki HTML/havola chiqaruvchi renderer ishlatilmaydi.
 * - Brauzer xatoda qayta urinmaydi (retry faqat serverda).
 * - AI-03: savol maydoniga paste/drop o'chirilgan; AI javobidan nusxa olish (copy/cut/selection) o'chirilgan.
 */
import { type ClipboardEvent, type DragEvent, type FormEvent, type MouseEvent, useEffect, useId, useState } from "react";
import { api, type ApiSchema } from "../api";
import { type MessageKey, t } from "../i18n";

export type AiMode = ApiSchema<"TutorStatusOutModeEnum">;
// "Yuraklar" (AI-12) va yordam darajasi (AI-10) panelda #733 da ko'rsatiladi.
type TutorStatus = Omit<ApiSchema<"TutorStatusOut">, "hearts" | "hearts_max" | "next_heart_at" | "help">;

interface TutorTurn {
  id: number;
  question: string;
  answer: string;
}

type TutorAnswer = ApiSchema<"TutorAnswerOut">;
type TutorError = Partial<ApiSchema<"TutorErrorOut">>;

const MAX_QUESTION = 2000;
const MAX_CODE = 20000;

const MODE_KEY: Record<AiMode, MessageKey> = {
  off: "ai.off",
  guide: "ai.guide",
  explain: "ai.explain",
  full: "ai.full",
};

function isTutorStatus(data: unknown): data is TutorStatus {
  if (!data || typeof data !== "object") return false;
  const d = data as Record<string, unknown>;
  return (
    (d.mode === "off" || d.mode === "guide" || d.mode === "explain" || d.mode === "full") &&
    typeof d.remaining === "number" &&
    typeof d.limit === "number"
  );
}

export default function TutorPanel({
  code,
  getCode,
}: {
  code: string;
  getCode: () => string;
}) {
  const inputId = useId();
  const [status, setStatus] = useState<TutorStatus | null>(null);
  const [question, setQuestion] = useState("");
  const [includeCode, setIncludeCode] = useState(true);
  const [turns, setTurns] = useState<TutorTurn[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pasteNotice, setPasteNotice] = useState(false);
  const [copyNotice, setCopyNotice] = useState(false);

  useEffect(() => {
    let active = true;
    void (async () => {
      try {
        const res = await api<TutorStatus>(`/api/labs/${code}/tutor/status`);
        if (active && res.ok && isTutorStatus(res.data)) setStatus(res.data);
      } catch {
        // Holat yuklanmasa ham panel buzilmaydi; yuborishda server javob beradi.
      }
    })();
    return () => {
      active = false;
    };
  }, [code]);

  const disabledByMode = status?.mode === "off";
  const limitReached = status !== null && status.remaining <= 0;
  const formDisabled = sending || disabledByMode || limitReached;

  function blockPaste(event: ClipboardEvent<HTMLTextAreaElement>) {
    event.preventDefault();
    setPasteNotice(true);
  }

  function blockDrop(event: DragEvent<HTMLTextAreaElement>) {
    event.preventDefault();
    setPasteNotice(true);
  }

  function blockCopy(event: ClipboardEvent<HTMLDivElement>) {
    event.preventDefault();
    setCopyNotice(true);
  }

  function blockContextMenu(event: MouseEvent<HTMLDivElement>) {
    event.preventDefault();
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || formDisabled) return;
    setSending(true);
    setError(null);
    setPasteNotice(false);
    const body: { question: string; code?: string } = { question: trimmed };
    if (includeCode) {
      const source = getCode().slice(0, MAX_CODE);
      if (source) body.code = source;
    }
    try {
      const res = await api<TutorAnswer | TutorError>(`/api/labs/${code}/tutor`, {
        method: "POST",
        body,
      });
      if (res.ok && "answer" in res.data) {
        const { answer, remaining } = res.data;
        setTurns((prev) => [...prev, { id: prev.length + 1, question: trimmed, answer }]);
        setQuestion("");
        setStatus((prev) =>
          prev
            ? { ...prev, remaining }
            : { mode: "full", remaining, limit: Math.max(remaining, 1), reason: null },
        );
      } else {
        const err = res.data as TutorError | null;
        setError(
          typeof err?.detail === "string" && err.detail
            ? err.detail
            : t("common.unexpectedError"),
        );
        if (err?.code === "ai_disabled" || err?.code === "ai_proctored") {
          setStatus((prev) => ({
            mode: "off",
            remaining: prev?.remaining ?? 0,
            limit: prev?.limit ?? 30,
            reason: err.code ?? null,
          }));
        } else if (err?.code === "ai_daily_limit" || err?.code === "ai_total_limit") {
          setStatus((prev) => (prev ? { ...prev, remaining: 0 } : prev));
        }
      }
    } catch {
      setError(t("common.unexpectedError"));
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="tutor-panel">
      {status && (
        <div className="tutor-meta">
          <span className={status.mode === "off" ? "badge badge-warn" : "badge badge-info"}>
            {t(MODE_KEY[status.mode])}
          </span>
          <span className="tutor-limit">
            {t("lab.tutor.remaining", {
              remaining: status.remaining,
              limit: status.limit,
            })}
          </span>
        </div>
      )}

      {disabledByMode && (
        <p role="status" className="tutor-disabled">
          {status.reason === "ai_proctored"
            ? t("lab.tutor.proctored")
            : t("lab.tutor.disabled")}
        </p>
      )}

      <div className="tutor-history" aria-live="polite">
        {turns.length === 0 ? (
          <p className="tutor-empty">{t("lab.tutor.hint")}</p>
        ) : (
          turns.map((turn) => (
            <div key={turn.id} className="tutor-turn">
              <div className="tutor-question">
                <span className="tutor-role">{t("lab.tutor.you")}</span>
                <div className="tutor-question-text">{turn.question}</div>
              </div>
              <div className="tutor-answer">
                <span className="tutor-role">{t("lab.tutor.title")}</span>
                <div
                  className="tutor-answer-text"
                  onCopy={blockCopy}
                  onCut={blockCopy}
                  onContextMenu={blockContextMenu}
                >
                  {turn.answer}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {copyNotice && (
        <p role="status" className="tutor-notice">
          {t("lab.tutor.noCopy")}
        </p>
      )}

      {pasteNotice && (
        <p role="status" className="tutor-notice">
          {t("lab.tutor.noPaste")}
        </p>
      )}

      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}

      <form className="tutor-form" onSubmit={(e) => void onSubmit(e)}>
        <label className="tutor-label" htmlFor={inputId}>
          {t("lab.tutor.questionLabel")}
        </label>
        <p id={`${inputId}-privacy`} className="tutor-privacy">
          {t("lab.tutor.privacy")}
        </p>
        <textarea
          id={inputId}
          aria-describedby={`${inputId}-privacy`}
          className="tutor-input"
          rows={3}
          maxLength={MAX_QUESTION}
          value={question}
          disabled={formDisabled}
          placeholder={t("lab.tutor.placeholder")}
          onChange={(e) => setQuestion(e.target.value)}
          onPaste={blockPaste}
          onDrop={blockDrop}
        />
        <label className="tutor-checkbox">
          <input
            type="checkbox"
            checked={includeCode}
            disabled={formDisabled}
            onChange={(e) => setIncludeCode(e.target.checked)}
          />
          <span>{t("lab.tutor.includeCode")}</span>
        </label>
        <button
          type="submit"
          className="btn-primary btn-sm tutor-submit"
          disabled={formDisabled || !question.trim()}
        >
          {sending ? t("lab.tutor.sending") : t("lab.tutor.send")}
        </button>
      </form>
    </div>
  );
}
