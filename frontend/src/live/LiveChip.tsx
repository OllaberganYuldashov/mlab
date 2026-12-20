/**
 * #582 (MON-10, J2): o'qituvchi yuqori panelida "Jonli (N)" — `GET /api/me/live-count` (har 30 s).
 * Bosilganda onlayn talabalar ro'yxati (popover); Escape yopadi, fokus tugmaga qaytadi.
 */
import { useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import { t } from "../i18n";

export const LIVE_REFRESH_MS = 30_000;

type LiveCount = ApiSchema<"LiveCount">;

export default function LiveChip({ enabled }: { enabled: boolean }) {
  const [data, setData] = useState<LiveCount | null>(null);
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  const wrap = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!enabled) return;
    let active = true;
    const load = async () => {
      const res = await api<LiveCount>("/api/me/live-count").catch(() => null);
      if (active && res?.ok) setData(res.data);
    };
    void load();
    const id = setInterval(() => void load(), LIVE_REFRESH_MS);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, [enabled]);

  useEffect(() => {
    if (!open) return;
    const onDown = (event: MouseEvent) => {
      if (!wrap.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [open]);

  if (!enabled || !data) return null;
  return (
    <div
      className="header-menu-wrap"
      ref={wrap}
      onKeyDown={(event) => {
        if (event.key === "Escape" && open) {
          event.stopPropagation();
          setOpen(false);
          button.current?.focus();
        }
      }}
    >
      <button
        ref={button}
        type="button"
        className="xp-chip live-chip"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <span aria-hidden="true">● </span>
        {t("live.chip", { n: data.count })}
      </button>
      {open && (
        <div
          className="header-popover header-popover-wide"
          role="region"
          aria-label={t("live.title")}
        >
          <p className="popover-title">{t("live.title")}</p>
          {data.students.length === 0 ? (
            <p className="muted popover-empty">{t("live.empty")}</p>
          ) : (
            <ul className="popover-list">
              {data.students.map((entry) => (
                <li key={entry.student.id}>
                  <strong>{entry.student.full_name}</strong>{" "}
                  <span className="muted">
                    {entry.section.name}
                    {entry.activity &&
                      ` · ${t(`live.kind.${entry.activity.kind}`)}${entry.activity.topic ? ` ${entry.activity.topic}` : ""}`}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
