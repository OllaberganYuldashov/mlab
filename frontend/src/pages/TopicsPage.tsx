import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { showTime } from "../datetime";
import Breadcrumbs from "../Breadcrumbs";
import { type MessageKey, t } from "../i18n";
import { Link } from "../Link";
import { LockIcon } from "../SequenceLockedView";
import { Skeleton } from "../ui";

export type LabState = ApiSchema<"LabState">;
type CourseTopics = ApiSchema<"CourseTopics">;
type MyProgress = ApiSchema<"MyProgress">;
type TopicProgress = ApiSchema<"TopicProgress">;

type LabProgress = ApiSchema<"MyLabProgressResponse">;
type ProgressStatus = LabProgress["items"][number]["status"];

const PROGRESS_BADGE: Record<ProgressStatus, string> = {
  completed: "badge badge-ok",
  submitted: "badge badge-info",
  in_progress: "badge badge-warn",
  not_started: "badge badge-idle",
};

function labText(lab: LabState): string {
  if (lab.status === "open") return t("topics.lab.open");
  if (lab.status === "upcoming" && lab.opens_at)
    return t("topics.lab.upcoming", { time: showTime(lab.opens_at) });
  return t("topics.lab.closed");
}

function collectLockReasons(tp: TopicProgress | undefined): string[] {
  if (!tp) return [];
  const seen = new Set<string>();
  const out: string[] = [];
  const add = (text: string | null | undefined) => {
    const trimmed = text?.trim();
    if (trimmed && !seen.has(trimmed)) {
      seen.add(trimmed);
      out.push(trimmed);
    }
  };
  if (tp.locked || tp.locks?.topic) {
    add(tp.lock_reason ?? tp.locks?.topic?.detail ?? t("sequence.locked"));
    return out;
  }
  if (tp.locks?.lab) add(tp.locks.lab.detail);
  if (tp.locks?.quiz) add(tp.locks.quiz.detail);
  return out;
}

/** CNT-02, ACC-01, ACC-13 (#603), LAB-05 (#352): mavzular ro'yxati — ma'ruzalar, lab holati, progress va qulflar. */
export default function TopicsPage({
  isStudent = true,
}: {
  isStudent?: boolean;
}) {
  const [data, setData] = useState<CourseTopics | null>(null);
  const [progress, setProgress] = useState<LabProgress | null>(null);
  const [topicProgress, setTopicProgress] = useState<MyProgress | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    void (async () => {
      const [result, prog, seqProg] = await Promise.all([
        api<CourseTopics>("/api/course/topics"),
        api<LabProgress>("/api/me/labs/progress"),
        isStudent ? api<MyProgress>("/api/me/progress") : Promise.resolve(null),
      ]);
      if (!active) return;
      if (result.ok) {
        setData(result.data);
        setError(null);
      } else {
        setError(
          result.networkError
            ? t("common.networkError")
            : result.status === 403
              ? t("topics.noAccess")
              : t("common.unexpectedError"),
        );
      }
      if (prog.ok) setProgress(prog.data);
      if (seqProg && seqProg.ok && Array.isArray(seqProg.data?.topics)) {
        setTopicProgress(seqProg.data);
      } else {
        setTopicProgress(null);
      }
    })();
    return () => {
      active = false;
    };
  }, [reload, isStudent]);

  const progressByTopic = new Map(
    (progress?.items ?? []).map((item) => [item.topic_code, item]),
  );
  const locksByTopic = new Map(
    (topicProgress?.topics ?? []).map((item) => [item.code, item]),
  );

  return (
    <main id="main" tabIndex={-1} className="app">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("nav.topics") },
        ]}
      />
      <h1>{data ? data.course.title : t("topics.title")}</h1>
      <p className="links">
        <Link to="/datasets">{t("datasets.title")}</Link>
      </p>
      {error && (
        <div role="alert" className="alert alert-error">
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
      )}
      {!data && !error && <Skeleton variant="lines" lines={6} />}
      {progress && progress.total > 0 && (
        <section className="card progress-card" aria-label={t("progress.title")}>
          <div className="progress-head">
            <strong>{t("progress.title")}</strong>
            <span className="muted">
              {t("progress.summary", {
                completed: progress.completed,
                total: progress.total,
                percent: progress.percent,
              })}
            </span>
          </div>
          <div
            className="progress-track"
            role="progressbar"
            aria-label={t("progress.title")}
            aria-valuemin={0}
            aria-valuemax={progress.total}
            aria-valuenow={progress.completed}
          >
            <div className="progress-fill" style={{ width: `${progress.percent}%` }} />
          </div>
        </section>
      )}
      {data && (
        <ol className="topic-list">
          {data.topics.map((topic) => {
            const item = progressByTopic.get(topic.code);
            const tp = locksByTopic.get(topic.code);
            const topicLocked = Boolean(tp?.locked || tp?.locks?.topic);
            const labLock = tp?.locks?.lab ?? null;
            const quizLock = tp?.locks?.quiz ?? null;
            const reasons = collectLockReasons(tp);
            return (
              <li
                key={topic.code}
                className={
                  topicLocked ? "topic-item topic-item-locked" : "topic-item"
                }
                data-locked={topicLocked ? "true" : undefined}
              >
                <div className="topic-main">
                  <Link className="topic-link" to={`/topics/${topic.code}`}>
                    {topic.code}. {topic.title}
                  </Link>{" "}
                  <span className="muted">
                    {t("topics.steps", { n: topic.steps })}
                  </span>
                  {topicLocked && (
                    <span
                      className="badge badge-locked"
                      data-lock-stage="topic"
                    >
                      <LockIcon size={14} />
                      {t("sequence.locked")}
                    </span>
                  )}
                </div>
                <div className="topic-meta">
                  {item && (
                    <span
                      className={PROGRESS_BADGE[item.status]}
                      data-progress-status={item.status}
                    >
                      {t(`progress.status.${item.status}` as MessageKey)}
                    </span>
                  )}
                  {topic.lab &&
                    (labLock ? (
                      <span
                        className="badge badge-locked"
                        data-lock-stage="lab"
                        title={labLock.detail}
                      >
                        <LockIcon size={14} />
                        {t("sequence.labLocked")}
                      </span>
                    ) : topic.lab.status === "open" ? (
                      <Link
                        to={`/labs/${topic.code}`}
                        className="badge badge-open"
                      >
                        {labText(topic.lab)}
                      </Link>
                    ) : (
                      <span className={`badge badge-${topic.lab.status}`}>
                        {labText(topic.lab)}
                      </span>
                    ))}
                  {topic.lab &&
                    topic.questions > 0 &&
                    (quizLock ? (
                      <span
                        className="badge badge-locked"
                        data-lock-stage="quiz"
                        title={quizLock.detail}
                      >
                        <LockIcon size={14} />
                        {t("sequence.quizLocked")}
                      </span>
                    ) : (
                      <Link
                        className="btn btn-secondary btn-sm"
                        to={`/topics/${topic.code}/quiz`}
                      >
                        {t("topics.quiz")}
                      </Link>
                    ))}
                </div>
                {reasons.map((reason) => (
                  <p key={reason} className="topic-lock-reason">
                    <LockIcon size={14} />
                    <span>{reason}</span>
                  </p>
                ))}
              </li>
            );
          })}
        </ol>
      )}
    </main>
  );
}
