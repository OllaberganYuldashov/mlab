/**
 * Topshiriq paneli (I3-04, UI-10 #351; AGR-01, LAB-07): shart (talaba varianti bilan),
 * qadam kartochkalari, kodni katakka qo'yish va pastki amallar paneli (Tekshirish / Topshirish / Yordam).
 */
import { type ReactNode, useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { t } from "../i18n";
import { Skeleton } from "../ui";
import type { CodeBlockInfo } from "../markdown";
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

type Level = ApiSchema<"LevelEnum">;

/** `MyAssignmentOut` da `level` string va `params` JSONField (`unknown`) — shu yerda toraytiriladi. */
export type Assignment = Omit<ApiSchema<"MyAssignmentOut">, "level" | "params"> & {
  level: Level;
  params: Record<string, unknown>;
};

type State =
  | { kind: "loading" }
  | { kind: "none" }
  | { kind: "error" }
  | { kind: "ready"; assignment: Assignment };

function stepStatus(key: string, result: CheckResult | null): "passed" | "failed" | "pending" {
  if (!result || result.status !== "ok") return "pending";
  const tests = result.tests.filter((item) => item.step === key);
  if (tests.length === 0) return "pending";
  return tests.every((item) => item.passed) ? "passed" : "failed";
}

function StatementCode({
  info,
  onInsertCode,
}: {
  info: CodeBlockInfo;
  onInsertCode?: (code: string) => void;
}) {
  const [inserted, setInserted] = useState(false);
  return (
    <div className="task-code-block">
      <pre>
        <code>{info.code}</code>
      </pre>
      {onInsertCode && (
        <button
          type="button"
          className="btn-secondary btn-sm task-insert-btn"
          onClick={() => {
            onInsertCode(info.code);
            setInserted(true);
          }}
        >
          {inserted ? t("lab.task.inserted") : t("lab.task.insertCode")}
        </button>
      )}
    </div>
  );
}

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
  onOk,
  onInsertCode,
  helpSlot,
}: {
  code: string;
  getNotebook: () => Notebook;
  /** MON-02: talabaning joriy qadami (yuklanganda va har "Tekshirish"dan keyin). */
  onStep?: (key: string) => void;
  onError?: (error: string) => void;
  /** MON-02 (#565): "Tekshirish" xatosiz ishladi (testlar o'tmagan bo'lsa ham). */
  onOk?: () => void;
  /** UI-10 (#351): topshiriq shartidagi tayyorlash kodini notebook katagiga qo'yish. */
  onInsertCode?: (code: string) => void;
  /** UI-10 (#351): pastki amallar panelidagi "Yordam so'rash" tugmasi. */
  helpSlot?: ReactNode;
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
    return <Skeleton variant="lines" lines={4} />;
  if (state.kind === "none")
    return (
      <>
        <p>{t("lab.task.placeholder")}</p>
        {helpSlot && (
          <div className="lab-action-bar" role="region" aria-label={t("lab.task.actions")}>
            {helpSlot}
          </div>
        )}
      </>
    );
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
      else onOk?.();
    } finally {
      setChecking(false);
    }
  }

  return (
    <div className="assignment-panel">
      <h3>
        {assignment.code}. {assignment.title}
      </h3>
      <p className="badge badge-info">
        {t("lab.task.level", { level: t(`lab.level.${assignment.level}`) })}
      </p>
      <div className="task-statement">
        <Markdown
          text={assignment.statement}
          renderCode={(info) => <StatementCode info={info} onInsertCode={onInsertCode} />}
        />
      </div>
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
        {assignment.steps.map((s) => {
          const st = stepStatus(s.key, result);
          return (
            <li key={s.key} className={`task-step-card task-step-${st}`} data-step-status={st}>
              <span className="task-step-text">
                {s.title} — {t("lab.task.points", { points: s.points })}
              </span>
              <span
                className={`badge ${st === "passed" ? "badge-ok" : st === "failed" ? "badge-bad" : "badge-idle"}`}
                aria-label={t(
                  st === "passed"
                    ? "lab.check.passed"
                    : st === "failed"
                      ? "lab.check.notPassed"
                      : "lab.task.stepPending",
                )}
              >
                {st === "passed" ? "✓" : st === "failed" ? "✗" : "•"}
              </span>
            </li>
          );
        })}
      </ol>
      {tests.length === 0 ? (
        <p className="muted">{t("lab.check.none")}</p>
      ) : (
        <div className="lab-check-status">
          <p className="muted">{t("lab.check.note")}</p>
          {checking && <p role="status">{t("lab.check.running")}</p>}
          {result && <CheckOutput result={result} />}
        </div>
      )}
      {assignment.challenge ? (
        <section className="challenge" aria-label={t("lab.challenge.title")}>
          <h3>{t("lab.challenge.title")}</h3>
          <Markdown
            text={assignment.challenge}
            renderCode={(info) => <StatementCode info={info} onInsertCode={onInsertCode} />}
          />
          <p className="muted">{t("lab.challenge.note")}</p>
        </section>
      ) : (
        assignment.has_challenge && (
          <p className="muted">{t("lab.challenge.locked")}</p>
        )
      )}
      <div className="lab-action-bar" role="region" aria-label={t("lab.task.actions")}>
        {tests.length > 0 && (
          <button
            type="button"
            className="btn-secondary"
            disabled={checking}
            onClick={() => void check()}
          >
            {t("lab.check.button")}
          </button>
        )}
        <SubmitPanel
          code={code}
          getCode={() => notebookCode(getNotebook())}
          onGraded={() => setVersion((v) => v + 1)}
        />
        {helpSlot}
      </div>
    </div>
  );
}
