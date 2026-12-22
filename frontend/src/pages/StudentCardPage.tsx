/**
 * RPT-06 (#600): o'qituvchi uchun "Talaba kartasi" — profil, a'zolik, ballar, mavzular, topshirishlar, testlar,
 * sessiyalar, AI tutor savollari, XP va faollik lentasi ("Ko'proq yuklash" — keyset `next`).
 * Ruxsat serverda: faqat guruh o'qituvchisi va admin; begona guruh — 404 ("Topilmadi").
 */
import { type ReactNode, useEffect, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import { showTime } from "../datetime";
import { type MessageKey, t } from "../i18n";
import messages from "../i18n/uz.json";
import { Link } from "../Link";

export type StudentCard = ApiSchema<"StudentCard">;
type FeedItem = ApiSchema<"StudentFeedItem">;
type FeedPage = ApiSchema<"StudentFeedPage">;

type State =
  | { kind: "loading" }
  | { kind: "ready"; card: StudentCard }
  | { kind: "missing" }
  | { kind: "error"; message: string };

const FEED_LIMIT = 50;

/** Server `next` ni to'liq URL qilib beradi; `api()` faqat yo'l bilan ishlaydi. */
function feedPath(next: string): string {
  const url = new URL(next, window.location.origin);
  return `${url.pathname}${url.search}`;
}

function key(prefix: string, value: string): MessageKey {
  return `${prefix}.${value}` as MessageKey;
}

/** Ma'lum qiymat — tarjima; noma'lum (server yangi qiymat qo'shgan) — xom qiymat. */
function label(prefix: string, value: string): string {
  const k = key(prefix, value);
  return k in messages ? t(k) : value;
}

function Block({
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
    <section className="card student-card-block" aria-labelledby={`card-${id}`}>
      <h2 id={`card-${id}`}>
        {title}
        {total !== undefined && <span className="muted"> ({total})</span>}
      </h2>
      {children}
    </section>
  );
}

const Empty = () => <p className="muted">{t("studentCard.empty")}</p>;

function Profile({ card }: { card: StudentCard }) {
  const s = card.student;
  return (
    <Block id="profile" title={t("studentCard.profile")}>
      <div className="student-card-profile">
        {s.photo_url && <img src={s.photo_url} alt="" width={96} height={96} />}
        <dl className="student-card-dl">
          <dt>{t("section.col.hemis")}</dt>
          <dd>{s.hemis_id}</dd>
          <dt>{t("studentCard.direction")}</dt>
          <dd>{s.direction ?? "—"}</dd>
          <dt>{t("studentCard.email")}</dt>
          <dd>{s.email || "—"}</dd>
          <dt>{t("studentCard.phone")}</dt>
          <dd>{s.phone || "—"}</dd>
          <dt>{t("studentCard.joined")}</dt>
          <dd>{showTime(s.date_joined)}</dd>
          <dt>{t("studentCard.lastLogin")}</dt>
          <dd>{showTime(s.last_login)}</dd>
          <dt>{t("studentCard.xp")}</dt>
          <dd>
            {t("studentCard.xpValue", {
              level: card.xp.level,
              title: card.xp.title,
              total: card.xp.total,
            })}
          </dd>
          <dt>{t("studentCard.badges")}</dt>
          <dd>
            {card.xp.badges.length === 0
              ? "—"
              : card.xp.badges.map((b) => b.name).join(", ")}
          </dd>
        </dl>
      </div>
    </Block>
  );
}

function Score({ card }: { card: StudentCard }) {
  const score = card.score;
  return (
    <Block id="score" title={t("studentCard.score")}>
      <p className="score-total-value">
        {t("score.of", { points: score.total, max: score.max })}{" "}
        <span
          className={score.confirmed ? "badge badge-ok" : "badge badge-info"}
        >
          {score.confirmed
            ? t("score.status.confirmed")
            : t("score.status.recommended")}
        </span>
      </p>
      <ul className="student-card-components">
        {score.components.map((c) => (
          <li key={c.key}>
            {t(key("score.component", c.key))}:{" "}
            {c.available
              ? t("score.of", { points: c.points, max: c.weight })
              : t("score.notAvailable")}
          </li>
        ))}
      </ul>
    </Block>
  );
}

function Topics({ card }: { card: StudentCard }) {
  return (
    <Block id="topics" title={t("studentCard.topics")}>
      {card.topics.length === 0 ? (
        <Empty />
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th scope="col">{t("studentCard.col.topic")}</th>
                <th scope="col">{t("studentCard.col.lecture")}</th>
                <th scope="col">{t("studentCard.col.quiz")}</th>
                <th scope="col">{t("studentCard.col.lab")}</th>
                <th scope="col">{t("studentCard.col.independent")}</th>
              </tr>
            </thead>
            <tbody>
              {card.topics.map((topic) => (
                <tr key={topic.code}>
                  <th scope="row">
                    {topic.code}. {topic.title}
                    {topic.locked && (
                      <span className="badge badge-idle">
                        {" "}
                        {t("studentCard.locked")}
                      </span>
                    )}
                  </th>
                  <td>
                    {topic.lecture.completed
                      ? t("studentCard.done")
                      : `${topic.lecture.step} / ${topic.lecture.total}`}
                  </td>
                  <td>
                    {topic.quiz.best === null ? "—" : `${topic.quiz.best}%`}
                  </td>
                  <td>
                    {topic.lab === null
                      ? "—"
                      : (topic.lab.score ??
                        t(key("progress.status", topic.lab.status)))}
                  </td>
                  <td>
                    {topic.independent === null
                      ? "—"
                      : t(key("progress.status", topic.independent.status))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Block>
  );
}

function Submissions({ card }: { card: StudentCard }) {
  const { total, items } = card.submissions;
  return (
    <Block id="submissions" title={t("studentCard.submissions")} total={total}>
      {items.length === 0 ? (
        <Empty />
      ) : (
        <ul className="student-card-list">
          {items.map((s) => (
            <li key={s.id}>
              {showTime(s.created_at)} — {s.assignment} ({s.topic}) {s.title} ·{" "}
              {label("myData.workKind", s.kind)} ·{" "}
              {s.status === "done"
                ? t("lab.submit.historyScore", { score: s.final_score ?? "0" })
                : label("lab.submit.state", s.status)}
              {s.penalty_percent > 0 && (
                <>
                  {" "}
                  · {t("studentCard.penalty", { percent: s.penalty_percent })}
                </>
              )}
            </li>
          ))}
        </ul>
      )}
    </Block>
  );
}

function Quizzes({ card }: { card: StudentCard }) {
  const { total, items } = card.quizzes;
  return (
    <Block id="quizzes" title={t("studentCard.quizzes")} total={total}>
      {items.length === 0 ? (
        <Empty />
      ) : (
        <ul className="student-card-list">
          {items.map((q) => (
            <li key={`${q.topic}-${q.number}`}>
              {showTime(q.started_at)} — {q.topic},{" "}
              {t("studentCard.attempt", { n: q.number })}:{" "}
              {q.score === null
                ? t("studentCard.notSubmitted")
                : t("score.of", { points: q.score, max: q.max_score })}
            </li>
          ))}
        </ul>
      )}
    </Block>
  );
}

function Sessions({ card }: { card: StudentCard }) {
  const { total, items } = card.sessions;
  return (
    <Block id="sessions" title={t("studentCard.sessions")} total={total}>
      {items.length === 0 ? (
        <Empty />
      ) : (
        <ul className="student-card-list">
          {items.map((s) => (
            <li key={s.id}>
              {showTime(s.started_at)} —{" "}
              {showTime(s.ended_at ?? s.last_seen_at)} ·{" "}
              {t("studentCard.online", {
                minutes: Math.round(s.online_seconds / 60),
              })}{" "}
              · {[s.browser, s.os, s.device].filter(Boolean).join(", ") || "—"}
            </li>
          ))}
        </ul>
      )}
    </Block>
  );
}

function Tutor({ card }: { card: StudentCard }) {
  const { total, items } = card.tutor;
  return (
    <Block id="tutor" title={t("studentCard.tutor")} total={total}>
      {items.length === 0 ? (
        <Empty />
      ) : (
        <ul className="student-card-list">
          {items.map((q) => (
            <li key={q.id}>
              {showTime(q.created_at)} — {q.topic} · {label("ai", q.mode)}
              {q.outcome !== "ok" && (
                <> · {t("studentCard.tutorUnavailable")}</>
              )}
              {q.leak_blocked && <> · {t("studentCard.tutorLeakBlocked")}</>}
              <blockquote>{q.question}</blockquote>
            </li>
          ))}
        </ul>
      )}
    </Block>
  );
}

function Feed({
  sectionId,
  studentId,
}: {
  sectionId: number;
  studentId: number;
}) {
  const [items, setItems] = useState<FeedItem[]>([]);
  const [next, setNext] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);

  async function load(path: string, append: boolean) {
    setLoading(true);
    setFailed(false);
    const res = await api<FeedPage>(path);
    setLoading(false);
    if (!res.ok) {
      setFailed(true);
      return;
    }
    setItems((prev) =>
      append ? [...prev, ...res.data.results] : res.data.results,
    );
    setNext(res.data.next);
  }

  useEffect(() => {
    let active = true;
    void api<FeedPage>(
      `/api/sections/${sectionId}/students/${studentId}/feed?limit=${FEED_LIMIT}`,
    ).then((res) => {
      if (!active) return;
      setLoading(false);
      if (!res.ok) setFailed(true);
      else {
        setItems(res.data.results);
        setNext(res.data.next);
      }
    });
    return () => {
      active = false;
    };
  }, [sectionId, studentId]);

  return (
    <Block id="feed" title={t("studentCard.feed")}>
      {items.length === 0 && !loading && !failed && <Empty />}
      {items.length > 0 && (
        <ol className="student-card-feed">
          {items.map((item) => (
            <li key={`${item.source}-${item.id}`} data-source={item.source}>
              <span className="muted">{showTime(item.at)}</span> {item.label}
            </li>
          ))}
        </ol>
      )}
      {loading && <p role="status">{t("common.loading")}</p>}
      {failed && (
        <p role="alert" className="error">
          {t("studentCard.feedFailed")}
        </p>
      )}
      {next && !loading && (
        <button
          type="button"
          className="btn-secondary"
          onClick={() => void load(feedPath(next), true)}
        >
          {t("studentCard.more")}
        </button>
      )}
    </Block>
  );
}

export default function StudentCardPage({
  sectionId,
  studentId,
}: {
  sectionId: number;
  studentId: number;
}) {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    void api<StudentCard>(
      `/api/sections/${sectionId}/students/${studentId}/card`,
    ).then((res) => {
      if (!active) return;
      if (res.ok) setState({ kind: "ready", card: res.data });
      else if (res.status === 404) setState({ kind: "missing" });
      else
        setState({
          kind: "error",
          message: res.networkError
            ? t("common.networkError")
            : res.status === 403
              ? t("topics.noAccess")
              : t("common.unexpectedError"),
        });
    });
    return () => {
      active = false;
    };
  }, [sectionId, studentId, reload]);

  const card = state.kind === "ready" ? state.card : null;
  return (
    <main className="app app-wide student-card">
      <Breadcrumbs
        items={[
          { label: t("nav.home"), to: "/" },
          { label: t("nav.sections"), to: "/sections" },
          {
            label: t("studentCard.members"),
            to: `/sections/${sectionId}/members`,
          },
          { label: card ? card.student.full_name : t("studentCard.title") },
        ]}
      />
      <h1>{card ? card.student.full_name : t("studentCard.title")}</h1>
      {state.kind === "loading" && <p role="status">{t("common.loading")}</p>}
      {state.kind === "missing" && (
        <section className="card">
          <p role="alert" className="alert alert-warn">
            {t("studentCard.notFound")}
          </p>
          <Link to={`/sections/${sectionId}/members`}>
            {t("studentCard.back")}
          </Link>
        </section>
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
      {card && (
        <div className="student-card-grid">
          <Profile card={card} />
          <Block id="memberships" title={t("studentCard.memberships")}>
            {card.memberships.length === 0 ? (
              <Empty />
            ) : (
              <ul className="student-card-list">
                {card.memberships.map((m, i) => (
                  <li key={i}>
                    {m.section} · {label("studentCard.membership", m.status)} ·{" "}
                    {showTime(m.decided_at ?? m.requested_at)}
                  </li>
                ))}
              </ul>
            )}
          </Block>
          <Score card={card} />
          <Topics card={card} />
          <Submissions card={card} />
          <Quizzes card={card} />
          <Sessions card={card} />
          <Tutor card={card} />
          <Feed sectionId={sectionId} studentId={studentId} />
        </div>
      )}
    </main>
  );
}
