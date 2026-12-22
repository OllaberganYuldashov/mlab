/** CNT-12, LAB-12, ACC-05, NFR-12 (#602, D-09): alohida /labs sahifasi — holat, ball, muddat, "Ochish". */
import { useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { Link } from "../Link";
import {
  formatScore,
  isLabCompleted,
  normalizeLabStatus,
  type LabProgress,
  type LabWorkStatus,
  type MyProgress,
} from "../studentContinue";
import { EmptyState, ErrorState, Skeleton } from "../ui";

type CourseTopics = ApiSchema<"CourseTopics">;
type LabState = ApiSchema<"LabState">;

interface LabRow {
  code: string;
  assignmentCode: string | null;
  title: string;
  order: number;
  workStatus: LabWorkStatus;
  completed: boolean;
  score: string | null;
  window: LabState | null;
}

const STATUS_META: Record<
  LabWorkStatus,
  { icon: string; badgeClass: string; key: "labs.status.submitted" | "labs.status.in_progress" | "labs.status.not_started" }
> = {
  submitted: { icon: "✓", badgeClass: "badge badge-info", key: "labs.status.submitted" },
  in_progress: { icon: "◔", badgeClass: "badge badge-warn", key: "labs.status.in_progress" },
  not_started: { icon: "○", badgeClass: "badge badge-idle", key: "labs.status.not_started" },
};

function mergeLabs(
  course: CourseTopics,
  labProgress: LabProgress | null,
  topicProgress: MyProgress | null,
  isStudent: boolean,
): LabRow[] {
  const topicsByCode = new Map(course.topics.map((topic) => [topic.code, topic]));
  const topicProgByCode = new Map(
    (topicProgress?.topics ?? []).map((topic) => [topic.code, topic]),
  );

  if (isStudent && labProgress && labProgress.items.length > 0) {
    return labProgress.items
      .map((item, idx) => {
        const topic = topicsByCode.get(item.topic_code);
        const tp = topicProgByCode.get(item.topic_code);
        const rawScore = item.best_score ?? tp?.lab?.score ?? null;
        return {
          code: item.topic_code,
          assignmentCode: item.assignment_code || null,
          title: item.title || topic?.title || item.topic_code,
          order: topic?.order ?? idx + 1,
          workStatus: normalizeLabStatus(item.status),
          completed: isLabCompleted(item.status, rawScore),
          score: formatScore(rawScore),
          window: topic?.lab ?? null,
        };
      })
      .sort((a, b) => a.order - b.order);
  }

  if (isStudent && topicProgress && topicProgress.topics.some((tp) => tp.lab !== null)) {
    return topicProgress.topics
      .filter((tp) => tp.lab !== null)
      .map((tp) => {
        const topic = topicsByCode.get(tp.code);
        const rawScore = tp.lab?.score ?? null;
        return {
          code: tp.code,
          assignmentCode: null,
          title: tp.title,
          order: tp.order,
          workStatus: normalizeLabStatus(tp.lab?.status),
          completed: isLabCompleted(tp.lab?.status, rawScore),
          score: formatScore(rawScore),
          window: topic?.lab ?? null,
        };
      })
      .sort((a, b) => a.order - b.order);
  }

  const source = isStudent
    ? course.topics.filter((topic) => topic.lab !== null)
    : course.topics;

  return [...source]
    .sort((a, b) => a.order - b.order)
    .map((topic) => ({
      code: topic.code,
      assignmentCode: null,
      title: topic.title,
      order: topic.order,
      workStatus: "not_started" as const,
      completed: false,
      score: null,
      window: topic.lab,
    }));
}

function WindowCell({ state }: { state: LabState | null }) {
  if (!state || state.status === "closed") {
    return (
      <span className="badge badge-closed">
        <span aria-hidden="true">✕</span> {t("labs.window.closed")}
      </span>
    );
  }
  if (state.status === "open") {
    return (
      <div className="labs-window-cell">
        <span className="badge badge-open">
          <span aria-hidden="true">●</span> {t("labs.window.open")}
        </span>
        <span className="labs-deadline-text">
          {state.closes_at
            ? t("labs.deadline", { time: showTime(state.closes_at) })
            : t("labs.noDeadline")}
        </span>
      </div>
    );
  }
  return (
    <div className="labs-window-cell">
      <span className="badge badge-upcoming">
        <span aria-hidden="true">◷</span> {t("labs.window.upcoming")}
      </span>
      {state.opens_at && (
        <span className="labs-deadline-text">
          {t("labs.opensAt", { time: showTime(state.opens_at) })}
        </span>
      )}
    </div>
  );
}

function LabsTable({
  rows,
  isStudent,
}: {
  rows: LabRow[];
  isStudent: boolean;
}) {
  return (
    <div className="compact-table-wrap">
      <table className="table table-compact labs-table">
        <thead>
          <tr>
            <th scope="col">{t("labs.col.lab")}</th>
            {isStudent && <th scope="col">{t("labs.col.window")}</th>}
            {isStudent && <th scope="col">{t("labs.col.status")}</th>}
            {isStudent && <th scope="col">{t("labs.col.score")}</th>}
            <th scope="col">{t("labs.col.action")}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const meta = STATUS_META[row.workStatus];
            const statusClass = row.completed ? "badge badge-ok" : meta.badgeClass;
            const isOpen = row.window?.status === "open";
            return (
              <tr key={row.code}>
                <th scope="row" className="labs-title-cell">
                  <span className="labs-code">{row.code}</span>
                  {row.assignmentCode && (
                    <span className="badge badge-idle labs-assign-code">
                      {row.assignmentCode}
                    </span>
                  )}{" "}
                  <span>{row.title}</span>
                </th>
                {isStudent && (
                  <td>
                    <WindowCell state={row.window} />
                  </td>
                )}
                {isStudent && (
                  <td>
                    <span
                      className={statusClass}
                      data-lab-status={row.workStatus}
                    >
                      <span aria-hidden="true">{meta.icon}</span>{" "}
                      {t(meta.key)}
                    </span>
                  </td>
                )}
                {isStudent && (
                  <td className="labs-score-cell">
                    {row.score !== null
                      ? t("labs.score", { score: row.score })
                      : t("labs.noScore")}
                  </td>
                )}
                <td>
                  <Link
                    className={
                      isOpen
                        ? "btn btn-primary btn-sm"
                        : "btn btn-secondary btn-sm"
                    }
                    to={isStudent ? `/labs/${row.code}` : `/topics/${row.code}`}
                  >
                    {t("labs.open")}
                  </Link>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

type LoadError = { kind: "forbidden" | "retryable"; message: string };

export default function LabsPage({ isStudent = true }: { isStudent?: boolean }) {
  const [course, setCourse] = useState<CourseTopics | null>(null);
  const [labProgress, setLabProgress] = useState<LabProgress | null>(null);
  const [topicProgress, setTopicProgress] = useState<MyProgress | null>(null);
  const [error, setError] = useState<LoadError | null>(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    void (async () => {
      const topicsRes = await api<CourseTopics>("/api/course/topics");
      if (!active) return;
      if (!topicsRes.ok) {
        setCourse(null);
        setError(
          topicsRes.networkError
            ? { kind: "retryable", message: t("common.networkError") }
            : topicsRes.status === 403
              ? { kind: "forbidden", message: t("topics.noAccess") }
              : { kind: "retryable", message: t("common.unexpectedError") },
        );
        return;
      }
      // #596 (NFR-12): progressni faqat kursi ochiq talaba so'raydi (a'zo emas — 403 yo'q).
      const [labProgRes, progRes] = isStudent
        ? await Promise.all([
            api<LabProgress>("/api/me/labs/progress"),
            api<MyProgress>("/api/me/progress"),
          ])
        : [null, null];
      if (!active) return;
      setError(null);
      setCourse(topicsRes.data);
      if (labProgRes?.ok && Array.isArray(labProgRes.data?.items)) {
        setLabProgress(labProgRes.data);
      } else {
        setLabProgress(null);
      }
      if (progRes?.ok && Array.isArray(progRes.data?.topics)) {
        setTopicProgress(progRes.data);
      } else {
        setTopicProgress(null);
      }
    })();
    return () => {
      active = false;
    };
  }, [isStudent, reload]);

  const rows = course ? mergeLabs(course, labProgress, topicProgress, isStudent) : [];
  const openRows = rows.filter((row) => row.window?.status === "open");
  const otherRows = rows.filter((row) => row.window?.status !== "open");

  return (
    <main id="main" tabIndex={-1} className="app">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("nav.labs") },
        ]}
      />
      <h1>{t("labs.title")}</h1>
      <p className="status">{t("labs.subtitle")}</p>

      {error && error.kind === "forbidden" && (
        <ErrorState
          title={t("labs.noAccessTitle")}
          description={error.message}
          action={{ label: t("notFound.back"), to: "/" }}
        />
      )}
      {error && error.kind === "retryable" && (
        <ErrorState
          title={t("labs.errorTitle")}
          description={error.message}
          action={{
            label: t("common.retry"),
            onClick: () => {
              setError(null);
              setReload((n) => n + 1);
            },
          }}
        />
      )}

      {!course && !error && <Skeleton variant="table" lines={5} />}

      {course && isStudent && labProgress && labProgress.total > 0 && (
        <section
          className="card progress-card"
          aria-label={t("progress.title")}
        >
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
            <div
              className="progress-fill"
              style={{ width: `${labProgress.percent}%` }}
            />
          </div>
        </section>
      )}

      {course && rows.length === 0 && (
        <EmptyState
          title={t("labs.emptyTitle")}
          description={t("labs.emptyHint")}
          action={{ label: t("nav.topics"), to: "/topics" }}
        />
      )}

      {course && openRows.length > 0 && (
        <section
          className="card section-panel"
          aria-labelledby="labs-open-title"
        >
          <h2 id="labs-open-title">{t("labs.openSection")}</h2>
          <LabsTable rows={openRows} isStudent={isStudent} />
        </section>
      )}

      {course && otherRows.length > 0 && (
        <section
          className="card section-panel"
          aria-labelledby="labs-other-title"
        >
          <h2 id="labs-other-title">
            {isStudent ? t("labs.otherSection") : t("labs.title")}
          </h2>
          <LabsTable rows={otherRows} isStudent={isStudent} />
        </section>
      )}
    </main>
  );
}
