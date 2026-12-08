/** RPT-05 (I5-15, #314): "Mening ma'lumotlarim" sahifasi — ko'rish (`GET /api/me/data`) va JSON eksport (`GET /api/me/data/export`). */
import { type ReactNode, useCallback, useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { showTime } from "../datetime";
import { type MessageKey, t } from "../i18n";

export type MyData = ApiSchema<"MyData">;

type Role = ApiSchema<"RoleEnum">;
type MembershipStatus = ApiSchema<"StatusEnum">;
type WorkKind = ApiSchema<"WorkKindEnum">;
type SubmissionStatus = ApiSchema<"SubmissionOutStatusEnum">;
type SubmissionPolicy = ApiSchema<"SubmissionPolicyEnum">;
type Understanding = ApiSchema<"UnderstandingEnum">;
type ChatScope = ApiSchema<"ScopeEnum">;
type TutorMode = ApiSchema<"TutorStatusOutModeEnum">;
type TutorOutcome = ApiSchema<"OutcomeEnum">;
type ScoreComponentKey = ApiSchema<"KeyEnum">;

const ROLE_KEY: Record<Role, MessageKey> = {
  student: "role.student",
  instructor: "role.instructor",
  admin: "role.admin",
  super_admin: "role.super_admin",
};

const MEMBERSHIP_STATUS_KEY: Record<MembershipStatus, MessageKey> = {
  pending: "myData.membership.pending",
  approved: "myData.membership.approved",
  rejected: "myData.membership.rejected",
  removed: "myData.membership.removed",
};

const MEMBERSHIP_BADGE: Record<MembershipStatus, string> = {
  pending: "badge badge-warn",
  approved: "badge badge-ok",
  rejected: "badge badge-bad",
  removed: "badge badge-idle",
};

const WORK_KIND_KEY: Record<WorkKind, MessageKey> = {
  lab: "myData.workKind.lab",
  independent: "myData.workKind.independent",
};

const SUBMISSION_STATUS_KEY: Record<SubmissionStatus, MessageKey> = {
  queued: "lab.submit.state.queued",
  running: "lab.submit.state.running",
  done: "lab.submit.state.done",
  error: "lab.submit.state.error",
};

const POLICY_KEY: Record<SubmissionPolicy, MessageKey> = {
  on_time: "myData.policy.on_time",
  late: "myData.policy.late",
  practice: "myData.policy.practice",
};

const UNDERSTANDING_KEY: Record<Understanding, MessageKey> = {
  none: "myData.understanding.none",
  pending: "myData.understanding.pending",
  passed: "myData.understanding.passed",
  failed: "myData.understanding.failed",
};

const SCOPE_KEY: Record<ChatScope, MessageKey> = {
  section: "myData.scope.section",
  direct: "myData.scope.direct",
  lab: "myData.scope.lab",
};

const AI_MODE_KEY: Record<TutorMode, MessageKey> = {
  off: "ai.off",
  guide: "ai.guide",
  explain: "ai.explain",
  full: "ai.full",
};

const OUTCOME_KEY: Record<TutorOutcome, MessageKey> = {
  ok: "myData.outcome.ok",
  unavailable: "myData.outcome.unavailable",
};

const SCORE_KEY: Record<ScoreComponentKey, MessageKey> = {
  practical: "score.component.practical",
  independent: "score.component.independent",
  knowledge: "score.component.knowledge",
  activity: "score.component.activity",
};

function formatDuration(seconds: number): string {
  const safe = Math.max(0, Math.floor(seconds));
  if (safe < 60) return t("myData.duration.sec", { s: safe });
  const totalMinutes = Math.floor(safe / 60);
  if (totalMinutes < 60) return t("myData.duration.min", { m: totalMinutes });
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  return t("myData.duration.hm", { h: hours, m: minutes });
}

function deviceLabel(device: string, browser: string, os: string): string {
  const parts = [device, browser, os].filter((p) => p.trim() !== "");
  return parts.length > 0 ? parts.join(" · ") : "—";
}

function parseFilename(header: string | null): string {
  if (header) {
    const match = /filename="?([^";]+)"?/i.exec(header);
    if (match?.[1]) return match[1];
  }
  const today = new Date().toISOString().slice(0, 10);
  return `mlab-malumotlarim-${today}.json`;
}

