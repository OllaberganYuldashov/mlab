import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import { t } from "../i18n";
import { Link } from "../Link";
import AnnouncementsPanel from "../chat/AnnouncementsPanel";
import ChatPanel from "../chat/ChatPanel";
import { MyRankLoader } from "../gamification/MyRankCard";
import { formatLeft } from "../time";
import { Skeleton } from "../ui";
import { subscribeStudentSocket } from "../ws/studentSocket";

type LabProgress = ApiSchema<"MyLabProgressResponse">;

/** `MyMembership.status` OpenAPI'da `string` — `StatusEnum` ga toraytiriladi (`t("membership.*")`). */
type Membership = Omit<ApiSchema<"MyMembership">, "status"> & {
  status: ApiSchema<"StatusEnum">;
};

/** `AccessWindowRow.topic` va `state` OpenAPI'da `Record<string, unknown>` — shu yerda toraytiriladi. */
type WindowRow = Omit<ApiSchema<"AccessWindowRow">, "topic" | "state"> & {
  topic: ApiSchema<"TopicRef">;
  state: ApiSchema<"LabState">;
};

type NextWindow = Omit<ApiSchema<"MyNextWindow">, "open" | "next"> & {
  open: WindowRow[];
  next: WindowRow | null;
};

/** ACC-05: a'zolik holati va laboratoriya vaqti. Soat farqi server vaqti bilan tuzatiladi. */
export default function StudentHome() {
  const [membership, setMembership] = useState<Membership | null | undefined>(
    undefined,
  );
  const [windows, setWindows] = useState<NextWindow | null>(null);
  const [progress, setProgress] = useState<LabProgress | null>(null);
  const [offset, setOffset] = useState(0); // server - mijoz (ms)
  const [now, setNow] = useState(() => Date.now());

  const loadWindows = useCallback(async () => {
    const result = await api<NextWindow>("/api/me/next-window");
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
        await loadWindows();
        const prog = await api<LabProgress>("/api/me/labs/progress");
        if (active && prog.ok) setProgress(prog.data);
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

  // Har soniya: qolgan vaqtni yangilash; rejalashtirilgan ochilish lahzasi kelsa holatni qayta so'rash
  // (server push — I3). Bir lahza uchun bir marta.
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
  const next = windows?.next;
  const opensAt = next?.state.opens_at
    ? new Date(next.state.opens_at).getTime()
    : null;
  const opensIn = opensAt !== null ? opensAt - serverNow : null;
  useEffect(() => {
    opensAtRef.current = opensAt;
    offsetRef.current = offset;
  }, [opensAt, offset]);

  if (membership === undefined)
    return <Skeleton variant="card" lines={3} />;
  return (
    <div className="student-home">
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
        {membership?.status === "approved" && (
          <p className="links">
            <Link className="btn btn-secondary" to="/my-scores">
              {t("score.title")}
            </Link>
          </p>
        )}
        {membership?.status === "approved" && progress && progress.total > 0 && (
          <div className="progress-box" role="region" aria-label={t("progress.title")}>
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
          </div>
        )}
        {membership?.status === "approved" && windows && (
          <div className="student-labs">
            <h3>{t("lab.title")}</h3>
            <p className="sr-only" aria-live="polite">
              {windows.open.length > 0
                ? t("lab.open", {
                    topic: windows.open.map((w) => `${w.topic.code} ${w.topic.title}`).join(", "),
                  })
                : ""}
            </p>
            {windows.open.length > 0 && (
              <ul className="cards">
                {windows.open.map((w) => (
                  <li key={w.topic.code} className="card lab-card">
                    <p className="lab-card-title">
                      <span className="badge badge-open">{t("topics.lab.open")}</span>{" "}
                      <Link to={`/labs/${w.topic.code}`}>
                        {w.topic.code} {w.topic.title}
                      </Link>
                    </p>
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
                ))}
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
            {windows.open.length === 0 && !next && (
              <p className="status">{t("lab.none")}</p>
            )}
          </div>
        )}
      </section>
      {membership?.status === "approved" && (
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
            fullChatLink="/chat"
          />
        </>
      )}
    </div>
  );
}
