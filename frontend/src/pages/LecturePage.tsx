import { useEffect, useMemo, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import {
  buildGlossaryMap,
  fetchGlossary,
  type GlossaryTerm,
} from "../glossary";
import { GlossaryPopover } from "../GlossaryPopover";
import { t } from "../i18n";
import RunnableCode from "../lab/RunnableCode";
import { Link } from "../Link";
import {
  parseSequenceLock,
  type SequenceLockInfo,
} from "../sequenceLock";
import { SequenceLockedView } from "../SequenceLockedView";
import { Skeleton } from "../ui";
import { usePresence } from "../live/presence";
import VisualBlock from "../visual/VisualBlock";
import type { CodeBlockInfo } from "../markdown";
import { Markdown } from "../Markdown.view";

/** `LectureStepOut.question` OpenAPI'da JSONField (`unknown`) — tezkor savol tuzilmasi shu yerda beriladi. */
interface QuickQuestion {
  question: string;
  options: string[];
  answer: number;
  explain: string;
}

type Step = Omit<ApiSchema<"LectureStepOut">, "question"> & {
  question: QuickQuestion | null;
};

type Lecture = Omit<ApiSchema<"LectureOut">, "steps"> & {
  steps: Step[];
};

const LETTERS = "ABCDEF";
export const LECTURE_PROGRESS_DEBOUNCE_MS = 400;

/** `?step=N` (1-dan boshlanadi) ni 0-indeksga o'giradi; noto'g'ri qiymat -> 0, chegaradan katta -> oxirgi qadam. */
function parseStepIndex(search: string, total?: number): number {
  const raw = new URLSearchParams(search).get("step");
  if (!raw || !/^\d+$/.test(raw.trim())) return 0;
  const num = Number(raw);
  if (!Number.isSafeInteger(num) || num < 1) return 0;
  if (total !== undefined && total > 0) return Math.min(num, total) - 1;
  return num - 1;
}

function buildStepUrl(stepNumber: number): string {
  const url = new URL(window.location.href);
  url.searchParams.set("step", String(stepNumber));
  return `${url.pathname}${url.search}${url.hash}`;
}

function TryBlock({ info, blockId }: { info: CodeBlockInfo; blockId: string }) {
  if (info.language === "visual") return <VisualBlock source={info.code} />;
  if (!info.tryable) {
    return (
      <pre>
        <code>{info.code}</code>
      </pre>
    );
  }
  return (
    <figure className="try-block">
      <figcaption>{t("lecture.try")}</figcaption>
      <RunnableCode code={info.code} blockId={blockId} />
    </figure>
  );
}

/** CNT-02 tezkor savol: baholanmaydi, javob darhol tekshiriladi. */
function QuickQuestionBox({
  question,
  name,
}: {
  question: QuickQuestion;
  name: string;
}) {
  const [chosen, setChosen] = useState<number | null>(null);
  const [checked, setChecked] = useState(false);
  const correct = chosen === question.answer;
  return (
    <fieldset className="quick-question">
      <legend>{question.question}</legend>
      {question.options.map((option, i) => (
        <label key={option} className="option">
          <input
            type="radio"
            name={name}
            checked={chosen === i}
            onChange={() => {
              setChosen(i);
              setChecked(false);
            }}
          />{" "}
          {LETTERS[i]}) {option}
        </label>
      ))}
      <button
        type="button"
        className="btn-secondary"
        disabled={chosen === null}
        onClick={() => setChecked(true)}
      >
        {t("lecture.check")}
      </button>
      {checked && (
        <p
          role="status"
          className={
            correct ? "alert alert-success ok" : "alert alert-error error"
          }
        >
          {correct
            ? t("lecture.correct")
            : t("lecture.wrong", {
                answer: `${LETTERS[question.answer]}) ${question.options[question.answer]}`,
              })}
          {question.explain && ` ${question.explain}`}
        </p>
      )}
    </fieldset>
  );
}

