import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import { showTime } from "../datetime";
import Breadcrumbs from "../Breadcrumbs";
import { type MessageKey, t } from "../i18n";
import { Link } from "../Link";
import { LockIcon } from "../SequenceLockedView";
import { Skeleton } from "../ui";
import { buildTopicBadges, type TopicProgress } from "./topicProgress";

export type LabState = ApiSchema<"LabState">;
type CourseTopics = ApiSchema<"CourseTopics">;

type LabProgress = ApiSchema<"MyLabProgressResponse">;
type MyProgress = ApiSchema<"MyProgress">;
type ProgressStatus = LabProgress["items"][number]["status"];
type Section = ApiSchema<"Section">;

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

/** CNT-02, CNT-12, ACC-01, ACC-13, LAB-05, LAB-12 (#352, #601 D-09, #603): mavzular ro'yxati — holat belgilari, qulflar va alohida harakat tugmalari. */
export default function TopicsPage({ isStudent = true }: { isStudent?: boolean }) {
  const [data, setData] = useState<CourseTopics | null>(null);
  const [labProgress, setLabProgress] = useState<LabProgress | null>(null);
  const [topicProgress, setTopicProgress] = useState<TopicProgress[] | null>(null);
  const [sections, setSections] = useState<Section[]>([]);
  const [selectedSectionId, setSelectedSectionId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<CourseTopics>("/api/course/topics");
      if (!active) return;
      if (!result.ok) {
        setError(
          result.networkError
            ? t("common.networkError")
            : result.status === 403
              ? t("topics.noAccess")
              : t("common.unexpectedError"),
        );
        return;
      }
      setData(result.data);
      setError(null);
      // AGR-10 (#604): xodim (o'qituvchi/admin) o'z guruhlarini yuklaydi — "Talaba kabi sinab ko'rish" uchun.
      if (!isStudent) {
        const secRes = await api<ApiSchema<"PaginatedSectionList">>("/api/sections");
        if (!active) return;
        const list = secRes.ok && Array.isArray(secRes.data?.results) ? secRes.data.results : [];
        setSections(list);
        setSelectedSectionId((prev) =>
          prev !== null && list.some((s) => s.id === prev) ? prev : (list[0]?.id ?? null),
        );
        return;
      }
      // #596 (NFR-12): progressni faqat kursi ochiq talaba so'raydi (o'qituvchi yoki a'zo emas — 403 yo'q).
      const [labProg, myProg] = await Promise.all([
        api<LabProgress>("/api/me/labs/progress"),
        api<MyProgress>("/api/me/progress"),
      ]);
      if (!active) return;
      setLabProgress(labProg.ok ? labProg.data : null);
      setTopicProgress(
        myProg.ok && Array.isArray(myProg.data?.topics) ? myProg.data.topics : null,
      );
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
      {!isStudent && sections.length > 1 && selectedSectionId !== null && (
        <div className="card topics-preview-bar">
          <label htmlFor="topics-preview-section">
            {t("preview.sectionSelect")}
          </label>
          <select
            id="topics-preview-section"
            value={String(selectedSectionId)}
            onChange={(e) => setSelectedSectionId(Number(e.target.value))}
          >
            {sections.map((sec) => (
              <option key={sec.id} value={sec.id}>
                {sec.name}
              </option>
            ))}
          </select>
        </div>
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
            // ACC-13 (#603): qulflangan bosqichga havola o'rniga qulf belgisi va sababi.
            const topicLocked = Boolean(detail?.locked || detail?.locks?.topic);
            const labLock = detail?.locks?.lab ?? null;
            const quizLock = detail?.locks?.quiz ?? null;
            const reasons = collectLockReasons(detail);

            return (
              <li
                key={topic.code}
                className={
                  topicLocked ? "topic-item topic-item-locked" : "topic-item"
                }
                data-locked={topicLocked ? "true" : undefined}
              >
                <div className="topic-row-head">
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
                  <div className="topic-actions">
                    <Link
                      className="btn btn-secondary btn-sm"
                      to={`/topics/${topic.code}`}
                    >
                      {t("topics.action.lecture")}
                    </Link>
                    {isStudent && topic.lab && topic.questions > 0 && !quizLock && (
                      <Link
                        className="btn btn-secondary btn-sm"
                        to={`/topics/${topic.code}/quiz`}
                      >
                        {t("topics.quiz")}
                      </Link>
                    )}
                    {isStudent && topic.lab?.status === "open" && !labLock && (
                      <Link
                        className="btn btn-primary btn-sm"
                        to={`/labs/${topic.code}`}
                      >
                        {t("topics.action.lab")}
                      </Link>
                    )}
                    {!isStudent && selectedSectionId !== null && (
                      <>
                        {topic.questions > 0 && (
                          <Link
                            className="btn btn-secondary btn-sm"
                            to={`/sections/${selectedSectionId}/preview/topics/${topic.code}/quiz`}
                          >
                            {t("preview.tryQuiz")}
                          </Link>
                        )}
                        <Link
                          className="btn btn-primary btn-sm"
                          to={`/sections/${selectedSectionId}/preview/labs/${topic.code}`}
                        >
                          {t("preview.tryLab")}
                        </Link>
                      </>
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
                      ) : (
                        <span
                          className={`badge badge-${topic.lab.status}`}
                          data-lab-window={topic.lab.status}
                        >
                          {labText(topic.lab)}
                        </span>
                      ))}
                    {topic.lab && topic.questions > 0 && quizLock && (
                      <span
                        className="badge badge-locked"
                        data-lock-stage="quiz"
                        title={quizLock.detail}
                      >
                        <LockIcon size={14} />
                        {t("sequence.quizLocked")}
                      </span>
                    )}
                  </div>
                )}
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
