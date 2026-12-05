/**
 * MON-05: o'qituvchi talabaga shaxsiy xabar yoki maslahat yuboradi (talaba kodi paneli ostida).
 * `POST /api/sections/{id}/monitoring/messages`; matn ≤ MESSAGE_MAX belgi, oddiy matn.
 */
import { type FormEvent, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";

export const MESSAGE_MAX = 500;

export default function MessageForm({
  sectionId,
  topic,
  student,
}: {
  sectionId: number;
  topic: string;
  student: { id: number; full_name: string };
}) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<"sent" | "failed" | null>(null);

  async function send(event: FormEvent) {
    event.preventDefault();
    if (!text.trim()) return;
    setBusy(true);
    setResult(null);
    try {
      const res = await api(`/api/sections/${sectionId}/monitoring/messages`, {
        method: "POST",
        body: { student: student.id, topic, text },
      });
      setResult(res.ok ? "sent" : "failed");
      if (res.ok) setText("");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="message-form" onSubmit={(e) => void send(e)}>
      <label>
        {t("monitor.message.label", { name: student.full_name })}
        <textarea
          value={text}
          maxLength={MESSAGE_MAX}
          rows={2}
          onChange={(e) => setText(e.target.value)}
        />
      </label>
      <button type="submit" disabled={busy || !text.trim()}>
        {t("monitor.message.send")}
      </button>
      {result === "sent" && (
        <span role="status" className="muted">
          {t("monitor.message.sent")}
        </span>
      )}
      {result === "failed" && (
        <span role="alert" className="error">
          {t("monitor.message.failed")}
        </span>
      )}
    </form>
  );
}
