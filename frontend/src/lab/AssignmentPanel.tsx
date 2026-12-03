/**
 * Topshiriq paneli (I3-04; AGR-01, LAB-07): shart (talaba varianti bilan), qadamlar va "Tekshirish".
 * Tekshirish ko'rinadigan testlarni brauzerda ishga tushiradi; yakuniy ball — "Topshirish" (I3-07..09).
 */
import { useEffect, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";
import { Markdown } from "../Markdown.view";
import {
  CHECK_TIMEOUT_MS,
  type CheckResult,
  notebookCode,
  runCheck,
  type VisibleTest,
} from "./checker";
import { currentStep } from "./activity";
import type { Notebook } from "./notebook";
import { getRuntime } from "./runtime";
import SubmitPanel from "./SubmitPanel";

type Level = "basic" | "medium" | "advanced";

export interface Assignment {
  code: string;
  title: string;
  level: Level;
  statement: string;
  params: Record<string, unknown>;
  steps: {
    key: string;
    title: string;
    points: number;
    visible_test: string | null;
  }[];
  /** ADP-03: challenge bormi va (to'liq ball olingach) uning matni. */
  has_challenge: boolean;
  challenge: string | null;
}

type State =
  | { kind: "loading" }
  | { kind: "none" }
  | { kind: "error" }
  | { kind: "ready"; assignment: Assignment };

function CheckOutput({ result }: { result: CheckResult }) {
  if (result.status === "timeout")
    return (
      <p role="alert" className="error">
        {t("lab.check.timeout", { seconds: CHECK_TIMEOUT_MS / 1000 })}
      </p>
    );
  if (result.status === "failed")
    return (
      <p role="alert" className="error">
        {t("lab.check.failed")}
      </p>
    );
  const passed = result.tests.filter((x) => x.passed).length;
  return (
    <div className="check-result">
      {result.error && (
        <p role="alert" className="error">
          {t("lab.check.codeError", { error: result.error })}
        </p>
      )}
      <p role="status">
        {t("lab.check.summary", { passed, total: result.tests.length })}
      </p>
      <ul className="check-tests">
        {result.tests.map((test, i) => (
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
    </div>
  );
}

export default function AssignmentPanel({
  code,
  getNotebook,
  onStep,
  onError,
}: {
  code: string;
  getNotebook: () => Notebook;
  /** MON-02: talabaning joriy qadami (yuklanganda va har "Tekshirish"dan keyin). */
  onStep?: (key: string) => void;
  onError?: (error: string) => void;
}) {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [checking, setChecking] = useState(false);
  const [result, setResult] = useState<CheckResult | null>(null);
  // Urinish baholangach topshiriq qayta so'raladi: challenge ochilgan bo'lishi mumkin (ADP-03).
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let active = true;
    void api<Assignment>(`/api/labs/${code}/assignment`).then((res) => {
      if (!active) return;
      if (res.ok) {
        setState({ kind: "ready", assignment: res.data });
        const step = currentStep(res.data.steps, null);
        if (step) onStep?.(step);
      } else setState({ kind: res.status === 404 ? "none" : "error" });
    });
    return () => {
      active = false;
    };
  }, [code, version, onStep]);

  if (state.kind === "loading")
    return <p role="status">{t("common.loading")}</p>;
  if (state.kind === "none") return <p>{t("lab.task.placeholder")}</p>;
  if (state.kind === "error")
    return (
      <p role="alert" className="error">
        {t("common.unexpectedError")}
      </p>
    );

  const { assignment } = state;
  const tests: VisibleTest[] = assignment.steps.flatMap((s) =>
    s.visible_test === null ? [] : [{ step: s.key, source: s.visible_test }],
  );

  async function check() {
    setChecking(true);
    setResult(null);
    try {
      const outcome = await runCheck(
        getRuntime(),
        notebookCode(getNotebook()),
        tests,
        assignment.params,
      );
      setResult(outcome);
      const step = currentStep(assignment.steps, outcome);
      if (step) onStep?.(step);
      if (outcome.error) onError?.(outcome.error);
    } finally {
      setChecking(false);
    }
  }

  return (
    <>
      <h3>
        {assignment.code}. {assignment.title}
      </h3>
      <p className="badge badge-info">
        {t("lab.task.level", { level: t(`lab.level.${assignment.level}`) })}
      </p>
      <Markdown text={assignment.statement} />
      {Object.keys(assignment.params).length > 0 && (
        <details className="task-params">
          <summary>{t("lab.task.params")}</summary>
          <dl>
            {Object.entries(assignment.params).map(([name, value]) => (
              <div key={name}>
                <dt>
                  <code>{name}</code>
                </dt>
                <dd>
                  {typeof value === "string" ? value : JSON.stringify(value)}
                </dd>
              </div>
            ))}
          </dl>
        </details>
      )}
      <ol className="task-steps">
        {assignment.steps.map((s) => (
          <li key={s.key}>
            {s.title} — {t("lab.task.points", { points: s.points })}
          </li>
        ))}
      </ol>
      {tests.length === 0 ? (
        <p className="muted">{t("lab.check.none")}</p>
      ) : (
        <div className="lab-check">
          <button
            type="button"
            className="btn-secondary"
            disabled={checking}
            onClick={() => void check()}
          >
            {t("lab.check.button")}
          </button>
          <p className="muted">{t("lab.check.note")}</p>
          {checking && <p role="status">{t("lab.check.running")}</p>}
          {result && <CheckOutput result={result} />}
        </div>
      )}
      <SubmitPanel
        code={code}
        getCode={() => notebookCode(getNotebook())}
        onGraded={() => setVersion((v) => v + 1)}
      />
      {assignment.challenge ? (
        <section className="challenge" aria-label={t("lab.challenge.title")}>
          <h3>{t("lab.challenge.title")}</h3>
          <Markdown text={assignment.challenge} />
          <p className="muted">{t("lab.challenge.note")}</p>
        </section>
      ) : (
        assignment.has_challenge && (
          <p className="muted">{t("lab.challenge.locked")}</p>
        )
      )}
    </>
  );
}
