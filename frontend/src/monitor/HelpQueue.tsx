/**
 * MON-04: yordam navbati — so'ralgan vaqt bo'yicha (birinchi so'ragan — birinchi). Manba — plitkalardagi
 * `help_requested_at` (alohida so'rovsiz). "Ko'rildi" — `POST /api/sections/{id}/monitoring/help/{student}/seen`:
 * so'rov navbatdan chiqadi, javobdagi yangi plitka panelga qo'yiladi.
 */
import { useState } from "react";
import { api } from "../api";
import { showTime } from "../datetime";
import { t } from "../i18n";
import type { MonitorTile } from "./live";
import { helpQueue } from "./queue";

export default function HelpQueue({
  sectionId,
  topic,
  tiles,
  onSeen,
}: {
  sectionId: number;
  topic: string;
  tiles: readonly MonitorTile[];
  onSeen: (tile: MonitorTile) => void;
}) {
  const [busy, setBusy] = useState<number | null>(null);
  const [failed, setFailed] = useState(false);
  const queue = helpQueue(tiles);

  async function seen(studentId: number) {
    setBusy(studentId);
    setFailed(false);
    try {
      const res = await api<MonitorTile>(
        `/api/sections/${sectionId}/monitoring/help/${studentId}/seen`,
        { method: "POST", body: { topic } },
      );
      if (res.ok) onSeen(res.data);
      else setFailed(true);
    } finally {
      setBusy(null);
    }
  }

  return (
    <section
      className={queue.length > 0 ? "help-queue help-queue-active" : "help-queue"}
      aria-labelledby="help-queue-title"
    >
      <h2 id="help-queue-title">
        {t("monitor.queue.title", { count: queue.length })}
      </h2>
      {queue.length === 0 ? (
        <p className="muted">{t("monitor.queue.empty")}</p>
      ) : (
        <ol>
          {queue.map((tile) => (
            <li key={tile.student.id}>
              <span className="help-queue-name">{tile.student.full_name}</span>{" "}
              <span className="muted">{showTime(tile.help_requested_at)}</span>{" "}
              <button
                type="button"
                className="btn-secondary"
                disabled={busy === tile.student.id}
                onClick={() => void seen(tile.student.id)}
                aria-label={t("monitor.queue.seenFor", {
                  name: tile.student.full_name,
                })}
              >
                {t("monitor.queue.seen")}
              </button>
            </li>
          ))}
        </ol>
      )}
      {failed && (
        <p role="alert" className="error">
          {t("monitor.queue.failed")}
        </p>
      )}
    </section>
  );
}
