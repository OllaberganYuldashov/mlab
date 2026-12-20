/** GAM-02 (#608): yuqori paneldagi daraja va XP chipi; keyingi darajagacha — tooltip va progress. */
import { t } from "../i18n";
import { Link } from "../Link";
import { type MyXp, xpProgress } from "./xp";

export default function XpChip({ xp, onNavigate }: { xp: MyXp; onNavigate?: () => void }) {
  const { percent, left } = xpProgress(xp);
  const hint =
    left === null
      ? t("xp.maxLevel", { title: xp.title })
      : t("xp.nextLevel", { title: xp.title, left });
  return (
    <Link
      to="/profile"
      className="xp-chip"
      title={hint}
      aria-label={`${t("xp.chip", { level: xp.level, total: xp.total })}. ${hint}`}
      onClick={onNavigate}
    >
      <span className="xp-chip-level">{t("xp.level", { level: xp.level })}</span>
      <span className="xp-chip-total">{t("xp.total", { total: xp.total })}</span>
      <span
        className="xp-chip-bar"
        role="progressbar"
        aria-hidden="true"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
      >
        <span className="xp-chip-fill" style={{ width: `${percent}%` }} />
      </span>
    </Link>
  );
}
