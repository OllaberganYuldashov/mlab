/**
 * GAM-04, GAM-05 (#609): "Sizning o'rningiz" kartochkasi — o'rin, XP, keyingi o'ringacha farq va
 * "Keyingi laboratoriya" tugmasi. Bosh sahifada (`MyRankLoader`, joriy hafta) va reyting sahifasida.
 */
import { useEffect, useId, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";
import { Link } from "../Link";
import { type Leaderboard, leaderboardUrl } from "./leaderboard";

export default function MyRankCard({
  board,
  showOpenLink = false,
}: {
  board: Leaderboard;
  showOpenLink?: boolean;
}) {
  const titleId = useId();
  const me = board.me;
  if (!me) return null;
  return (
    <section className="card section-panel rating-my" aria-labelledby={titleId}>
      <h2 id={titleId}>{t("rating.myTitle")}</h2>
      {me.rank === null ? (
        <p className="muted">{t("rating.noXp")}</p>
      ) : (
        <div className="rating-my-stats">
          <p className="rating-my-rank">
            <span className="rating-my-number">{me.rank}</span>
            <span className="muted">{t("rating.ofCount", { count: board.count })}</span>
          </p>
          <p className="rating-my-xp">{me.xp} XP</p>
          <p>
            {me.gap_to_next === null
              ? t("rating.first")
              : t("rating.gap", { xp: me.gap_to_next })}
          </p>
        </div>
      )}
      {me.hidden && <p className="muted">{t("rating.hiddenNote")}</p>}
      <div className="links">
        {me.next_lab && (
          <Link to={`/labs/${me.next_lab.code}`} className="btn-primary">
            {t("rating.nextLab", { title: me.next_lab.title })}
          </Link>
        )}
        {showOpenLink && (
          <Link to="/rating" className="btn-secondary">
            {t("rating.open")}
          </Link>
        )}
      </div>
    </section>
  );
}

/** Talaba bosh sahifasi: joriy hafta, ±5 oyna (so'rov kichik). Xatoda kartochka ko'rsatilmaydi. */
export function MyRankLoader({ sectionId }: { sectionId: number }) {
  const [board, setBoard] = useState<Leaderboard | null>(null);
  useEffect(() => {
    let active = true;
    void (async () => {
      const res = await api<Leaderboard>(leaderboardUrl(sectionId, "week", true));
      if (active) setBoard(res.ok ? res.data : null);
    })();
    return () => {
      active = false;
    };
  }, [sectionId]);
  if (!board) return null;
  return <MyRankCard board={board} showOpenLink />;
}
