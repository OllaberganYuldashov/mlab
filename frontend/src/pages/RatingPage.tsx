/**
 * GAM-04..07 (#609): guruh reytingi sahifasi — "Sizning o'rningiz", top-3 medallari, davr filtri
 * (hafta/oy/semestr), talaba uchun ±5 oyna, o'qituvchi uchun guruh filtri. Nofaollar va
 * yashiringanlar server tomonida chiqarib tashlanadi (#578).
 */
import { useEffect, useId, useState } from "react";
import { api, type ApiSchema } from "../api";
import Breadcrumbs from "../Breadcrumbs";
import MyRankCard from "../gamification/MyRankCard";
import {
  type Leaderboard,
  type LeaderboardPeriod,
  PERIODS,
  leaderboardUrl,
  medal,
  windowLabel,
} from "../gamification/leaderboard";
import { type MessageKey, t } from "../i18n";

const PERIOD_LABEL: Record<LeaderboardPeriod, MessageKey> = {
  week: "rating.period.week",
  month: "rating.period.month",
  semester: "rating.period.semester",
};

type SectionOption = { id: number; name: string };

type Load =
  | { kind: "loading" }
  | { kind: "ready"; key: string; board: Leaderboard }
  | { kind: "error"; key: string };

function rankLabel(rank: number): string {
  const m = medal(rank);
  return m ? `${m} ${rank}` : String(rank);
}

export default function RatingPage({ staff }: { staff: boolean }) {
  const aroundId = useId();
  const sectionSelectId = useId();
  const [sections, setSections] = useState<SectionOption[] | null>(null);
  const [sectionId, setSectionId] = useState<number | null>(null);
  const [period, setPeriod] = useState<LeaderboardPeriod>("week");
  const [around, setAround] = useState(false);
  const [result, setResult] = useState<Load>({ kind: "loading" });
  const effectiveAround = !staff && around;
  const queryKey = sectionId === null ? "" : leaderboardUrl(sectionId, period, effectiveAround);
  // So'rov kaliti o'zgarsa — eski natija emas, "yuklanmoqda" (effect ichida setState'siz).
  const load: Load = result.kind !== "loading" && result.key === queryKey ? result : { kind: "loading" };

  useEffect(() => {
    let active = true;
    void (async () => {
      if (staff) {
        const res = await api<ApiSchema<"PaginatedSectionList">>("/api/sections");
        if (!active) return;
        const list = res.ok ? res.data.results.map((s) => ({ id: s.id, name: s.name })) : [];
        setSections(list);
        setSectionId(list[0]?.id ?? null);
        return;
      }
      const res = await api<{ membership: ApiSchema<"MyMembership"> | null }>("/api/me/membership");
      if (!active) return;
      const m = res.ok ? res.data.membership : null;
      setSections([]);
      setSectionId(m?.status === "approved" ? m.section_id : null);
    })();
    return () => {
      active = false;
    };
  }, [staff]);

  useEffect(() => {
    if (!queryKey) return;
    let active = true;
    void (async () => {
      const res = await api<Leaderboard>(queryKey);
      if (!active) return;
      setResult(
        res.ok ? { kind: "ready", key: queryKey, board: res.data } : { kind: "error", key: queryKey },
      );
    })();
    return () => {
      active = false;
    };
  }, [queryKey]);

  const board = load.kind === "ready" ? load.board : null;

  return (
    <main className="app">
      <Breadcrumbs items={[{ label: t("nav.home"), to: "/" }, { label: t("rating.title") }]} />
      <div className="section-header">
        <h1>{t("rating.title")}</h1>
      </div>

      {sections === null && <p role="status">{t("common.loading")}</p>}
      {sections !== null && sectionId === null && (
        <p className="muted">{staff ? t("rating.noSections") : t("rating.noSection")}</p>
      )}

      {sectionId !== null && (
        <>
          <div className="rating-filters">
            {staff && sections && sections.length > 0 && (
              <div className="field">
                <label htmlFor={sectionSelectId}>{t("rating.section")}</label>
                <select
                  id={sectionSelectId}
                  value={sectionId}
                  onChange={(e) => setSectionId(Number(e.target.value))}
                >
                  {sections.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div className="rating-periods" role="group" aria-label={t("rating.periodLabel")}>
              {PERIODS.map((p) => (
                <button
                  key={p}
                  type="button"
                  className={period === p ? "btn-primary btn-sm" : "btn-secondary btn-sm"}
                  aria-pressed={period === p}
                  onClick={() => setPeriod(p)}
                >
                  {t(PERIOD_LABEL[p])}
                </button>
              ))}
            </div>
            {!staff && (
              <label htmlFor={aroundId} className="checkbox-row">
                <input
                  id={aroundId}
                  type="checkbox"
                  checked={around}
                  onChange={(e) => setAround(e.target.checked)}
                />{" "}
                {t("rating.around")}
              </label>
            )}
          </div>

          {load.kind === "loading" && <p role="status">{t("common.loading")}</p>}
          {load.kind === "error" && (
            <p role="alert" className="alert alert-error">
              {t("rating.failed")}
            </p>
          )}

          {board && (
            <>
              {!staff && <MyRankCard board={board} />}
              <p className="muted">
                {windowLabel(board.starts_on, board.ends_on)} ·{" "}
                {t("rating.participants", { count: board.count })}
              </p>
              {board.count === 0 ? (
                <p className="muted">{t("rating.empty")}</p>
              ) : (
                <>
                  <ol className="rating-podium" aria-label={t("rating.top")}>
                    {board.top.map((r) => (
                      <li
                        key={`${r.rank}-${r.name}`}
                        className={`rating-podium-item${r.is_me ? " rating-me" : ""}`}
                      >
                        <span className="rating-medal" aria-hidden="true">
                          {medal(r.rank)}
                        </span>
                        <span className="sr-only">{t("rating.rankSr", { rank: r.rank })}</span>
                        <strong>{r.name}</strong>
                        <span className="muted">{r.xp} XP</span>
                      </li>
                    ))}
                  </ol>
                  <div className="rating-table-wrap">
                    <table className="rating-table">
                      <caption className="sr-only">{t("rating.tableCaption")}</caption>
                      <thead>
                        <tr>
                          <th scope="col">{t("rating.col.rank")}</th>
                          <th scope="col">{t("rating.col.name")}</th>
                          <th scope="col">{t("rating.col.xp")}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {board.rows.map((r) => (
                          <tr
                            key={`${r.rank}-${r.name}`}
                            className={r.is_me ? "rating-me" : undefined}
                            aria-current={r.is_me ? "true" : undefined}
                          >
                            <td>{rankLabel(r.rank)}</td>
                            <td>
                              {r.name}
                              {r.is_me && <span className="badge badge-info">{t("rating.you")}</span>}
                            </td>
                            <td>{r.xp}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </>
          )}
        </>
      )}
    </main>
  );
}
