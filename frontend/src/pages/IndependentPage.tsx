/**
 * ACC-10, AGR-07, GRD-01 (#593): talabaning mustaqil topshiriq sahifasi — shart, muddat (Asia/Tashkent),
 * kod muharriri, ko'rinadigan testlar, topshirish (sandbox navbati), natija va urinishlar tarixi.
 * Mustaqil topshiriq lab oynasi yopiq bo'lsa ham ochiq (ACC-01); muddat o'tgach — `independent_closed`.
 * Yashirin testlar brauzerga kelmaydi: faqat API bergan `visible_test` ko'rsatiladi.
 */
import { useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { showTime } from "../datetime";
import { t } from "../i18n";
import CodeEditor from "../lab/CodeEditor";
import SubmitPanel from "../lab/SubmitPanel";
import { Link } from "../Link";
import { Markdown } from "../Markdown.view";
import {
  parseSequenceLock,
  type SequenceLockInfo,
} from "../sequenceLock";
import { SequenceLockedView } from "../SequenceLockedView";
import { LAB_DRAFT_PREFIX } from "../storageKeys";
import { errorText } from "./errorText";

export type Independent = ApiSchema<"MyIndependentOut">;

type State =
  | { kind: "loading" }
  | { kind: "ready"; task: Independent }
  | { kind: "none" }
  | { kind: "locked"; lock: SequenceLockInfo }
  | { kind: "error"; message: string };

/** Qoralama `LAB_DRAFT_PREFIX` da — chiqishda `clearLabDrafts` uni ham o'chiradi (umumiy kompyuter). */
const draftKey = (code: string) => `${LAB_DRAFT_PREFIX}independent:${code}`;

function readDraft(code: string): string {
  try {
    return window.localStorage.getItem(draftKey(code)) ?? "";
  } catch {
    return "";
  }
}

function writeDraft(code: string, value: string): void {
  try {
    window.localStorage.setItem(draftKey(code), value);
  } catch {
    // localStorage yo'q (yashirin rejim) — qoralama faqat sahifada qoladi.
  }
}

function DeadlineLine({ task }: { task: Independent }) {
  if (task.policy === "closed")
    return (
      <p role="alert" className="alert alert-warn" data-policy="closed">
        {t("independent.closed")}
        {task.due_at && (
          <> {t("independent.dueWas", { time: showTime(task.due_at) })}</>
        )}
      </p>
    );
  return (
    <p className="independent-deadline" data-policy={task.policy}>
      {task.due_at
        ? t("independent.due", { time: showTime(task.due_at) })
        : t("independent.noDue")}
      {task.policy === "late" && (
        <>
          {" "}
          <span className="badge badge-warn">
            {t("independent.late", { percent: task.late_penalty_percent })}
          </span>
        </>
      )}
      {task.policy === "practice" && (
        <>
          {" "}
          <span className="badge badge-info">{t("independent.practice")}</span>
        </>
      )}
    </p>
  );
}

export default function IndependentPage({ code }: { code: string }) {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [reload, setReload] = useState(0);
  // Muharrir boshlang'ich qiymatni bir marta oladi; keyingi qiymatlar ref'da (render'da o'qilmaydi).
  const [initial] = useState(() => readDraft(code));
  const source = useRef(initial);

  useEffect(() => {
    let active = true;
    void api<Independent>(`/api/labs/${code}/independent`).then((res) => {
      if (!active) return;
      if (res.ok) setState({ kind: "ready", task: res.data });
      else if (res.status === 404) setState({ kind: "none" });
      else {
        const lock = parseSequenceLock(res);
        if (lock) setState({ kind: "locked", lock });
        else
          setState({
            kind: "error",
            message: res.networkError
              ? t("common.networkError")
              : res.status === 403
                ? errorText(res.data) || t("topics.noAccess")
                : t("common.unexpectedError"),
          });
      }
    });
    return () => {
      active = false;
    };
  }, [code, reload]);

  const task = state.kind === "ready" ? state.task : null;
  return (
    <main className="app independent">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("nav.topics"), to: "/topics" },
          { label: code, to: `/topics/${code}` },
          { label: t("independent.nav") },
        ]}
      />
      <h1>
        {task
          ? t("independent.titleWith", { code: task.code, title: task.title })
          : t("independent.title")}
      </h1>
      {state.kind === "loading" && <p role="status">{t("common.loading")}</p>}
      {state.kind === "none" && (
        <section className="card">
          <p role="status">{t("independent.none")}</p>
          <p className="links">
            <Link to={`/topics/${code}`}>{t("independent.backTopic")}</Link>
          </p>
        </section>
      )}
      {state.kind === "locked" && (
        <SequenceLockedView lock={state.lock} currentTopic={code} />
      )}
      {state.kind === "error" && (
        <div role="alert" className="alert alert-error error">
          <p>{state.message}</p>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => {
              setState({ kind: "loading" });
              setReload((n) => n + 1);
            }}
          >
            {t("common.retry")}
          </button>
        </div>
      )}
      {task && (
        <>
          <section
            className="card independent-task"
            aria-label={t("independent.statement")}
          >
            <DeadlineLine task={task} />
            <div className="task-statement">
              <Markdown text={task.statement} />
            </div>
            <ol className="task-steps">
              {task.steps.map((s) => (
                <li key={s.key} className="task-step-card">
                  <span className="task-step-text">
                    {s.title} — {t("lab.task.points", { points: s.points })}
                  </span>
                  {s.visible_test !== null && (
                    <details className="independent-visible-test">
                      <summary>{t("independent.visibleTest")}</summary>
                      <pre>
                        <code>{s.visible_test}</code>
                      </pre>
                    </details>
                  )}
                </li>
              ))}
            </ol>
            <p className="muted">{t("independent.hiddenNote")}</p>
          </section>
          <section
            className="card independent-editor"
            aria-label={t("independent.code")}
          >
            <h2>{t("independent.code")}</h2>
            <CodeEditor
              value={initial}
              language="python"
              label={t("independent.code")}
              readOnly={task.policy === "closed"}
              onChange={(value) => {
                source.current = value;
                writeDraft(code, value);
              }}
              onRun={() => undefined}
            />
            <div
              className="lab-action-bar"
              role="region"
              aria-label={t("lab.task.actions")}
            >
              <SubmitPanel
                code={code}
                target="independent"
                disabled={task.policy === "closed"}
                getCode={() => source.current}
                onClosed={() =>
                  setState({
                    kind: "ready",
                    task: { ...task, policy: "closed" },
                  })
                }
              />
            </div>
          </section>
        </>
      )}
    </main>
  );
}
