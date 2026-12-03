/** Umumiy sarlavha paneli va mavzu almashtirgich (UI-02b, #262; NFR-13, NFR-15). */
import { useEffect, useState } from "react";
import { t } from "./i18n";
import { Link } from "./Link";
import { applyTheme, readTheme, saveTheme, type ThemeMode } from "./theme";

const MODES: readonly { id: ThemeMode; key: "theme.system" | "theme.light" | "theme.dark" }[] = [
  { id: "system", key: "theme.system" },
  { id: "light", key: "theme.light" },
  { id: "dark", key: "theme.dark" },
];

export default function SiteHeader() {
  const [mode, setMode] = useState<ThemeMode>(() => readTheme());

  useEffect(() => {
    applyTheme(mode);
  }, [mode]);

  const choose = (next: ThemeMode) => {
    setMode(next);
    saveTheme(next);
  };

  return (
    <header className="site-header">
      <div className="site-header-inner">
        <Link to="/" className="site-brand">
          {t("app.title")}
        </Link>
        <div className="theme-switcher" role="group" aria-label={t("theme.label")}>
          {MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              aria-pressed={mode === m.id}
              onClick={() => choose(m.id)}
            >
              {t(m.key)}
            </button>
          ))}
        </div>
      </div>
    </header>
  );
}