function DataSection({
  id,
  title,
  total,
  children,
}: {
  id: string;
  title: string;
  total?: number;
  children: ReactNode;
}) {
  return (
    <section className="card section-panel" aria-labelledby={`mydata-${id}`}>
      <div className="mydata-section-head">
        <h2 id={`mydata-${id}`}>{title}</h2>
        {total !== undefined && (
          <span className="badge badge-info">{t("myData.total", { n: total })}</span>
        )}
      </div>
      {children}
    </section>
  );
}

export default function MyDataPage() {
  const [data, setData] = useState<MyData | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    const res = await api<MyData>("/api/me/data");
    if (res.ok) {
      setData(res.data);
    } else {
      setLoadError(res.networkError ? t("common.networkError") : t("myData.loadFailed"));
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    let active = true;
    void (async () => {
      const res = await api<MyData>("/api/me/data");
      if (!active) return;
      if (res.ok) {
        setData(res.data);
        setLoadError(null);
      } else {
        setLoadError(res.networkError ? t("common.networkError") : t("myData.loadFailed"));
      }
      setLoading(false);
    })();
    return () => {
      active = false;
    };
  }, []);

  async function downloadExport() {
    setExporting(true);
    setExportError(null);
    try {
      const response = await fetch("/api/me/data/export", {
        method: "GET",
        credentials: "same-origin",
        headers: { Accept: "application/json" },
      });
      if (response.status === 429) {
        setExportError(t("myData.exportRateLimited"));
        return;
      }
      if (!response.ok) {
        setExportError(t("myData.exportFailed"));
        return;
      }
      const text = await response.text();
      const blob = new Blob([text], { type: "application/json;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = parseFilename(response.headers.get("Content-Disposition"));
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setExportError(t("common.networkError"));
    } finally {
      setExporting(false);
    }
  }

  return (
    <main className="app">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("myData.title") },
        ]}
      />

      <div className="section-header">
        <div className="section-header-row">
          <div>
            <h1>{t("myData.title")}</h1>
            <p className="muted">{t("myData.subtitle")}</p>
            {data && (
              <p className="muted">
                {t("myData.generatedAt", { time: showTime(data.export.generated_at) })}
                {data.export.view_limit !== null && (
                  <> · {t("myData.viewLimitNote", { limit: data.export.view_limit })}</>
                )}
              </p>
            )}
          </div>
          <button
            type="button"
            className="btn-primary"
            onClick={() => void downloadExport()}
            disabled={exporting || loading}
          >
            {exporting ? t("myData.downloading") : t("myData.download")}
          </button>
        </div>
      </div>

      {exportError && (
        <p role="alert" className="alert alert-error">
          {exportError}
        </p>
      )}

      {loadError && (
        <div role="alert" className="alert alert-error mydata-alert-row">
          <span>{loadError}</span>
          <button type="button" className="btn-secondary btn-sm" onClick={() => void loadData()}>
            {t("common.retry")}
          </button>
        </div>
      )}

      {loading && !data && !loadError && <p role="status">{t("common.loading")}</p>}

      {data && (
        <>
          <DataSection id="account" title={t("myData.section.account")}>
            <dl className="mydata-kv">
              <div>
                <dt>{t("field.fullName")}</dt>
                <dd>{data.account.full_name}</dd>
              </div>
              <div>
                <dt>{t("field.hemisId")}</dt>
                <dd>{data.account.hemis_id}</dd>
              </div>
              <div>
                <dt>{t("myData.field.role")}</dt>
                <dd>{t(ROLE_KEY[data.account.role])}</dd>
              </div>
              <div>
                <dt>{t("field.direction")}</dt>
                <dd>{data.account.direction ?? "—"}</dd>
              </div>
              <div>
                <dt>{t("myData.field.dateJoined")}</dt>
                <dd>{showTime(data.account.date_joined)}</dd>
              </div>
              <div>
                <dt>{t("myData.field.lastLogin")}</dt>
                <dd>{showTime(data.account.last_login)}</dd>
              </div>
              <div>
                <dt>{t("myData.field.email")}</dt>
                <dd>{data.profile.email || "—"}</dd>
              </div>
              <div>
                <dt>{t("myData.field.phone")}</dt>
                <dd>{data.profile.phone || "—"}</dd>
              </div>
              <div>
                <dt>{t("myData.field.bio")}</dt>
                <dd>{data.profile.bio || "—"}</dd>
              </div>
            </dl>
          </DataSection>

          <DataSection
            id="consents"
            title={t("myData.section.consents")}
            total={data.consents.total}
          >
            {data.consents.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <div className="compact-table-wrap">
                <table className="table table-compact">
                  <thead>
                    <tr>
                      <th>{t("myData.col.policyVersion")}</th>
                      <th>{t("myData.col.acceptedAt")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.consents.items.map((item, idx) => (
                      <tr key={`${item.policy_version}-${item.accepted_at}-${idx}`}>
                        <td>{item.policy_version}</td>
                        <td>{showTime(item.accepted_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </DataSection>

          <DataSection
            id="memberships"
            title={t("myData.section.memberships")}
            total={data.memberships.total}
          >
            {data.memberships.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <div className="compact-table-wrap">
                <table className="table table-compact">
                  <thead>
                    <tr>
                      <th>{t("myData.col.course")}</th>
                      <th>{t("myData.col.section")}</th>
                      <th>{t("myData.col.status")}</th>
                      <th>{t("myData.col.requestedAt")}</th>
                      <th>{t("myData.col.decidedAt")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.memberships.items.map((item, idx) => (
                      <tr key={`${item.section}-${item.requested_at}-${idx}`}>
                        <td>{item.course}</td>
                        <td>{item.section}</td>
                        <td>
                          <span className={MEMBERSHIP_BADGE[item.status]}>
                            {t(MEMBERSHIP_STATUS_KEY[item.status])}
                          </span>
                        </td>
                        <td>{showTime(item.requested_at)}</td>
                        <td>{showTime(item.decided_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </DataSection>

          <DataSection
            id="scores"
            title={t("myData.section.scores")}
            total={data.results.final_grades.total}
          >
            {data.results.score ? (
              <div>
                <p className="mydata-score-total">
                  {t("score.total")}:{" "}
                  {t("score.of", {
                    points: data.results.score.total,
                    max: data.results.score.max,
                  })}
                </p>
                {data.results.score.confirmed && (
                  <p className="alert alert-info">
                    {t("myData.scores.confirmed", {
                      score: data.results.score.confirmed.score,
                      time: showTime(data.results.score.confirmed.confirmed_at),
                    })}
                  </p>
                )}
                <dl className="mydata-kv">
                  {data.results.score.components.map((comp) => (
                    <div key={comp.key}>
                      <dt>{t(SCORE_KEY[comp.key])}</dt>
                      <dd>
                        {comp.available
                          ? `${t("score.of", { points: comp.points, max: comp.weight })} (${comp.percent}%)`
                          : t("score.notAvailable")}
                      </dd>
                    </div>
                  ))}
                </dl>
              </div>
            ) : (
              <p className="muted">{t("myData.scores.empty")}</p>
            )}

            {data.results.final_grades.items.length > 0 && (
              <div className="subsection">
                <h3>{t("myData.scores.finalGrades")}</h3>
                <div className="compact-table-wrap">
                  <table className="table table-compact">
                    <thead>
                      <tr>
                        <th>{t("myData.col.course")}</th>
                        <th>{t("myData.col.section")}</th>
                        <th>{t("myData.col.recommended")}</th>
                        <th>{t("myData.col.confirmed")}</th>
                        <th>{t("myData.col.reason")}</th>
                        <th>{t("myData.col.confirmedAt")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.results.final_grades.items.map((grade, idx) => (
                        <tr key={`${grade.course}-${grade.section}-${idx}`}>
                          <td>{grade.course}</td>
                          <td>{grade.section}</td>
                          <td>{grade.recommended_score ?? "—"}</td>
                          <td>{grade.confirmed_score ?? "—"}</td>
                          <td className="mydata-text-cell">{grade.reason || "—"}</td>
                          <td>{showTime(grade.confirmed_at)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </DataSection>

          <DataSection
            id="quizzes"
            title={t("myData.section.quizzes")}
            total={data.results.quizzes.total}
          >
            {data.results.quizzes.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <div className="compact-table-wrap">
                <table className="table table-compact">
                  <thead>
                    <tr>
                      <th>{t("myData.col.topic")}</th>
                      <th>{t("myData.col.attempt")}</th>
                      <th>{t("myData.col.score")}</th>
                      <th>{t("myData.col.startedAt")}</th>
                      <th>{t("myData.col.submittedAt")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.quizzes.items.map((quiz, idx) => (
                      <tr key={`${quiz.topic}-${quiz.number}-${idx}`}>
                        <td>{quiz.topic}</td>
                        <td>{quiz.number}</td>
                        <td>
                          {quiz.score !== null ? `${quiz.score} / ${quiz.max_score}` : `— / ${quiz.max_score}`}
                        </td>
                        <td>{showTime(quiz.started_at)}</td>
                        <td>{showTime(quiz.submitted_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </DataSection>

          <DataSection
            id="submissions"
            title={t("myData.section.submissions")}
            total={data.results.submissions.total}
          >
            {data.results.submissions.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <div className="compact-table-wrap">
                <table className="table table-compact">
                  <thead>
                    <tr>
                      <th>{t("myData.col.assignment")}</th>
                      <th>{t("myData.col.kind")}</th>
                      <th>{t("myData.col.status")}</th>
                      <th>{t("myData.col.score")}</th>
                      <th>{t("myData.col.policy")}</th>
                      <th>{t("myData.col.understanding")}</th>
                      <th>{t("myData.col.createdAt")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.submissions.items.map((sub, idx) => (
                      <tr key={`${sub.assignment}-${sub.created_at}-${idx}`}>
                        <td>
                          {sub.assignment} — {sub.title}
                        </td>
                        <td>{t(WORK_KIND_KEY[sub.kind])}</td>
                        <td>{t(SUBMISSION_STATUS_KEY[sub.status])}</td>
                        <td>{sub.final_score ?? (sub.score !== null ? String(sub.score) : "—")}</td>
                        <td>{t(POLICY_KEY[sub.policy])}</td>
                        <td>{t(UNDERSTANDING_KEY[sub.understanding])}</td>
                        <td>{showTime(sub.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </DataSection>

          <DataSection
            id="works"
            title={t("myData.section.works")}
            total={data.lab_works.total + data.dataset_works.total}
          >
            {data.lab_works.items.length === 0 && data.dataset_works.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <>
                {data.lab_works.items.length > 0 && (
                  <div>
                    <h3>{t("myData.works.labs", { n: data.lab_works.total })}</h3>
                    <div className="compact-table-wrap">
                      <table className="table table-compact">
                        <thead>
                          <tr>
                            <th>{t("myData.col.section")}</th>
                            <th>{t("myData.col.topic")}</th>
                            <th>{t("myData.col.version")}</th>
                            <th>{t("myData.col.savedAt")}</th>
                          </tr>
                        </thead>
                        <tbody>
                          {data.lab_works.items.map((work, idx) => (
                            <tr key={`${work.section}-${work.topic}-${work.version}-${idx}`}>
                              <td>{work.section}</td>
                              <td>{work.topic}</td>
                              <td>{work.version}</td>
                              <td>{showTime(work.saved_at)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
                {data.dataset_works.items.length > 0 && (
                  <div className={data.lab_works.items.length > 0 ? "subsection" : undefined}>
                    <h3>{t("myData.works.datasets", { n: data.dataset_works.total })}</h3>
                    <div className="compact-table-wrap">
                      <table className="table table-compact">
                        <thead>
                          <tr>
                            <th>{t("myData.col.dataset")}</th>
                            <th>{t("myData.col.version")}</th>
                            <th>{t("myData.col.savedAt")}</th>
                          </tr>
                        </thead>
                        <tbody>
                          {data.dataset_works.items.map((work, idx) => (
                            <tr key={`${work.dataset}-${work.version}-${idx}`}>
                              <td>{work.dataset}</td>
                              <td>{work.version}</td>
                              <td>{showTime(work.saved_at)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            )}
          </DataSection>

          <DataSection
            id="sessions"
            title={t("myData.section.sessions")}
            total={data.activity.sessions.total}
          >
            <p className="muted">
              {t("myData.activity.summary", {
                events: data.activity.events.total,
                labEvents: data.activity.lab_events.total,
              })}
            </p>
            {data.activity.sessions.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <div className="compact-table-wrap">
                <table className="table table-compact">
                  <thead>
                    <tr>
                      <th>{t("myData.col.startedAt")}</th>
                      <th>{t("myData.col.lastSeen")}</th>
                      <th>{t("myData.col.duration")}</th>
                      <th>{t("myData.col.device")}</th>
                      <th>{t("myData.col.ip")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.activity.sessions.items.map((session) => (
                      <tr key={session.id}>
                        <td>{showTime(session.started_at)}</td>
                        <td>{showTime(session.last_seen_at)}</td>
                        <td>{formatDuration(session.online_seconds)}</td>
                        <td>{deviceLabel(session.device, session.browser, session.os)}</td>
                        <td>{session.ip ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </DataSection>

          <DataSection
            id="chat"
            title={t("myData.section.chat")}
            total={data.chat_messages.total + data.instructor_messages.total}
          >
            {data.chat_messages.items.length === 0 && data.instructor_messages.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <>
                {data.chat_messages.items.length > 0 && (
                  <div className="compact-table-wrap">
                    <table className="table table-compact">
                      <thead>
                        <tr>
                          <th>{t("myData.col.section")}</th>
                          <th>{t("myData.col.scope")}</th>
                          <th>{t("myData.col.topic")}</th>
                          <th>{t("myData.col.text")}</th>
                          <th>{t("myData.col.date")}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.chat_messages.items.map((msg, idx) => (
                          <tr key={`${msg.section}-${msg.created_at}-${idx}`}>
                            <td>{msg.section}</td>
                            <td>{t(SCOPE_KEY[msg.scope])}</td>
                            <td>{msg.topic ?? "—"}</td>
                            <td className="mydata-text-cell">
                              {msg.deleted_at
                                ? t("chat.deleted")
                                : msg.text || (msg.has_image ? t("myData.chat.hasImage") : "—")}
                              {!msg.deleted_at && msg.text && msg.has_image && (
                                <span className="muted"> ({t("myData.chat.hasImage")})</span>
                              )}
                            </td>
                            <td>{showTime(msg.created_at)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {data.instructor_messages.items.length > 0 && (
                  <div className={data.chat_messages.items.length > 0 ? "subsection" : undefined}>
                    <h3>{t("myData.chat.instructorTitle", { n: data.instructor_messages.total })}</h3>
                    <div className="compact-table-wrap">
                      <table className="table table-compact">
                        <thead>
                          <tr>
                            <th>{t("myData.col.section")}</th>
                            <th>{t("myData.col.topic")}</th>
                            <th>{t("myData.col.text")}</th>
                            <th>{t("myData.col.date")}</th>
                          </tr>
                        </thead>
                        <tbody>
                          {data.instructor_messages.items.map((msg, idx) => (
                            <tr key={`${msg.section}-${msg.created_at}-${idx}`}>
                              <td>{msg.section}</td>
                              <td>{msg.topic ?? "—"}</td>
                              <td className="mydata-text-cell">{msg.text}</td>
                              <td>{showTime(msg.created_at)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            )}
          </DataSection>

          <DataSection
            id="tutor"
            title={t("myData.section.tutor")}
            total={data.tutor_requests.total}
          >
            {data.tutor_requests.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <div className="compact-table-wrap">
                <table className="table table-compact">
                  <thead>
                    <tr>
                      <th>{t("myData.col.topic")}</th>
                      <th>{t("myData.col.mode")}</th>
                      <th>{t("myData.col.question")}</th>
                      <th>{t("myData.col.answer")}</th>
                      <th>{t("myData.col.outcome")}</th>
                      <th>{t("myData.col.date")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.tutor_requests.items.map((req, idx) => (
                      <tr key={`${req.created_at}-${idx}`}>
                        <td>{req.topic ?? "—"}</td>
                        <td>{t(AI_MODE_KEY[req.mode])}</td>
                        <td className="mydata-text-cell">{req.question || "—"}</td>
                        <td className="mydata-text-cell">{req.answer || "—"}</td>
                        <td>{t(OUTCOME_KEY[req.outcome])}</td>
                        <td>{showTime(req.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </DataSection>
        </>
      )}
    </main>
  );
}
