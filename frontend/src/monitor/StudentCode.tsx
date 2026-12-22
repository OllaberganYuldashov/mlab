/**
 * MON-03: o'qituvchi talaba kodini kuzatadi — faqat o'qish (Variant B doimiy o'ng drawer).
 * Manba — avtosaqlangan `LabWork` (`GET /api/sections/{id}/labs/{code}/works/{student}`; begona guruh — 404),
 * har `CODE_POLL_MS` da. MON-05: panel ostida talabaga shaxsiy xabar formasi.
 * Javobda faqat talaba kataklari: yashirin testlar va yechim bu yerga hech qachon kelmaydi.
 */
import { useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { Link } from "../Link";
import CodeEditor from "../lab/CodeEditor";
import type { Notebook } from "../lab/notebook";
import { tileHasActivity, type MonitorTile } from "./live";
import MessageForm from "./MessageForm";

export const CODE_POLL_MS = 5000;

/** `LabWorkOut.notebook` JSONField (`unknown`) — muharrir uchun `Notebook | null` ga toraytiriladi. */
type Work = Pick<ApiSchema<"LabWorkOut">, "version" | "saved_at"> & {
  notebook: Notebook | null;
};

const noop = () => undefined;

export default function StudentCode({
  sectionId,
  topic,
  student,
  tile,
  online,
  activityLabel,
  onClose,
}: {
  sectionId: number;
  topic: string;
  student: { id: number; full_name: string };
  tile?: MonitorTile | null;
  online?: boolean;
  activityLabel?: string;
  onClose: () => void;
}) {
  const [work, setWork] = useState<Work | null>(null);
  const [missing, setMissing] = useState(false);

  const hasActivity = tile ? tileHasActivity(tile) : true;
  const workSignal = tile
    ? `${tile.step}|${tile.attempts}|${tile.submitted}`
    : "";
  const lastSeen = tile?.last_seen ?? null;
  // 404 dan keyin polling to'xtagan bo'lsa — uni qayta boshlaydi, aks holda null.
  const resume = useRef<(() => void) | null>(null);

  useEffect(() => {
    if (!hasActivity) return;
    let active = true;
    let timer: ReturnType<typeof setInterval> | null = null;
    const stopTimer = () => {
      if (timer !== null) {
        clearInterval(timer);
        timer = null;
      }
    };
    const load = async () => {
      const res = await api<Work>(
        `/api/sections/${sectionId}/labs/${topic}/works/${student.id}`,
      );
      if (!active) return;
      if (!res.ok && res.status === 404) {
        setMissing(true);
        // #596: ish hali saqlanmagan (404) — plitka holati yoki talaba faolligi (`last_seen`) yangilanmaguncha
        // polling to'xtatiladi. Birinchi avtosaqlash qadamni o'zgartirmaydi, shuning uchun `last_seen` ham kerak.
        stopTimer();
        resume.current = start;
        return;
      }
      if (res.ok) {
        setMissing(false);
        // Versiya o'zgarmasa holat ham o'zgarmaydi — muharrirlar qayta yaratilmaydi.
        setWork((prev) =>
          prev?.version === res.data.version ? prev : res.data,
        );
      }
    };
    const start = () => {
      resume.current = null;
      stopTimer();
      timer = setInterval(() => void load(), CODE_POLL_MS);
      void load();
    };
    start();
    return () => {
      active = false;
      resume.current = null;
      stopTimer();
    };
  }, [sectionId, topic, student.id, hasActivity, workSignal]);

  useEffect(() => {
    resume.current?.();
  }, [lastSeen]);

  const showMissing = !hasActivity || missing;
  const title = t("monitor.code.title", { name: student.full_name });
  const variant =
    tile && tile.variant !== null
      ? [tile.variant, tile.level].filter((v) => v !== null).join(" · ")
      : "—";

  return (
    <section className="student-code" aria-label={title}>
      <header className="student-code-head">
        <div className="student-code-title-row">
          <h2>{title}</h2>
          <button
            type="button"
            className="btn-secondary student-code-close"
            onClick={onClose}
          >
            {t("monitor.code.close")}
          </button>
        </div>
        <div className="student-code-meta">
          {online !== undefined && (
            <span
              className={`presence-badge ${online ? "presence-online" : "presence-offline"}`}
            >
              <span aria-hidden="true">{online ? "●" : "○"} </span>
              {online
                ? t("monitor.presence.online")
                : t("monitor.presence.offline")}
            </span>
          )}
          {activityLabel && (
            <span className="student-code-activity">{activityLabel}</span>
          )}
          <Link
            to={`/sections/${sectionId}/students/${student.id}`}
            aria-label={t("studentCard.openFor", { name: student.full_name })}
          >
            {t("studentCard.open")}
          </Link>
        </div>
        <div className="student-code-note">
          <span className="muted">{t("monitor.code.readOnly")}</span>
          {!showMissing && work?.saved_at && (
            <span className="muted">
              {t("monitor.code.savedAt", { time: showTime(work.saved_at) })}
            </span>
          )}
        </div>
      </header>

      {tile && (
        <dl className="drawer-metrics">
          <div className="drawer-metric">
            <dt>{t("monitor.variant")}</dt>
            <dd title={variant}>{variant}</dd>
          </div>
          <div className="drawer-metric">
            <dt>{t("monitor.step")}</dt>
            <dd title={tile.step || "—"}>{tile.step || "—"}</dd>
          </div>
          <div className="drawer-metric">
            <dt>{t("monitor.attempts")}</dt>
            <dd>{tile.attempts}</dd>
          </div>
          <div className="drawer-metric">
            <dt>{t("monitor.ai")}</dt>
            <dd>{tile.ai_requests}</dd>
          </div>
          {tile.hints_used > 0 && (
            <div className="drawer-metric">
              <dt>{t("monitor.hints")}</dt>
              <dd>{t("monitor.hints.count", { n: tile.hints_used })}</dd>
            </div>
          )}
        </dl>
      )}

      {tile?.last_error && (
        <p className="drawer-error" title={tile.last_error}>
          {tile.last_error}
        </p>
      )}

      <div className="student-code-cells">
        {showMissing && <p className="muted">{t("monitor.code.none")}</p>}
        {!showMissing &&
          work?.notebook?.cells.map((cell, i) => (
            <CodeEditor
              key={`${work.version}-${cell.id}`}
              value={cell.source}
              language={cell.type === "code" ? "python" : "markdown"}
              label={t("monitor.code.cell", { n: i + 1 })}
              onChange={noop}
              onRun={noop}
              readOnly
            />
          ))}
      </div>

      <MessageForm sectionId={sectionId} topic={topic} student={student} />
    </section>
  );
}
