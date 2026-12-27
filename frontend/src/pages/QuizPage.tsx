import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { t } from "../i18n";
import { usePresence } from "../live/presence";
import PreviewBanner from "../PreviewBanner";
import {
  parseSequenceLock,
  type SequenceLockInfo,
} from "../sequenceLock";
import { SequenceLockedView } from "../SequenceLockedView";
import { QUIZ_PREVIEW_PREFIX, QUIZ_QUEUE_PREFIX } from "../storageKeys";
import { formatLeft } from "../time";
import { Skeleton } from "../ui";

type Attempt = ApiSchema<"QuizAttemptOut">;
type Summary = ApiSchema<"QuizSummary">;

const LETTERS = "ABCDEF";

function queueKey(attemptId: number, previewSectionId?: number): string {
  return previewSectionId !== undefined
    ? `${QUIZ_PREVIEW_PREFIX}${previewSectionId}:queue:${attemptId}`
    : `${QUIZ_QUEUE_PREFIX}${attemptId}`;
}

function readQueue(
  attemptId: number,
  previewSectionId?: number,
): Record<number, number> {
  try {
    const raw = window.localStorage.getItem(
      queueKey(attemptId, previewSectionId),
    );
    if (!raw) return {};
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    const out: Record<number, number> = {};
    for (const [k, v] of Object.entries(parsed)) {
      const pos = Number(k);
      if (
        Number.isInteger(pos) &&
        typeof v === "number" &&
        Number.isInteger(v)
      ) {
        out[pos] = v;
      }
    }
    return out;
  } catch {
    return {};
  }
}

function writeQueue(
  attemptId: number,
  queue: Record<number, number>,
  previewSectionId?: number,
): void {
  try {
    const key = queueKey(attemptId, previewSectionId);
    if (Object.keys(queue).length === 0) window.localStorage.removeItem(key);
    else window.localStorage.setItem(key, JSON.stringify(queue));
  } catch {
    // yopiq brauzer rejimida e'tiborsiz
  }
}

function refusal(data: unknown): string {
  const code = (data as { code?: string } | null)?.code;
  if (code === "no_attempts") return t("quiz.noAttempts");
  if (code === "no_questions") return t("quiz.noQuestions");
  if (code === "time_over") return t("quiz.timeOver");
  return t("common.unexpectedError");
}

