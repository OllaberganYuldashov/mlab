/**
 * "Topshirish" paneli (I3-09; AGR-02, AGR-04, AGR-05, AGR-06): kod serverga, navbatdagi o'rin va holat real vaqtda,
 * natija qadamlar bo'yicha (yashirin testlar faqat "yashirin test N"), urinishlar tarixi va eng yuqori ball.
 */
import { useState } from "react";
import { showTime } from "../datetime";
import { t } from "../i18n";
import {
  answerQuestions,
  type Submission,
  type SubmitTarget,
} from "./submissions";
import { type SubmissionsController, useSubmissions } from "./useSubmissions";

export type { SubmissionsController };

function StatusLine({ submission }: { submission: Submission }) {
  switch (submission.status) {
    case "queued":
      return (
        <p role="status">
          {t("lab.submit.queued", { position: submission.position })}
        </p>
      );
    case "running":
      return <p role="status">{t("lab.submit.running")}</p>;
    case "error":
      return (
        <p role="alert" className="error">
          {t("lab.submit.error")}
        </p>
      );
    case "done":
      return (
        <p role="status" className="submit-score">
          {t("lab.submit.score", { score: submission.final_score ?? "0" })}
          {submission.policy === "late" && <> {t("lab.submit.late")}</>}
          {submission.policy === "practice" && <> {t("lab.submit.practice")}</>}
        </p>
      );
  }
}

/** INT-02: topshirgandan keyin 2 ta savol; javob berilmaguncha ball rasmiy emas. */
function Questions({
  submission,
  onAnswered,
}: {
  submission: Submission;
  onAnswered: (s: Submission) => void;
}) {
  const questions = submission.questions ?? [];
  const [chosen, setChosen] = useState<(number | null)[]>(() =>
    questions.map(() => null),
  );
  const [error, setError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const ready = chosen.every((c) => c !== null);

  async function send() {
    setSending(true);
    setError(null);
    try {
      const res = await answerQuestions(submission.id, chosen as number[]);
      if (res.ok) onAnswered({ ...submission, ...res.data, questions: null });
      else
        setError(
          res.networkError
            ? t("common.networkError")
            : t("common.unexpectedError"),
        );
    } finally {
      setSending(false);
    }
  }

  return (
    <form
      className="understanding"
      aria-label={t("lab.understanding.title")}
      onSubmit={(e) => {
        e.preventDefault();
        void send();
      }}
    >
      <h4>{t("lab.understanding.title")}</h4>
      <p className="muted">{t("lab.understanding.note")}</p>
      {questions.map((q, i) => (
        <fieldset key={i}>
          <legend>{q.text}</legend>
          {q.options.map((option, j) => (
            <label key={j}>
              <input
                type="radio"
                name={`q${submission.id}-${i}`}
                checked={chosen[i] === j}
                onChange={() =>
                  setChosen((c) => c.map((v, k) => (k === i ? j : v)))
                }
              />{" "}
              {option}
            </label>
          ))}
        </fieldset>
      ))}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button type="submit" disabled={!ready || sending}>
        {t("lab.understanding.send")}
      </button>
    </form>
  );
}

function ResultView({ submission }: { submission: Submission }) {
  const result = submission.result;
  if (!result) return null;
  return (
    <div className="submit-result">
      {result.code_error && (
        <p role="alert" className="error">
          {t("lab.check.codeError", { error: result.code_error })}
        </p>
      )}
      <ol className="result-steps">
        {result.steps.map((step) => (
          <li key={step.key}>
            <strong>{step.title}</strong> —{" "}
            {t("lab.submit.stepScore", {
              score: step.score,
              points: step.points,
              passed: step.passed,
              total: step.total,
            })}
            <ul className="check-tests">
              {step.tests.map((test, i) => (
                <li key={i} className={test.passed ? "ok" : "error"}>
                  <span
                    aria-label={t(
                      test.passed ? "lab.check.passed" : "lab.check.notPassed",
                    )}
                  >
                    {test.passed ? "✓" : "✗"}
                  </span>{" "}
                  <code>{test.name}</code>
                  {test.message && <> — {test.message}</>}
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </div>
  );
}

export default function SubmitPanel({
  code,
  getCode,
  onGraded,
  target = "lab",
  disabled = false,
  onClosed,
  controller,
  hideSubmitButton = false,
  preview = false,
}: {
  code: string;
  getCode: () => string;
  /** Urinish baholandi (masalan, challenge ochilgan bo'lishi mumkin — ADP-03). */
  onGraded?: () => void;
  /** #593: mustaqil topshiriq urinishlari alohida endpoint'da (AGR-07). */
  target?: SubmitTarget;
  /** Topshirish yopiq (masalan, mustaqil topshiriq muddati o'tgan) — tarix baribir ko'rinadi. */
  disabled?: boolean;
  /** Server `independent_closed` qaytardi — sahifa holatni yangilashi uchun. */
  onClosed?: () => void;
  /** Variant B (#580): LabPage tomonidan boshqariladigan urinishlar holati. */
  controller?: SubmissionsController;
  /** Variant B (#580): "Topshirish" tugmasi sticky panelda bo'lsa, takrorlamaslik. */
  hideSubmitButton?: boolean;
  /** AGR-10 (#604): ko'rib chiqish rejimi — natija bahoga yozilmaydi. */
  preview?: boolean;
}) {
  const internal = useSubmissions({
    code,
    getCode,
    onGraded,
    target,
    disabled,
    onClosed,
    enabled: !controller,
  });
  const { history, best, current, message, busy, submit, onAnswered } =
    controller ?? internal;

  return (
    <section
      className={hideSubmitButton ? "submit-panel submit-panel-tab" : "submit-panel"}
      aria-label={t("lab.submit.title")}
    >
      {!hideSubmitButton && (
        <button
          type="button"
          className="btn-primary"
          disabled={busy}
          onClick={() => void submit()}
        >
          {t("lab.submit.button")}
        </button>
      )}
      <p className="muted">{t(preview ? "preview.note" : "lab.submit.note")}</p>
      {message && (
        <p role="alert" className="error">
          {message}
        </p>
      )}
      {current && <StatusLine submission={current} />}
      {current && <ResultView submission={current} />}
      {current?.status === "done" &&
        current.understanding === "pending" &&
        current.questions && (
          <Questions
            key={current.id}
            submission={current}
            onAnswered={onAnswered}
          />
        )}
      {current?.understanding === "passed" && (
        <p role="status">{t("lab.understanding.passed")}</p>
      )}
      {current?.understanding === "failed" && (
        <p role="alert" className="error">
          {t("lab.understanding.failed")}
        </p>
      )}
      {best !== null && (
        <p className="badge badge-ok">
          {t("lab.submit.best", { score: best })}
        </p>
      )}
      {hideSubmitButton && history.length === 0 && !current && !message && (
        <p className="muted">{t("lab.attempts.empty")}</p>
      )}
      {history.length > 0 && (
        <details className="submit-history" open={hideSubmitButton}>
          <summary>
            {t("lab.submit.history", { count: history.length })}
          </summary>
          <ul>
            {history.map((s) => (
              <li key={s.id}>
                {showTime(s.created_at)} —{" "}
                {s.status === "done"
                  ? t("lab.submit.historyScore", {
                      score: s.final_score ?? "0",
                    })
                  : t(`lab.submit.state.${s.status}`)}
                {s.policy === "practice" && <> {t("lab.submit.practice")}</>}
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}
