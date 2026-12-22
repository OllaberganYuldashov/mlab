/**
 * MON-03: o'qituvchi talaba kodini kuzatadi — faqat o'qish. Manba — avtosaqlangan `LabWork`
 * (`GET /api/sections/{id}/labs/{code}/works/{student}`; begona guruh — 404), har `CODE_POLL_MS` da.
 * MON-05: panel ostida talabaga shaxsiy xabar formasi.
 * Javobda faqat talaba kataklari: yashirin testlar va yechim bu yerga hech qachon kelmaydi.
 */
import { useEffect, useState } from "react";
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
  onClose,
}: {
  sectionId: number;
  topic: string;
  student: { id: number; full_name: string };
  tile?: MonitorTile | null;
  onClose: () => void;
}) {
  const [work, setWork] = useState<Work | null>(null);
  const [missing, setMissing] = useState(false);

  const hasActivity = tile ? tileHasActivity(tile) : true;
  const workSignal = tile
    ? `${tile.step}|${tile.attempts}|${tile.submitted}`
    : "";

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
        // #596: ish hali saqlanmagan (404) — plitka holati o'zgarmaguncha 404 polling to'xtatiladi.
        stopTimer();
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
    void load();
    timer = setInterval(() => void load(), CODE_POLL_MS);
    return () => {
      active = false;
      stopTimer();
    };
  }, [sectionId, topic, student.id, hasActivity, workSignal]);

  const showMissing = !hasActivity || missing;
  const title = t("monitor.code.title", { name: student.full_name });
  return (
    <section className="student-code" aria-label={title}>
      <header className="monitor-head">
        <h2>{title}</h2>
        <span className="muted">{t("monitor.code.readOnly")}</span>
        {!showMissing && work?.saved_at && (
          <span className="muted">
            {t("monitor.code.savedAt", { time: showTime(work.saved_at) })}
          </span>
        )}
        <Link
          to={`/sections/${sectionId}/students/${student.id}`}
          aria-label={t("studentCard.openFor", { name: student.full_name })}
        >
          {t("studentCard.open")}
        </Link>
        <button type="button" onClick={onClose}>
          {t("monitor.code.close")}
        </button>
      </header>
      {showMissing && <p>{t("monitor.code.none")}</p>}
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
      <MessageForm sectionId={sectionId} topic={topic} student={student} />
    </section>
  );
}
