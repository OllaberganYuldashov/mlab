import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { t } from "../i18n";
import { usePresence } from "../live/presence";
import {
  parseSequenceLock,
  type SequenceLockInfo,
} from "../sequenceLock";
import { SequenceLockedView } from "../SequenceLockedView";
import { formatLeft } from "../time";
import { Skeleton } from "../ui";

type Attempt = ApiSchema<"QuizAttemptOut">;
type Summary = ApiSchema<"QuizSummary">;

const LETTERS = "ABCDEF";

function queueKey(attemptId: number): string {
  return `mlab:quiz:queue:${attemptId}`;
}

function readQueue(attemptId: number): Record<number, number> {
  try {
    const raw = window.localStorage.getItem(queueKey(attemptId));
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

function writeQueue(attemptId: number, queue: Record<number, number>): void {
  try {
    if (Object.keys(queue).length === 0)
      window.localStorage.removeItem(queueKey(attemptId));
    else
      window.localStorage.setItem(queueKey(attemptId), JSON.stringify(queue));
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

/** CNT-06 (#349): mavzu testi — javoblarni saqlash, oflayn navbat, taymer (server vaqti bilan), topshirish. */
export default function QuizPage({ code }: { code: string }) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  usePresence({ kind: "quiz", topic: code }); // #582 (MON-10)
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [saveState, setSaveState] = useState<"idle" | "saved" | "offline">(
    "idle",
  );
  const [error, setError] = useState<string | null>(null);
  const [locked, setLocked] = useState<SequenceLockInfo | null>(null);
  const [offset, setOffset] = useState(0);
  const [now, setNow] = useState(() => Date.now());
  const submitting = useRef(false);

  const flushQueue = useCallback(async (attemptId: number) => {
    const queued = readQueue(attemptId);
    if (Object.keys(queued).length === 0) return;
    try {
      const res = await api<ApiSchema<"QuizAnswersOut">>(
        `/api/course/quiz/attempts/${attemptId}/answers`,
        { method: "PATCH", body: { answers: queued } },
      );
      if (res.ok) {
        if (res.data?.server_time) {
          setOffset(new Date(res.data.server_time).getTime() - Date.now());
        }
        const latest = readQueue(attemptId);
        const remaining: Record<number, number> = {};
        for (const [k, v] of Object.entries(latest)) {
          const pos = Number(k);
          if (queued[pos] !== v) remaining[pos] = v;
        }
        writeQueue(attemptId, remaining);
        setSaveState(Object.keys(remaining).length === 0 ? "saved" : "offline");
      } else if (res.status === 409) {
        writeQueue(attemptId, {});
        setSaveState("idle");
      } else {
        setSaveState("offline");
      }
    } catch {
      setSaveState("offline");
    }
  }, []);

  const showAttempt = useCallback(
    (data: Attempt) => {
      submitting.current = data.submitted_at !== null;
      setAttempt(data);
      setOffset(new Date(data.server_time).getTime() - Date.now());
      const chosen: Record<number, number> = {};
      for (const q of data.questions)
        if (q.chosen != null) chosen[q.position] = q.chosen;
      if (data.submitted_at === null) {
        const queued = readQueue(data.id);
        Object.assign(chosen, queued);
        setAnswers(chosen);
        if (Object.keys(queued).length > 0) void flushQueue(data.id);
      } else {
        writeQueue(data.id, {});
        setAnswers(chosen);
        setSaveState("idle");
      }
    },
    [flushQueue],
  );

  const loadSummary = useCallback(async () => {
    const result = await api<Summary>(`/api/course/topics/${code}/quiz`);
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
  }, [code]);

  useEffect(() => {
    let active = true;
    void (async () => {
      const data = await loadSummary();
      if (!active || !data?.active_attempt) return;
      const openAttempt = await api<Attempt>(
        `/api/course/quiz/attempts/${data.active_attempt}`,
      );
      if (active && openAttempt.ok) showAttempt(openAttempt.data);
    })();
    return () => {
      active = false;
    };
  }, [loadSummary, showAttempt]);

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
      const next = { ...readQueue(openId), [position]: optionIndex };
      writeQueue(openId, next);
      void flushQueue(openId);
    }
  }

  async function start() {
    setError(null);
    setLocked(null);
    setSaveState("idle");
    const result = await api<Attempt>(
      `/api/course/topics/${code}/quiz/attempts`,
      { method: "POST" },
    );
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
      const result = await api<Attempt>(
        `/api/course/quiz/attempts/${attempt.id}/submit`,
        {
          method: "POST",
          body: { answers },
        },
      );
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
  }, [attempt, answers, showAttempt, loadSummary]);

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
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("nav.topics"), to: "/topics" },
          { label: code, to: `/topics/${code}` },
          { label: t("topics.quiz") },
        ]}
      />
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
            {t("quiz.attempts", {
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
          {summary.used_attempts < summary.settings.attempts &&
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
