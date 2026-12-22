import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema, type Me } from "../api";
import AnnouncementsPanel from "../chat/AnnouncementsPanel";
import ChatPanel from "../chat/ChatPanel";
import { showTime } from "../datetime";
import { MyRankLoader } from "../gamification/MyRankCard";
import { t } from "../i18n";
import { Link } from "../Link";
import {
  formatScore,
  isLabCompleted,
  normalizeLabStatus,
  resolveContinueTarget,
  type ContinueTarget,
  type LabProgress,
  type LabWorkStatus,
  type MyProgress,
  type NextWindowData,
} from "../studentContinue";
import { formatLeft } from "../time";
import { Skeleton } from "../ui";
import { subscribeStudentSocket } from "../ws/studentSocket";

/** `MyMembership.status` OpenAPI'da `string` — `StatusEnum` ga toraytiriladi (`t("membership.*")`). */
type Membership = Omit<ApiSchema<"MyMembership">, "status"> & {
  status: ApiSchema<"StatusEnum">;
};

interface CompactLabItem {
  code: string;
  title: string;
  status: LabWorkStatus;
  completed: boolean;
  score: string | null;
}

const COMPACT_LABS_LIMIT = 6;

const STATUS_BADGE: Record<
  LabWorkStatus,
  { icon: string; className: string; key: "labs.status.submitted" | "labs.status.in_progress" | "labs.status.not_started" }
> = {
  submitted: { icon: "✓", className: "badge badge-info", key: "labs.status.submitted" },
  in_progress: { icon: "◔", className: "badge badge-warn", key: "labs.status.in_progress" },
  not_started: { icon: "○", className: "badge badge-idle", key: "labs.status.not_started" },
};

function continueSubtitle(target: ContinueTarget): string {
  switch (target.kind) {
    case "open_lab":
      return t("studentHome.continue.openLab");
    case "lecture_step":
      return t("studentHome.continue.lectureStep", {
        step: target.step,
        total: target.total,
      });
    case "in_progress_lab":
      return t("studentHome.continue.inProgressLab");
    case "next_topic":
      return t("studentHome.continue.nextTopic");
    case "next_lab":
      return t("studentHome.continue.nextLab");
    case "topics":
      return t("studentHome.continue.startCourse");
  }
}

function buildClosedLabs(
  openCodes: Set<string>,
  labProgress: LabProgress | null,
  topicProgress: MyProgress | null,
): { items: CompactLabItem[]; totalCount: number } {
  const all: CompactLabItem[] = [];
  if (labProgress && labProgress.items.length > 0) {
    const tpMap = new Map(
      (topicProgress?.topics ?? []).map((tp) => [tp.code, tp]),
    );
    for (const item of labProgress.items) {
      if (openCodes.has(item.topic_code)) continue;
      const rawScore = item.best_score ?? tpMap.get(item.topic_code)?.lab?.score ?? null;
      all.push({
        code: item.topic_code,
        title: item.title,
        status: normalizeLabStatus(item.status),
        completed: isLabCompleted(item.status, rawScore),
        score: formatScore(rawScore),
      });
    }
  } else if (topicProgress && topicProgress.topics.length > 0) {
    for (const tp of topicProgress.topics) {
      if (!tp.lab || openCodes.has(tp.code)) continue;
      all.push({
        code: tp.code,
        title: tp.title,
        status: normalizeLabStatus(tp.lab.status),
        completed: isLabCompleted(tp.lab.status, tp.lab.score),
        score: formatScore(tp.lab.score),
      });
    }
  }

  // Jarayonda / topshirilgan laboratoriyalar birinchi ko'rinsin (ixcham ro'yxat).
  const rank: Record<LabWorkStatus, number> = {
    in_progress: 0,
    submitted: 1,
    not_started: 2,
  };
  const ordered = [...all].sort((a, b) => rank[a.status] - rank[b.status]);
  return {
    items: ordered.slice(0, COMPACT_LABS_LIMIT),
    totalCount: all.length,
  };
}