/** CNT-06 (#349), AGR-10 (#604): mavzu testi (talaba va o'qituvchi ko'rib chiqish rejimi). */
export default function QuizPage({
  code,
  previewSectionId,
}: {
  code: string;
  previewSectionId?: number;
}) {
  const isPreview = previewSectionId !== undefined;
  const [summary, setSummary] = useState<Summary | null>(null);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  usePresence(isPreview ? null : { kind: "quiz", topic: code }); // #582 (MON-10)
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [saveState, setSaveState] = useState<"idle" | "saved" | "offline">(
    "idle",
  );
  const [error, setError] = useState<string | null>(null);
  const [locked, setLocked] = useState<SequenceLockInfo | null>(null);
  const [offset, setOffset] = useState(0);
  const [now, setNow] = useState(() => Date.now());
  const submitting = useRef(false);

  const attemptBase = useCallback(
    (attemptId: number) =>
      previewSectionId !== undefined
        ? `/api/sections/${previewSectionId}/preview/quiz/attempts/${attemptId}`
        : `/api/course/quiz/attempts/${attemptId}`,
    [previewSectionId],
  );

  const flushQueue = useCallback(
    async (attemptId: number) => {
      const queued = readQueue(attemptId, previewSectionId);
      if (Object.keys(queued).length === 0) return;
      try {
        const res = await api<ApiSchema<"QuizAnswersOut">>(
          `${attemptBase(attemptId)}/answers`,
          { method: "PATCH", body: { answers: queued } },
        );
        if (res.ok) {
          if (res.data?.server_time) {
            setOffset(new Date(res.data.server_time).getTime() - Date.now());
          }
          const latest = readQueue(attemptId, previewSectionId);
          const remaining: Record<number, number> = {};
          for (const [k, v] of Object.entries(latest)) {
            const pos = Number(k);
            if (queued[pos] !== v) remaining[pos] = v;
          }
          writeQueue(attemptId, remaining, previewSectionId);
          setSaveState(
            Object.keys(remaining).length === 0 ? "saved" : "offline",
          );
        } else if (res.status === 409) {
          writeQueue(attemptId, {}, previewSectionId);
          setSaveState("idle");
        } else {
          setSaveState("offline");
        }
      } catch {
        setSaveState("offline");
      }
    },
    [attemptBase, previewSectionId],
  );

  const showAttempt = useCallback(
    (data: Attempt) => {
      submitting.current = data.submitted_at !== null;
      setAttempt(data);
      setOffset(new Date(data.server_time).getTime() - Date.now());
      const chosen: Record<number, number> = {};
      for (const q of data.questions)
        if (q.chosen != null) chosen[q.position] = q.chosen;
      if (data.submitted_at === null) {
        const queued = readQueue(data.id, previewSectionId);
        Object.assign(chosen, queued);
        setAnswers(chosen);
        if (Object.keys(queued).length > 0) void flushQueue(data.id);
      } else {
        writeQueue(data.id, {}, previewSectionId);
        setAnswers(chosen);
        setSaveState("idle");
      }
    },
    [flushQueue, previewSectionId],
  );

  const loadSummary = useCallback(async () => {
    const url =
      previewSectionId !== undefined
        ? `/api/sections/${previewSectionId}/preview/topics/${code}/quiz`
        : `/api/course/topics/${code}/quiz`;
    const result = await api<Summary>(url);
    if (!result.ok) {
      const lock = parseSequenceLock(result);
      if (lock) {
        setLocked(lock);
        setError(null);
        return null;
      }
      setLocked(null);
      setError(
        result.status === 403
          ? t("topics.noAccess")
          : t("common.unexpectedError"),
      );
      return null;
    }
    setLocked(null);
    setSummary(result.data);
    return result.data;
  }, [code, previewSectionId]);

  useEffect(() => {
    let active = true;
    void (async () => {
      const data = await loadSummary();
      if (!active || !data?.active_attempt) return;
      const openAttempt = await api<Attempt>(attemptBase(data.active_attempt));
      if (active && openAttempt.ok) showAttempt(openAttempt.data);
    })();
    return () => {
      active = false;
    };
  }, [loadSummary, showAttempt, attemptBase]);

  const open = attempt !== null && attempt.submitted_at === null;
  const openId = open ? attempt.id : null;

  useEffect(() => {
    if (openId === null) return;
    const onOnline = () => void flushQueue(openId);
    window.addEventListener("online", onOnline);
    return () => window.removeEventListener("online", onOnline);
  }, [openId, flushQueue]);

  function selectAnswer(position: number, optionIndex: number) {
    setAnswers((prev) => ({ ...prev, [position]: optionIndex }));
    if (openId !== null) {
      const next = {
        ...readQueue(openId, previewSectionId),
        [position]: optionIndex,
      };
      writeQueue(openId, next, previewSectionId);
      void flushQueue(openId);
    }
  }

  async function start() {
    setError(null);
    setLocked(null);
    setSaveState("idle");
    const url =
      previewSectionId !== undefined
        ? `/api/sections/${previewSectionId}/preview/topics/${code}/quiz/attempts`
        : `/api/course/topics/${code}/quiz/attempts`;
    const result = await api<Attempt>(url, { method: "POST" });
    if (result.ok) showAttempt(result.data);
    else {
      const lock = parseSequenceLock(result);
      if (lock) setLocked(lock);
      else
        setError(
          result.networkError ? t("common.networkError") : refusal(result.data),
        );
    }
  }

  const submit = useCallback(async () => {
    if (!attempt || submitting.current) return;
    submitting.current = true;
    setError(null);
    let succeeded = false;
    try {
      const result = await api<Attempt>(`${attemptBase(attempt.id)}/submit`, {
        method: "POST",
        body: { answers },
      });
      if (result.ok) {
        succeeded = true;
        showAttempt(result.data);
        await loadSummary();
        return;
      }
      setError(
        result.networkError ? t("common.networkError") : refusal(result.data),
      );
      const transient =
        result.networkError || result.status >= 500 || result.status === 429;
      if (!transient) {
        setAttempt(null);
        await loadSummary();
      }
    } finally {
      if (!succeeded) submitting.current = false;
    }
  }, [attempt, answers, attemptBase, showAttempt, loadSummary]);

  const left = open ? new Date(attempt.deadline).getTime() - (now + offset) : 0;

  // Har soniya taymer; vaqt tugasa — avtomatik topshirish (server 30 s imtiyoz beradi).
  const submitRef = useRef(submit);
  const deadlineRef = useRef<number | null>(null);
  const offsetRef = useRef(0);
  useEffect(() => {
    submitRef.current = submit;
    deadlineRef.current = open ? new Date(attempt.deadline).getTime() : null;
    offsetRef.current = offset;
  }, [submit, open, attempt, offset]);
  useEffect(() => {
    if (!open) return;
    const id = setInterval(() => {
      const current = Date.now();
      setNow(current);
      const deadline = deadlineRef.current;
      if (deadline !== null && current + offsetRef.current >= deadline)
        void submitRef.current();
    }, 1000);
    return () => clearInterval(id);
  }, [open]);

  return (
    <main id="main" tabIndex={-1} className="app">
      <Breadcrumbs
        items={
          isPreview
            ? [
                { label: t("nav.home"), to: "/" },
                { label: t("nav.sections"), to: "/sections" },
                {
                  label: t("preview.sectionCrumb"),
                  to: `/sections/${previewSectionId}/windows`,
                },
                { label: `${code} — ${t("topics.quiz")}` },
              ]
            : [
                { label: t("nav.home"), to: "/" },
                { label: t("nav.topics"), to: "/topics" },
                { label: code, to: `/topics/${code}` },
                { label: t("topics.quiz") },
              ]
        }
      />
      {isPreview && <PreviewBanner sectionId={previewSectionId} />}
      <h1>{t("quiz.title", { code })}</h1>
      {locked && <SequenceLockedView lock={locked} currentTopic={code} />}
      {error && (
        <div role="alert" className="alert alert-error">
          <p>{error}</p>
          {!summary && (
            <button
              type="button"
              className="btn-secondary btn-sm"
              onClick={() => {
                setError(null);
                void loadSummary();
              }}
            >
              {t("common.retry")}
            </button>
          )}
        </div>
      )}
      {!summary && !error && !locked && <Skeleton variant="card" lines={4} />}

      {open && (
        <form
          className="quiz-form"
          onSubmit={(event) => {
            event.preventDefault();
            void submit();
          }}
        >
          <p className="timer badge badge-warn" aria-live="off">
            {t("quiz.left", { time: formatLeft(left) })}
          </p>
          {saveState === "offline" && (
            <p role="status" className="alert alert-warn">
              {t("quiz.offline")}
            </p>
          )}
          {saveState === "saved" && (
            <p className="muted" role="status">
              {t("quiz.saved")}
            </p>
          )}
          {attempt.questions.map((q) => (
            <fieldset key={q.position} className="quick-question card">
              <legend>
                {q.position}. {q.text}
              </legend>
              {q.options.map((option, i) => (
                <label key={i} className="option">
                  <input
                    type="radio"
                    name={`q-${q.position}`}
                    checked={answers[q.position] === i}
                    onChange={() => selectAnswer(q.position, i)}
                  />{" "}
                  {LETTERS[i]}) {option}
                </label>
              ))}
            </fieldset>
          ))}
          <p className="muted">
            {t("quiz.answered", {
              n: Object.keys(answers).length,
              total: attempt.questions.length,
            })}
          </p>
          <button type="submit" className="btn-primary">
            {t("quiz.submit")}
          </button>
        </form>
      )}

      {attempt && attempt.submitted_at !== null && (
        <section className="card quiz-card" aria-labelledby="quiz-result">
          <h2 id="quiz-result" role="status">
            {t("quiz.result", {
              score: attempt.score ?? 0,
              max: attempt.max_score,
            })}
          </h2>
          <ol className="quiz-results">
            {attempt.questions.map((q) => (
              <li key={q.position} className={q.correct ? "ok" : "error"}>
                {q.text} — {q.correct ? t("quiz.right") : t("quiz.wrong")}{" "}
                {!q.correct &&
                  q.answer !== undefined &&
                  t("quiz.rightAnswer", { answer: q.options[q.answer] ?? "" })}
              </li>
            ))}
          </ol>
        </section>
      )}

      {summary && !open && !locked && (
        <section className="card quiz-card" aria-labelledby="quiz-info">
          <h2 id="quiz-info">{t("quiz.info")}</h2>
          <p>
            {t("quiz.settings", {
              questions: Math.min(
                summary.settings.questions,
                summary.available_questions,
              ),
              minutes: summary.settings.minutes,
            })}
          </p>
          <p>
            {isPreview
              ? t("preview.quizAttempts", { used: summary.used_attempts })
              : t("quiz.attempts", {
                  used: summary.used_attempts,
                  total: summary.settings.attempts,
                })}
          </p>
          {summary.attempts.some((a) => a.score !== null) && (
            <ul className="compact-list">
              {summary.attempts
                .filter((a) => a.score !== null)
                .map((a) => (
                  <li key={a.id}>
                    {t("quiz.past", {
                      n: a.number,
                      score: a.score ?? 0,
                      max: a.max_score,
                    })}
                  </li>
                ))}
            </ul>
          )}
          {(isPreview || summary.used_attempts < summary.settings.attempts) &&
            summary.available_questions > 0 && (
              <button
                type="button"
                className="btn-primary"
                onClick={() => void start()}
              >
                {summary.used_attempts === 0
                  ? t("quiz.start")
                  : t("quiz.retry")}
              </button>
            )}
        </section>
      )}
    </main>
  );
}
