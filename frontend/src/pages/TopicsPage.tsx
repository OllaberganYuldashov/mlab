import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { showTime } from "../datetime";
import Breadcrumbs from "../Breadcrumbs";
import { type MessageKey, t } from "../i18n";
import { Link } from "../Link";
import { Skeleton } from "../ui";
import { buildTopicBadges, type TopicProgress } from "./topicProgress";

export type LabState = ApiSchema<"LabState">;
type CourseTopics = ApiSchema<"CourseTopics">;

type LabProgress = ApiSchema<"MyLabProgressResponse">;
type MyProgress = ApiSchema<"MyProgress">;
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

/** CNT-02, CNT-12, ACC-01, LAB-05, LAB-12 (#352, #601 D-09): mavzular ro'yxati — holat belgilari va alohida harakat tugmalari. */
export default function TopicsPage({ isStudent = true }: { isStudent?: boolean }) {
  const [data, setData] = useState<CourseTopics | null>(null);
  const [labProgress, setLabProgress] = useState<LabProgress | null>(null);
  const [topicProgress, setTopicProgress] = useState<TopicProgress[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    void (async () => {
      const topicsPromise = api<CourseTopics>("/api/course/topics");
      const labProgPromise = isStudent ? api<LabProgress>("/api/me/labs/progress") : null;
      const topicProgPromise = isStudent ? api<MyProgress>("/api/me/progress") : null;

      const [result, labProg, myProg] = await Promise.all([
        topicsPromise,
        labProgPromise,
        topicProgPromise,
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
      if (labProg?.ok) setLabProgress(labProg.data);
      else setLabProgress(null);
      if (myProg?.ok) setTopicProgress(myProg.data.topics);
      else setTopicProgress(null);
    })();
    return () => {
      active = false;
    };
  }, [isStudent, reload]);

  const labProgressByTopic = new Map(
    (labProgress?.items ?? []).map((item) => [item.topic_code, item]),
  );
  const topicProgressByCode = new Map(
    (topicProgress ?? []).map((item) => [item.code, item]),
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
      {labProgress && labProgress.total > 0 && (
        <section className="card progress-card" aria-label={t("progress.title")}>
          <div className="progress-head">
            <strong>{t("progress.title")}</strong>
            <span className="muted">
              {t("progress.summary", {
                completed: labProgress.completed,
                total: labProgress.total,
                percent: labProgress.percent,
              })}
            </span>
          </div>
          <div
            className="progress-track"
            role="progressbar"
            aria-label={t("progress.title")}
            aria-valuemin={0}
            aria-valuemax={labProgress.total}
            aria-valuenow={labProgress.completed}
          >
            <div className="progress-fill" style={{ width: `${labProgress.percent}%` }} />
          </div>
        </section>
      )}
      {data && (
        <ol className="topic-list">
          {data.topics.map((topic) => {
            const detail = topicProgressByCode.get(topic.code);
            const badges = detail ? buildTopicBadges(detail) : null;
            const legacyLabItem = badges ? null : labProgressByTopic.get(topic.code);
            const hasStatuses = Boolean(
              (badges && badges.length > 0) || legacyLabItem || topic.lab,
            );

            return (
              <li key={topic.code} className="topic-item">
                <div className="topic-row-head">
                  <div className="topic-main">
                    <Link className="topic-link" to={`/topics/${topic.code}`}>
                      {topic.code}. {topic.title}
                    </Link>{" "}
                    <span className="muted">
                      {t("topics.steps", { n: topic.steps })}
                    </span>
                  </div>
                  <div className="topic-actions">
                    <Link
                      className="btn btn-secondary btn-sm"
                      to={`/topics/${topic.code}`}
                    >
                      {t("topics.action.lecture")}
                    </Link>
                    {topic.lab && topic.questions > 0 && (
                      <Link
                        className="btn btn-secondary btn-sm"
                        to={`/topics/${topic.code}/quiz`}
                      >
                        {t("topics.quiz")}
                      </Link>
                    )}
                    {topic.lab?.status === "open" && (
                      <Link
                        className="btn btn-primary btn-sm"
                        to={`/labs/${topic.code}`}
                      >
                        {t("topics.action.lab")}
                      </Link>
                    )}
                  </div>
                </div>
                {hasStatuses && (
                  <div className="topic-statuses">
                    {badges?.map((badge) => (
                      <span
                        key={badge.kind}
                        className={`badge badge-${badge.tone} topic-status-badge`}
                        data-status-kind={badge.kind}
                        data-progress-status={badge.status}
                      >
                        <span aria-hidden="true">{badge.icon}</span>
                        <span>{badge.label}</span>
                      </span>
                    ))}
                    {legacyLabItem && (
                      <span
                        className={PROGRESS_BADGE[legacyLabItem.status]}
                        data-progress-status={legacyLabItem.status}
                      >
                        {t(`progress.status.${legacyLabItem.status}` as MessageKey)}
                      </span>
                    )}
                    {topic.lab && (
                      <span
                        className={`badge badge-${topic.lab.status}`}
                        data-lab-window={topic.lab.status}
                      >
                        {labText(topic.lab)}
                      </span>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ol>
      )}
    </main>
  );
}
