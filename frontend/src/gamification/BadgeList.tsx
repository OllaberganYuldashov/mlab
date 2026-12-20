/** GAM-03 (#608): profildagi nishonlar — belgi, nom va shart; olinmaganlari xira. */
import { t } from "../i18n";
import type { MyXp } from "./xp";

const ICON: Record<MyXp["badges"][number]["code"], string> = {
  first_lab: "🧪",
  perfect_lab: "💯",
  perfect_quiz: "🎯",
  five_lectures: "📚",
  first_independent: "🚀",
  streak_3_weeks: "🔥",
};

export default function BadgeList({ xp }: { xp: MyXp }) {
  const earned = xp.badges.filter((b) => b.awarded_at !== null).length;
  return (
    <section className="card section-panel" aria-labelledby="profile-badges-title">
      <h2 id="profile-badges-title">{t("xp.badgesTitle")}</h2>
      <p className="status">
        {t("xp.levelTitle", { level: xp.level, title: xp.title })} ·{" "}
        {t("xp.badgesCount", { earned, all: xp.badges.length })}
      </p>
      <ul className="badge-list">
        {xp.badges.map((badge) => (
          <li
            key={badge.code}
            className={`badge-item${badge.awarded_at ? "" : " badge-item-locked"}`}
          >
            <span className="badge-item-icon" aria-hidden="true">
              {ICON[badge.code] ?? "🏅"}
            </span>
            <span className="badge-item-text">
              <strong>{badge.name}</strong>
              <span>{badge.condition}</span>
            </span>
            <span className={`badge ${badge.awarded_at ? "badge-ok" : "badge-idle"}`}>
              {badge.awarded_at ? t("xp.badgeEarned") : t("xp.badgeLocked")}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
