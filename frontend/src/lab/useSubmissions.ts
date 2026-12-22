/** AGR-02, AGR-04, AGR-05, AGR-06: topshirish, navbat va urinishlar tarixi hook'i (Variant B #580). */
import { useCallback, useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import { errorText } from "../pages/errorText";
import {
  getSubmission,
  isOpen,
  listSubmissions,
  type Submission,
  type SubmitTarget,
  submitCode,
  watchSubmission,
} from "./submissions";

export interface SubmissionsController {
  history: Submission[];
  best: string | null;
  current: Submission | null;
  message: string | null;
  sending: boolean;
  busy: boolean;
  submit: () => Promise<void>;
  onAnswered: (s: Submission) => void;
}

export function useSubmissions({
  code,
  previewSectionId,
  getCode,
  onGraded,
  target = "lab",
  disabled = false,
  onClosed,
  enabled = true,
}: {
  code: string;
  previewSectionId?: number;
  getCode: () => string;
  onGraded?: () => void;
  target?: SubmitTarget;
  disabled?: boolean;
  onClosed?: () => void;
  enabled?: boolean;
}): SubmissionsController {
  const [history, setHistory] = useState<Submission[]>([]);
  const [best, setBest] = useState<string | null>(null);
  const [current, setCurrent] = useState<Submission | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const stopWatch = useRef<(() => void) | null>(null);
  const graded = useRef(onGraded);
  useEffect(() => {
    graded.current = onGraded;
  }, [onGraded]);

  const reload = useCallback(async () => {
    const res = await listSubmissions(code, target, previewSectionId);
    if (!res.ok) return;
    setHistory(res.data.submissions);
    setBest(res.data.best_final_score);
  }, [code, target, previewSectionId]);

  const watch = useCallback(
    (id: number) => {
      stopWatch.current?.();
      const options =
        previewSectionId !== undefined
          ? {
              fetch: (sid: number) =>
                getSubmission(sid, { sectionId: previewSectionId, code }),
              useStudentSocket: false,
            }
          : undefined;
      stopWatch.current = watchSubmission(
        id,
        (s) => {
          setCurrent(s);
          if (!isOpen(s)) void reload();
          if (s.status === "done") graded.current?.();
        },
        options,
      );
    },
    [reload, previewSectionId, code],
  );

  // Sahifa ochilganda (yoki qayta ulanishda): tarix va ochiq urinish bo'lsa — kuzatish (AGR-04).
  useEffect(() => {
    if (!enabled) return;
    let active = true;
    void listSubmissions(code, target, previewSectionId).then((res) => {
      if (!active || !res.ok) return;
      setHistory(res.data.submissions);
      setBest(res.data.best_final_score);
      const open = res.data.submissions.find(isOpen);
      if (open) {
        setCurrent(open);
        watch(open.id);
        return;
      }
      // INT-02: javob berilmagan urinish — savollar bilan qaytariladi (sahifa yangilansa ham; preview'da INT-02 yo'q).
      if (previewSectionId !== undefined) return;
      const unanswered = res.data.submissions.find(
        (s) => s.understanding === "pending",
      );
      if (unanswered)
        void getSubmission(unanswered.id).then((detail) => {
          if (active && detail.ok) setCurrent(detail.data);
        });
    });
    return () => {
      active = false;
      stopWatch.current?.();
    };
  }, [code, target, previewSectionId, watch, enabled]);

  const submit = useCallback(async () => {
    const source = getCode();
    if (!source.trim()) {
      setMessage(t("lab.submit.empty"));
      return;
    }
    setSending(true);
    setMessage(null);
    try {
      const res = await submitCode(code, source, target, previewSectionId);
      if (res.ok) {
        setCurrent(res.data);
        setHistory((h) => [res.data, ...h]);
        watch(res.data.id);
        return;
      }
      const reason = (res.data as { code?: string } | null)?.code;
      if (reason === "independent_closed") onClosed?.();
      setMessage(
        res.networkError
          ? t("common.networkError")
          : reason === "submission_pending"
            ? t("lab.submit.pending")
            : reason === "preview_unavailable"
              ? errorText(res.data)
              : reason === "lab_closed"
                ? t("save.closed")
                : reason === "independent_closed"
                  ? t("independent.closed")
                  : reason === "submission_cooldown"
                    ? errorText(res.data)
                    : res.status === 429
                      ? t("lab.submit.tooMany")
                      : t("common.unexpectedError"),
      );
    } finally {
      setSending(false);
    }
  }, [code, getCode, onClosed, target, previewSectionId, watch]);

  const onAnswered = useCallback(
    (s: Submission) => {
      setCurrent(s);
      void reload();
      graded.current?.();
    },
    [reload],
  );

  const busy = disabled || sending || (current !== null && isOpen(current));
  return { history, best, current, message, sending, busy, submit, onAnswered };
}