/** CNT-02: ma'ruza qadamlari — oldingi/keyingi qadam, rasm, "O'zing sinab ko'r", tezkor savol. */
export default function LecturePage({
  code,
  isStudent = true,
}: {
  code: string;
  isStudent?: boolean;
}) {
  const [lecture, setLecture] = useState<Lecture | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [locked, setLocked] = useState<SequenceLockInfo | null>(null);
  const [reload, setReload] = useState(0);
  const [index, setIndex] = useState(() => parseStepIndex(window.location.search));
  // #582 (MON-10): talabaning joriy qadami o'qituvchi paneliga.
  usePresence(
    isStudent
      ? { kind: "lecture", topic: code, step: String(index + 1) }
      : null,
  );
  const [glossary, setGlossary] = useState<GlossaryTerm[]>([]);
  const heading = useRef<HTMLHeadingElement>(null);
  const moved = useRef(false);
  const sentProgress = useRef<{ code: string; step: number }>({ code: "", step: 0 });

  useEffect(() => {
    let active = true;
    void (async () => {
      const terms = await fetchGlossary();
      if (active && terms) setGlossary(terms);
    })();
    return () => {
      active = false;
    };
  }, []);

  const glossaryMap = useMemo(() => buildGlossaryMap(glossary), [glossary]);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<Lecture>(
        `/api/course/topics/${encodeURIComponent(code)}/lecture`,
      );
      if (!active) return;
      if (result.ok) {
        setIndex(parseStepIndex(window.location.search, result.data.steps.length));
        setLecture(result.data);
        setLocked(null);
        setError(null);
      } else {
        setIndex(0);
        setLecture(null);
        const lock = parseSequenceLock(result);
        if (lock) {
          setLocked(lock);
          setError(null);
        } else {
          setLocked(null);
          setError(
            result.networkError
              ? t("common.networkError")
              : result.status === 404
                ? t("lecture.notFound")
                : result.status === 403
                  ? t("topics.noAccess")
                  : t("common.unexpectedError"),
          );
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [code, reload]);

  // Brauzer Orqaga/Oldinga (`popstate`) — `?step=N` dan qadamni tiklaydi (CNT-02, #586).
  useEffect(() => {
    if (!lecture) return;
    const totalSteps = lecture.steps.length;
    function onPopState() {
      moved.current = true;
      setIndex(parseStepIndex(window.location.search, totalSteps));
    }
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, [lecture]);

  // Qadam almashganda fokus sarlavhaga — ekran o'quvchi yangi qadamni o'qiydi (NFR-13).
  useEffect(() => {
    if (moved.current) heading.current?.focus();
  }, [index]);

  // CNT-12 (#601): talaba qadamni ko'rganda serverga debounce bilan saqlaydi; oxirgi qadam darhol yuboriladi.
  useEffect(() => {
    if (!isStudent || !lecture || lecture.topic.code !== code) return;
    const totalSteps = lecture.steps.length;
    const stepNumber = index + 1;
    if (totalSteps <= 0 || stepNumber < 1 || stepNumber > totalSteps) return;
    if (
      sentProgress.current.code === code &&
      stepNumber <= sentProgress.current.step
    ) {
      return;
    }

    const send = () => {
      sentProgress.current = { code, step: stepNumber };
      void api<ApiSchema<"LectureProgressOut">>(
        `/api/course/topics/${encodeURIComponent(code)}/lecture/progress`,
        { method: "POST", body: { step: stepNumber } },
      );
    };

    if (stepNumber === totalSteps) {
      send();
      return;
    }

    const timer = window.setTimeout(send, LECTURE_PROGRESS_DEBOUNCE_MS);
    return () => window.clearTimeout(timer);
  }, [code, index, isStudent, lecture]);

  const crumbs = [
    { label: t("nav.home"), to: "/" },
    { label: t("nav.topics"), to: "/topics" },
    { label: code },
  ];

  if (locked) {
    return (
      <main id="main" tabIndex={-1} className="app">
        <Breadcrumbs items={crumbs} />
        <h1>{t("lecture.pageTitle", { code })}</h1>
        <SequenceLockedView lock={locked} currentTopic={code} />
        <p className="links">
          <Link to="/topics">{t("topics.back")}</Link>
        </p>
      </main>
    );
  }
  if (error) {
    return (
      <main id="main" tabIndex={-1} className="app">
        <Breadcrumbs items={crumbs} />
        <h1>{t("lecture.pageTitle", { code })}</h1>
        <div role="alert" className="alert alert-error error">
          <p>{error}</p>
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => {
              setError(null);
              setReload((n) => n + 1);
            }}
          >
            {t("common.retry")}
          </button>
        </div>
        <p className="links">
          <Link to="/topics">{t("topics.back")}</Link>
        </p>
      </main>
    );
  }
  if (!lecture) {
    return (
      <main id="main" tabIndex={-1} className="app">
        <Breadcrumbs items={crumbs} />
        <h1>{t("lecture.pageTitle", { code })}</h1>
        <Skeleton variant="card" lines={5} />
      </main>
    );
  }
  const step = lecture.steps[index];
  const total = lecture.steps.length;
  const go = (next: number) => {
    if (next < 0 || next >= total || next === index) return;
    moved.current = true;
    setIndex(next);
    window.history.pushState(null, "", buildStepUrl(next + 1));
  };

  return (
    <main id="main" tabIndex={-1} className="app lecture">
      <Breadcrumbs items={crumbs} />
      <h1>
        {lecture.topic.code}. {lecture.title}
      </h1>
      <p className="badge badge-info" aria-live="polite">
        {t("lecture.progress", { n: index + 1, total })}
      </p>
      {step && (
        <article className="card lecture-step" aria-labelledby="step-title">
          <h2 id="step-title" tabIndex={-1} ref={heading}>
            {step.title}
          </h2>
          <div className="lecture-body">
            <Markdown
              key={`${code}-${step.order}`}
              text={step.body}
              renderCode={(info, blockIndex) => (
                <TryBlock
                  key={`${code}-${step.order}-${blockIndex}`}
                  blockId={`${code}-s${step.order}-b${blockIndex}`}
                  info={info}
                />
              )}
              renderGlossaryTerm={(label, target, key) => {
                const entry = glossaryMap.get(target.toLowerCase());
                return entry ? (
                  <GlossaryPopover key={key} label={label} entry={entry} />
                ) : (
                  label
                );
              }}
            />
          </div>
          {step.question && (
            <QuickQuestionBox
              key={`q-${code}-${step.order}`}
              question={step.question}
              name={`q-${code}-${step.order}`}
            />
          )}
        </article>
      )}
      <nav className="step-nav" aria-label={t("lecture.nav")}>
        <button
          type="button"
          className="btn-secondary"
          disabled={index === 0}
          onClick={() => go(index - 1)}
        >
          {t("lecture.prev")}
        </button>
        {index < total - 1 ? (
          <button
            type="button"
            className="btn-primary"
            onClick={() => go(index + 1)}
          >
            {t("lecture.next")}
          </button>
        ) : lecture.next ? (
          <Link className="btn btn-primary" to={`/topics/${lecture.next}`}>
            {t("lecture.nextTopic", { code: lecture.next })}
          </Link>
        ) : (
          <span className="muted">{t("lecture.end")}</span>
        )}
      </nav>
      {index === total - 1 && isStudent && (
        <div className="lecture-finish">
          <Link className="btn btn-primary" to={`/labs/${code}`}>
            {t("lecture.goLab")}
          </Link>
          <Link className="btn btn-secondary" to={`/topics/${code}/quiz`}>
            {t("topics.quiz")}
          </Link>
          <Link className="btn btn-secondary" to={`/labs/${code}/independent`}>
            {t("independent.link")}
          </Link>
        </div>
      )}
    </main>
  );
}
