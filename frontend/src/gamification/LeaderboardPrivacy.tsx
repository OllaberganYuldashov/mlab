/** GAM-07 (#609): profildagi "Reytingdan yashirinish" switch'i — `GET/PATCH /api/me/gamification`. */
import { useEffect, useId, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";

export default function LeaderboardPrivacy() {
  const titleId = useId();
  const inputId = useId();
  const [hidden, setHidden] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let active = true;
    void (async () => {
      const res = await api<{ hide_from_leaderboard?: boolean }>("/api/me/gamification");
      if (active && res.ok) setHidden(Boolean(res.data.hide_from_leaderboard));
    })();
    return () => {
      active = false;
    };
  }, []);

  async function toggle() {
    if (hidden === null) return;
    const next = !hidden;
    setBusy(true);
    setError(false);
    setSaved(false);
    const res = await api<{ hide_from_leaderboard?: boolean }>("/api/me/gamification", {
      method: "PATCH",
      body: { hide_from_leaderboard: next },
    });
    setBusy(false);
    if (!res.ok) {
      setError(true);
      return;
    }
    setHidden(Boolean(res.data.hide_from_leaderboard));
    setSaved(true);
  }

  return (
    <section className="card section-panel" aria-labelledby={titleId}>
      <h2 id={titleId}>{t("rating.privacyTitle")}</h2>
      <label htmlFor={inputId} className="checkbox-row">
        <input
          id={inputId}
          type="checkbox"
          role="switch"
          checked={hidden ?? false}
          disabled={hidden === null || busy}
          onChange={() => void toggle()}
        />{" "}
        {t("rating.hideLabel")}
      </label>
      <p className="muted">{t("rating.hideHelp")}</p>
      {saved && (
        <p role="status" className="status">
          {hidden ? t("rating.hideOn") : t("rating.hideOff")}
        </p>
      )}
      {error && (
        <p role="alert" className="alert alert-error">
          {t("rating.hideFailed")}
        </p>
      )}
    </section>
  );
}