/** CNT-12, ACC-05 (D-03, #602): talaba bosh sahifasi — "Davom ettirish" kartasi, ochiq/yopiq lablar va guruh. */
export default function StudentHome({ me }: { me?: Me }) {
  const [membership, setMembership] = useState<Membership | null | undefined>(
    undefined,
  );
  const [windows, setWindows] = useState<NextWindowData | null>(null);
  const [progress, setProgress] = useState<LabProgress | null>(null);
  const [topicProgress, setTopicProgress] = useState<MyProgress | null>(null);
  const [offset, setOffset] = useState(0); // server - mijoz (ms)
  const [now, setNow] = useState(() => Date.now());

  const loadWindows = useCallback(async () => {
    const result = await api<NextWindowData>("/api/me/next-window");
    if (result.ok) {
      setWindows(result.data);
      setOffset(new Date(result.data.server_time).getTime() - Date.now());
    }
  }, []);

  useEffect(() => {
    let active = true;
    void (async () => {
      const result = await api<{ membership: Membership | null }>(
        "/api/me/membership",
      );
      if (!active) return;
      setMembership(result.ok ? result.data.membership : null);
      if (result.ok && result.data.membership?.status === "approved") {
        const [, labProg, prog] = await Promise.all([
          loadWindows(),
          api<LabProgress>("/api/me/labs/progress"),
          api<MyProgress>("/api/me/progress"),
        ]);
        if (!active) return;
        if (labProg.ok && Array.isArray(labProg.data?.items)) {
          setProgress(labProg.data);
        }
        if (prog.ok && Array.isArray(prog.data?.topics)) {
          setTopicProgress(prog.data);
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [loadWindows]);

  // Real vaqt: umumiy /ws/student ulanishi orqali oyna o'zgarsa qayta so'raymiz.
  useEffect(() => {
    if (membership?.status !== "approved") return;
    return subscribeStudentSocket((data) => {
      if (data.type === "window.changed") void loadWindows();
    });
  }, [membership, loadWindows]);

  // Har soniya: qolgan vaqtni yangilash; rejalashtirilgan ochilish lahzasi kelsa holatni qayta so'rash.
  const opensAtRef = useRef<number | null>(null);
  const offsetRef = useRef(0);
  const refetchedFor = useRef<number | null>(null);
  useEffect(() => {
    const id = setInterval(() => {
      const current = Date.now();
      setNow(current);
      const opensAt = opensAtRef.current;
      if (
        opensAt !== null &&
        current + offsetRef.current >= opensAt &&
        refetchedFor.current !== opensAt
      ) {
        refetchedFor.current = opensAt;
        void loadWindows();
      }
    }, 1000);
    return () => clearInterval(id);
  }, [loadWindows]);

  const serverNow = now + offset;
  const next = windows?.next ?? null;
  const opensAt = next?.state.opens_at
    ? new Date(next.state.opens_at).getTime()
    : null;
  const opensIn = opensAt !== null ? opensAt - serverNow : null;
  useEffect(() => {
    opensAtRef.current = opensAt;
    offsetRef.current = offset;
  }, [opensAt, offset]);

  const heading = me
    ? t("app.greeting", { name: me.full_name })
    : t("home.title");

  if (membership === undefined) {
    return (
      <div className="student-home">
        <h1 className="student-home-heading">{heading}</h1>
        <Skeleton variant="card" lines={3} />
      </div>
    );
  }

  const isApproved = membership?.status === "approved";
  const target = isApproved
    ? resolveContinueTarget(windows, topicProgress, progress)
    : null;

  const openWindows = windows?.open ?? [];
  const openCodes = new Set(openWindows.map((w) => w.topic.code));
  const labItemsByCode = new Map(
    (progress?.items ?? []).map((item) => [item.topic_code, item]),
  );
  const topicProgByCode = new Map(
    (topicProgress?.topics ?? []).map((tp) => [tp.code, tp]),
  );
  const closedLabs = isApproved
    ? buildClosedLabs(openCodes, progress, topicProgress)
    : { items: [], totalCount: 0 };

  const totalTopics = topicProgress?.topics.length ?? 0;
  const completedLectures =
    topicProgress?.topics.filter((tp) => tp.lecture.completed).length ?? 0;
  const totalLabsCount =
    progress?.total ??
    topicProgress?.topics.filter((tp) => tp.lab !== null).length ??
    openWindows.length + closedLabs.totalCount;

  return (
    <div className="student-home">
      <h1 className="student-home-heading">{heading}</h1>

      {isApproved && target && (
        <section
          className="card student-continue"
          aria-labelledby="student-continue-title"
        >
          <div className="student-continue-head">
            <div>
              <h2 id="student-continue-title">
                {t("studentHome.continue.title")}
              </h2>
              <p className="student-continue-context">
                {continueSubtitle(target)}
              </p>
              {target.kind !== "topics" && (
                <p className="student-continue-target">
                  {target.code}. {target.title}
                </p>
              )}
              {target.kind === "open_lab" && target.closesAt && (
                <p className="student-continue-meta">
                  {t("studentHome.continue.deadline", {
                    time: showTime(target.closesAt),
                  })}
                </p>
              )}
              {target.kind !== "open_lab" &&
                next?.state.opens_at &&
                opensIn !== null &&
                opensIn > 0 && (
                  <p className="student-continue-meta">
                    {t("studentHome.continue.nextWindow", {
                      topic: `${next.topic.code}. ${next.topic.title}`,
                      time: showTime(next.state.opens_at),
                    })}
                  </p>
                )}
            </div>
            <div className="student-continue-actions">
              <Link className="btn btn-primary" to={target.to}>
                {t("studentHome.continue.cta")}
              </Link>
            </div>
          </div>

          {(progress && progress.total > 0) || totalTopics > 0 ? (
            <div
              className="progress-box"
              role="region"
              aria-label={t("progress.title")}
            >
              {progress && progress.total > 0 && (
                <>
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
                    <div
                      className="progress-fill"
                      style={{ width: `${progress.percent}%` }}
                    />
                  </div>
                </>
              )}
              {totalTopics > 0 && (
                <p className="student-continue-meta">
                  {t("studentHome.topicsProgress", {
                    done: completedLectures,
                    total: totalTopics,
                  })}
                </p>
              )}
            </div>
          ) : null}

          <div className="links student-continue-links">
            <Link className="btn btn-secondary btn-sm" to="/topics">
              {t("nav.topics")}
            </Link>
            <Link className="btn btn-secondary btn-sm" to="/labs">
              {t("nav.labs")}
            </Link>
            <Link className="btn btn-secondary btn-sm" to="/my-scores">
              {t("score.title")}
            </Link>
          </div>
        </section>
      )}

      <section className="card student-group" aria-labelledby="my-group">
        <h2 id="my-group">{t("membership.title")}</h2>
        {membership === null ? (
          <p className="status">{t("membership.none")}</p>
        ) : (
          <p>
            {t(`membership.${membership.status}`, {
              section: membership.section,
              instructor: membership.instructor,
            })}
          </p>
        )}
        {!isApproved && (
          <p className="links">
            <Link className="btn btn-primary" to="/topics">
              {t("nav.topics")}
            </Link>
          </p>
        )}

        {isApproved && windows && (
          <div className="student-labs">
            <div className="student-labs-head">
              <h3>{t("studentHome.labs.openTitle")}</h3>
              <Link to="/labs">{t("studentHome.labs.viewAll")}</Link>
            </div>
            <p className="sr-only" aria-live="polite">
              {openWindows.length > 0
                ? t("lab.open", {
                    topic: openWindows
                      .map((w) => `${w.topic.code} ${w.topic.title}`)
                      .join(", "),
                  })
                : ""}
            </p>
            {openWindows.length > 0 && (
              <ul className="cards">
                {openWindows.map((w) => {
                  const lp = labItemsByCode.get(w.topic.code);
                  const tpLab = topicProgByCode.get(w.topic.code)?.lab;
                  const rawStatus = lp?.status ?? tpLab?.status;
                  const rawScore = lp?.best_score ?? tpLab?.score ?? null;
                  const workStatus = rawStatus
                    ? normalizeLabStatus(rawStatus)
                    : null;
                  const formattedScore = formatScore(rawScore);
                  const badge = workStatus ? STATUS_BADGE[workStatus] : null;
                  const completed = isLabCompleted(rawStatus, rawScore);
                  return (
                    <li key={w.topic.code} className="card lab-card">
                      <p className="lab-card-title">
                        <span className="badge badge-open">
                          {t("topics.lab.open")}
                        </span>{" "}
                        <Link to={`/labs/${w.topic.code}`}>
                          {w.topic.code} {w.topic.title}
                        </Link>
                      </p>
                      {(badge || formattedScore !== null) && (
                        <p className="lab-card-status">
                          {badge && (
                            <span
                              className={
                                completed ? "badge badge-ok" : badge.className
                              }
                            >
                              <span aria-hidden="true">{badge.icon}</span>{" "}
                              {t(badge.key)}
                            </span>
                          )}
                          {formattedScore !== null && (
                            <span className="muted">
                              {t("labs.score", { score: formattedScore })}
                            </span>
                          )}
                        </p>
                      )}
                      {w.state.closes_at && (
                        <p className="muted">
                          {t("lab.closesIn", {
                            time: formatLeft(
                              new Date(w.state.closes_at).getTime() - serverNow,
                            ),
                          })}
                        </p>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}
            {next && opensIn !== null && opensIn > 0 && (
              <p className="alert alert-info">
                {t("lab.next", {
                  topic: `${next.topic.code} ${next.topic.title}`,
                  time: formatLeft(opensIn),
                })}
              </p>
            )}
            {openWindows.length === 0 && !next && (
              <p className="status">{t("lab.none")}</p>
            )}
          </div>
        )}

        {isApproved && closedLabs.items.length > 0 && (
          <div className="student-labs-other">
            <div className="student-labs-head">
              <h3>{t("studentHome.labs.otherTitle")}</h3>
              {totalLabsCount > 0 && (
                <Link to="/labs">
                  {t("studentHome.labs.allLink", { count: totalLabsCount })}
                </Link>
              )}
            </div>
            <ul className="compact-labs-list">
              {closedLabs.items.map((item) => {
                const badge = STATUS_BADGE[item.status];
                return (
                  <li key={item.code} className="compact-lab-row">
                    <Link
                      className="compact-lab-link"
                      to={`/labs/${item.code}`}
                    >
                      {item.code}. {item.title}
                    </Link>
                    <span className="compact-lab-meta">
                      <span
                        className={
                          item.completed ? "badge badge-ok" : badge.className
                        }
                      >
                        <span aria-hidden="true">{badge.icon}</span>{" "}
                        {t(badge.key)}
                      </span>
                      {item.score !== null && (
                        <span className="compact-lab-score">
                          {t("labs.score", { score: item.score })}
                        </span>
                      )}
                    </span>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
      </section>

      {isApproved && (
        <>
          {typeof membership.section_id === "number" && (
            <MyRankLoader sectionId={membership.section_id} />
          )}
          <AnnouncementsPanel
            url="/api/me/announcements"
            socketPath="/ws/student"
          />
          <ChatPanel
            url="/api/me/chat"
            socketPath="/ws/student"
            recipientsUrl="/api/me/chat/recipients"
            proctored={openWindows.some((w) => w.proctored)}
            fullChatLink="/chat"
          />
        </>
      )}
    </div>
  );
}
