/**
 * COM-03: guruh e'lonlari. Talaba — `/api/me/announcements` (bosh sahifa va laboratoriya, faqat
 * o'qish); o'qituvchi — `/api/sections/{id}/announcements` (berish, tahrirlash, o'chirish).
 * Real vaqt: `announcements.changed` kelganda ro'yxat qayta olinadi (kanalda matn yo'q); ulanish
 * bo'lmasa har POLL_MS da. Matn React matni — HTML talqin qilinmaydi.
 */
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { api, type ApiSchema } from "../api";
import ConfirmDialog from "../ConfirmDialog";
import { showTime } from "../datetime";
import { t } from "../i18n";
import {
  ANNOUNCEMENT_MAX,
  ANNOUNCEMENT_POLL_MS,
  type Announcement,
} from "./chat";
import { subscribeStudentSocket } from "../ws/studentSocket";

interface SocketLike {
  onmessage: ((event: { data: string }) => void) | null;
  onclose: (() => void) | null;
  close(): void;
}

function openSocket(path: string): SocketLike | null {
  if (typeof WebSocket === "undefined") return null;
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return new WebSocket(
    `${scheme}://${window.location.host}${path}`,
  ) as unknown as SocketLike;
}

export default function AnnouncementsPanel({
  url,
  socketPath,
  staff = false,
  socket = openSocket,
}: {
  url: string;
  socketPath: string;
  staff?: boolean;
  socket?: (path: string) => SocketLike | null;
}) {
  const [items, setItems] = useState<Announcement[]>([]);
  const [text, setText] = useState("");
  const [editing, setEditing] = useState<number | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const [pendingDelete, setPendingDelete] = useState<Announcement | null>(null);
  const deleteTriggerRef = useRef<HTMLElement | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const res = await api<ApiSchema<"Announcements">>(url);
    if (res.ok) setItems(res.data.announcements);
  }, [url]);

  useEffect(() => {
    let active = true;
    const refresh = () => {
      if (active) void load();
    };
    if (socket === openSocket && socketPath === "/ws/student") {
      let live = false;
      const unsubscribe = subscribeStudentSocket(
        (data) => {
          if (data.type === "announcements.changed") refresh();
        },
        (state) => {
          live = state;
        },
      );
      refresh();
      const timer = setInterval(() => {
        if (!live) refresh();
      }, ANNOUNCEMENT_POLL_MS);
      return () => {
        active = false;
        clearInterval(timer);
        unsubscribe();
      };
    }
    let ws: SocketLike | null = null;
    const connect = () => {
      ws = socket(socketPath);
      if (!ws) return;
      ws.onmessage = (event) => {
        let data: { type?: string };
        try {
          data = JSON.parse(event.data) as typeof data;
        } catch {
          return;
        }
        if (data.type === "announcements.changed") refresh();
      };
      ws.onclose = () => {
        ws = null;
      };
    };
    connect();
    refresh();
    const timer = setInterval(() => {
      if (ws) return;
      connect();
      refresh();
    }, ANNOUNCEMENT_POLL_MS);
    return () => {
      active = false;
      clearInterval(timer);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
    };
  }, [load, socketPath, socket]);

  async function done(ok: boolean) {
    if (!ok) {
      setError(t("announcements.failed"));
      return false;
    }
    setError(null);
    await load();
    return true;
  }

  async function publish(event: FormEvent) {
    event.preventDefault();
    if (busyRef.current || !text.trim()) return;
    busyRef.current = true;
    setBusy(true);
    try {
      const res = await api(url, { method: "POST", body: { text } });
      if (await done(res.ok)) setText("");
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  async function save(event: FormEvent, id: number) {
    event.preventDefault();
    if (busyRef.current || !draft.trim()) return;
    busyRef.current = true;
    setBusy(true);
    try {
      const res = await api(`${url}/${id}`, {
        method: "PATCH",
        body: { text: draft },
      });
      if (await done(res.ok)) setEditing(null);
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }

  async function confirmRemove() {
    if (!pendingDelete || busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    const id = pendingDelete.id;
    try {
      const res = await api(`${url}/${id}`, { method: "DELETE" });
      await done(res.ok);
    } finally {
      busyRef.current = false;
      setBusy(false);
      setPendingDelete(null);
    }
  }

  if (!staff && items.length === 0) return null;
  return (
    <section
      className="announcements card section-panel"
      aria-labelledby="announcements-title"
    >
      <h2 id="announcements-title">{t("announcements.title")}</h2>
      {items.length === 0 ? (
        <p className="muted">{t("announcements.empty")}</p>
      ) : (
        <ul className="compact-list" aria-label={t("announcements.list")}>
          {items.map((a) => (
            <li key={a.id}>
              <p className="muted">
                <strong>{a.author}</strong>, {showTime(a.created_at)}
                {a.updated_at !== a.created_at &&
                  ` (${t("announcements.edited")})`}
              </p>
              {editing === a.id ? (
                <form className="chat-form" onSubmit={(e) => void save(e, a.id)}>
                  <label>
                    {t("announcements.label")}
                    <textarea
                      value={draft}
                      maxLength={ANNOUNCEMENT_MAX}
                      rows={3}
                      onChange={(e) => setDraft(e.target.value)}
                    />
                  </label>
                  <button
                    type="submit"
                    className="btn-primary btn-sm"
                    disabled={busy || !draft.trim()}
                  >
                    {t("announcements.save")}
                  </button>
                  <button
                    type="button"
                    className="btn-secondary btn-sm"
                    disabled={busy}
                    onClick={() => setEditing(null)}
                  >
                    {t("announcements.cancel")}
                  </button>
                </form>
              ) : (
                <p className="announcement-text">{a.text}</p>
              )}
              {staff && editing !== a.id && (
                <p className="links">
                  <button
                    type="button"
                    className="btn-secondary btn-sm"
                    disabled={busy}
                    onClick={() => {
                      setEditing(a.id);
                      setDraft(a.text);
                    }}
                  >
                    {t("announcements.edit")}
                  </button>
                  <button
                    type="button"
                    className="btn-danger-outline btn-sm"
                    disabled={busy}
                    onClick={(e) => {
                      deleteTriggerRef.current = e.currentTarget;
                      setPendingDelete(a);
                    }}
                  >
                    {t("announcements.delete")}
                  </button>
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
      {staff && (
        <form className="chat-form" onSubmit={(e) => void publish(e)}>
          <label>
            {t("announcements.label")}
            <textarea
              value={text}
              maxLength={ANNOUNCEMENT_MAX}
              rows={3}
              onChange={(e) => setText(e.target.value)}
            />
          </label>
          <button
            type="submit"
            className="btn-primary"
            disabled={busy || !text.trim()}
          >
            {t("announcements.publish")}
          </button>
        </form>
      )}
      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title={t("announcements.deleteConfirmTitle")}
        body={t("announcements.deleteConfirmBody")}
        confirmLabel={t("announcements.deleteConfirmOk")}
        busy={busy}
        triggerRef={deleteTriggerRef}
        onConfirm={confirmRemove}
        onCancel={() => setPendingDelete(null)}
      />
      {error && (
        <p role="alert" className="alert alert-error">
          {error}
        </p>
      )}
    </section>
  );
}
