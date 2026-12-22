/** RPT-05 (I5-15, #314; #567, #599): "Mening ma'lumotlarim" — 5 bo'lim (`GET /api/me/data`), JSON eksport yo'q. */
import { type ReactNode, useCallback, useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { Link } from "../Link";
import { showTime } from "../datetime";
import { type MessageKey, t } from "../i18n";
import { Skeleton } from "../ui";

export type MyData = ApiSchema<"MyData">;

type Role = ApiSchema<"RoleEnum">;
type MembershipStatus = ApiSchema<"StatusEnum">;
type WorkKind = ApiSchema<"WorkKindEnum">;
type SubmissionStatus = ApiSchema<"SubmissionOutStatusEnum">;
type SubmissionPolicy = ApiSchema<"SubmissionPolicyEnum">;
type Understanding = ApiSchema<"UnderstandingEnum">;
type ScoreComponentKey = ApiSchema<"KeyEnum">;
type ActivityKind = MyData["activity"]["active_time"]["items"][number]["kind"];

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

const SCORE_KEY: Record<ScoreComponentKey, MessageKey> = {
  practical: "score.component.practical",
  independent: "score.component.independent",
  knowledge: "score.component.knowledge",
  activity: "score.component.activity",
};

const ACTIVE_KIND_KEY: Record<ActivityKind, MessageKey> = {
  lecture: "myData.active.lecture",
  lab: "myData.active.lab",
  quiz: "myData.active.quiz",
  other: "myData.active.other",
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

  return (
    <main id="main" tabIndex={-1} className="app">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("myData.title") },
        ]}
      />

      <div className="section-header">
        <h1>{t("myData.title")}</h1>
        <p className="muted">{t("myData.subtitle")}</p>
      </div>

      {loadError && (
        <div role="alert" className="alert alert-error mydata-alert-row">
          <span>{loadError}</span>
          <button type="button" className="btn-secondary btn-sm" onClick={() => void loadData()}>
            {t("common.retry")}
          </button>
        </div>
      )}

      {loading && !data && !loadError && <Skeleton variant="card" lines={5} />}

      {data && (
        <>
          <DataSection id="profile" title={t("myData.section.account")}>
            <dl className="mydata-kv">
              <div>
                <dt>{t("field.fullName")}</dt>
                <dd>{data.profile.account.full_name}</dd>
              </div>
              <div>
                <dt>{t("field.hemisId")}</dt>
                <dd>{data.profile.account.hemis_id}</dd>
              </div>
              <div>
                <dt>{t("myData.field.role")}</dt>
                <dd>{t(ROLE_KEY[data.profile.account.role])}</dd>
              </div>
              <div>
                <dt>{t("field.direction")}</dt>
                <dd>{data.profile.account.direction ?? "—"}</dd>
              </div>
              <div>
                <dt>{t("myData.field.dateJoined")}</dt>
                <dd>{showTime(data.profile.account.date_joined)}</dd>
              </div>
              <div>
                <dt>{t("myData.field.lastLogin")}</dt>
                <dd>{showTime(data.profile.account.last_login)}</dd>
              </div>
              <div>
                <dt>{t("myData.field.email")}</dt>
                <dd>{data.profile.contacts.email || "—"}</dd>
              </div>
              <div>
                <dt>{t("myData.field.phone")}</dt>
                <dd>{data.profile.contacts.phone || "—"}</dd>
              </div>
              <div>
                <dt>{t("myData.field.bio")}</dt>
                <dd>{data.profile.contacts.bio || "—"}</dd>
              </div>
            </dl>
            {data.profile.consents.items.length > 0 && (
              <div className="subsection">
                <h3>{t("myData.consents.title", { n: data.profile.consents.total })}</h3>
                <div className="compact-table-wrap">
                  <table className="table table-compact">
                    <thead>
                      <tr>
                        <th>{t("myData.col.policyVersion")}</th>
                        <th>{t("myData.col.acceptedAt")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.profile.consents.items.map((item, idx) => (
                        <tr key={`${item.policy_version}-${item.accepted_at}-${idx}`}>
                          <td>{item.policy_version}</td>
                          <td>{showTime(item.accepted_at)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </DataSection>

          <DataSection
            id="membership"
            title={t("myData.section.memberships")}
            total={data.membership.total}
          >
            {data.membership.items.length === 0 ? (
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
                    {data.membership.items.map((item, idx) => (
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

          <DataSection id="scores" title={t("myData.section.scores")}>
            {data.scores.score ? (
              <div>
                <p className="mydata-score-total">
                  {t("score.total")}:{" "}
                  {t("score.of", {
                    points: data.scores.score.total,
                    max: data.scores.score.max,
                  })}
                </p>
                {data.scores.score.confirmed && (
                  <p className="alert alert-info">
                    {t("myData.scores.confirmed", {
                      score: data.scores.score.confirmed.score,
                      time: showTime(data.scores.score.confirmed.confirmed_at),
                    })}
                  </p>
                )}
                <dl className="mydata-kv">
                  {data.scores.score.components.map((comp) => (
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

            {data.scores.final_grades.items.length > 0 && (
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
                      {data.scores.final_grades.items.map((grade, idx) => (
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

            {data.scores.quizzes.items.length > 0 && (
              <div className="subsection">
                <h3>{t("myData.scores.quizzes", { n: data.scores.quizzes.total })}</h3>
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
                      {data.scores.quizzes.items.map((quiz, idx) => (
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
              </div>
            )}

            {data.scores.submissions.items.length > 0 && (
              <div className="subsection">
                <h3>{t("myData.scores.submissions", { n: data.scores.submissions.total })}</h3>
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
                      {data.scores.submissions.items.map((sub, idx) => (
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
              </div>
            )}
          </DataSection>

          <DataSection
            id="activity"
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
            <h3>{t("myData.active.title")}</h3>
            <p className="muted">{t("myData.active.note")}</p>
            {data.activity.active_time.items.length === 0 ? (
              <p className="muted">{t("myData.empty")}</p>
            ) : (
              <div className="compact-table-wrap">
                <table className="table table-compact">
                  <thead>
                    <tr>
                      <th>{t("myData.col.day")}</th>
                      <th>{t("myData.col.topic")}</th>
                      <th>{t("myData.col.kind")}</th>
                      <th>{t("myData.col.duration")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.activity.active_time.items.map((row) => (
                      <tr key={`${row.day}-${row.topic ?? ""}-${row.kind}`}>
                        <td>{row.day}</td>
                        <td>{row.topic ?? "—"}</td>
                        <td>{t(ACTIVE_KIND_KEY[row.kind])}</td>
                        <td>{formatDuration(row.seconds)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </DataSection>

          <DataSection
            id="certificates"
            title={t("myData.section.certificates")}
            total={data.certificates.total}
          >
            {data.certificates.items.length === 0 ? (
              <p className="muted">{t("myData.certificates.empty")}</p>
            ) : (
              <>
                <div className="compact-table-wrap">
                  <table className="table table-compact">
                    <thead>
                      <tr>
                        <th>{t("myData.col.course")}</th>
                        <th>{t("myData.col.certNumber")}</th>
                        <th>{t("myData.col.score")}</th>
                        <th>{t("myData.col.issuedAt")}</th>
                        <th>{t("myData.col.status")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.certificates.items.map((cert) => (
                        <tr key={cert.number}>
                          <td>{cert.course}</td>
                          <td>{cert.number}</td>
                          <td>{cert.score}</td>
                          <td>{showTime(cert.issued_at)}</td>
                          <td>
                            <span className={`badge ${cert.revoked_at ? "badge-bad" : "badge-ok"}`}>
                              {cert.revoked_at ? t("cert.status.revoked") : t("cert.status.valid")}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="muted">
                  <Link to="/my-scores">{t("myData.certificates.downloadHint")}</Link>
                </p>
              </>
            )}
          </DataSection>
        </>
      )}
    </main>
  );
}
