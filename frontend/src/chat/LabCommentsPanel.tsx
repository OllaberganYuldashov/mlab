/**
 * COM-04 (#368): laboratoriya izohlari paneli. Talaba sahifasida kanal ochiq bo'lsa ko'rinadi
 * (yoki eski izohlar bo'lsa), matn va rasm (Ctrl+V ham) yuboradi. O'qituvchi izohlarni o'chirishi
 * va kanalni ochib/yopishi (`stateUrl`) mumkin.
 */
import { useEffect, useState } from "react";
import { api } from "../api";
import { showTime } from "../datetime";
import { t } from "../i18n";
import { subscribeStudentSocket } from "../ws/studentSocket";
import ChatComposer from "./ChatComposer";
import ImageLightbox from "./ImageLightbox";
import { ChatMessageBody } from "./PythonCodeBlock";
import {
  type ChatMessage,
  type LabCommentsHistory,
  type LabCommentsState,
  POLL_MS,
  isSafeChatImageUrl,
  mergeMessages,
} from "./chat";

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

export default function LabCommentsPanel({
  code,
  url,
  socketPath,
  staff = false,
  proctored = false,
  stateUrl,
  socket = openSocket,
  showWhenClosed = false,
  onCopyToLab,
}: {
  code: string;
  url: string;
  socketPath: string;
  staff?: boolean;
  /** COM-09, ACC-09 (#607): nazorat rejimida "Laboratoriyaga nusxalash" tugmasi ko'rinmaydi. */
  proctored?: boolean;
  stateUrl?: string;
  socket?: (path: string) => SocketLike | null;
  /** Variant B (#580): "Izohlar" tabida kanal yopiq/bo'sh bo'lganda ham holat matnini ko'rsatish. */
  showWhenClosed?: boolean;
  /** COM-09 (#607): lab sahifasidan bevosita katak qo'shish (INT-01 qoidasi bilan). */
  onCopyToLab?: (code: string, authorRole: string, messageId?: number) => void;
}) {
  const [loaded, setLoaded] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [before, setBefore] = useState<number | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lightbox, setLightbox] = useState<{ src: string; alt: string } | null>(null);

  useEffect(() => {
    let active = true;
    let first = true;
    const refresh = async () => {
      const res = await api<LabCommentsHistory>(url);
      // Yordamchi panel: kutilmagan javob butun laboratoriya sahifasini yiqitmasligi kerak.
      if (!active || !res.ok || !Array.isArray(res.data?.messages)) return;
      setMessages((prev) => mergeMessages(first ? [] : prev, res.data.messages));
      setIsOpen(res.data.is_open === true);
      if (first) setBefore(res.data.next_before);
      setLoaded(true);
      first = false;
    };
    const handle = (data: {
      type?: string;
      message?: ChatMessage;
      topic?: string;
      is_open?: boolean;
    }) => {
      if (
        data.type === "chat.lab_state" &&
        data.topic === code &&
        typeof data.is_open === "boolean"
      ) {
        setIsOpen(data.is_open);
        return;
      }
      const message = data.message;
      if (
        data.type !== "chat.message" ||
        !message ||
        message.scope !== "lab" ||
        message.topic !== code
      ) {
        return;
      }
      setMessages((prev) => mergeMessages(prev, [message]));
    };

    if (socket === openSocket && socketPath === "/ws/student") {
      let live = false;
      const unsubscribe = subscribeStudentSocket(
        (data) =>
          handle(
            data as {
              type?: string;
              message?: ChatMessage;
              topic?: string;
              is_open?: boolean;
            },
          ),
        (state) => {
          live = state;
        },
      );
      void refresh();
      const timer = setInterval(() => {
        if (!live) void refresh();
      }, POLL_MS);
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
        let data: {
          type?: string;
          message?: ChatMessage;
          topic?: string;
          is_open?: boolean;
        };
        try {
          data = JSON.parse(event.data) as typeof data;
        } catch {
          return;
        }
        handle(data);
      };
      ws.onclose = () => {
        ws = null;
      };
    };
    connect();
    void refresh();
    const timer = setInterval(() => {
      if (ws) return;
      connect();
      void refresh();
    }, POLL_MS);
    return () => {
      active = false;
      clearInterval(timer);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
    };
  }, [code, url, socketPath, socket]);

  if (!loaded) {
    return showWhenClosed ? <p className="muted">{t("labComments.closed")}</p> : null;
  }
  if (!staff && !isOpen && messages.length === 0) {
    return showWhenClosed ? <p className="muted">{t("labComments.closed")}</p> : null;
  }

  async function older() {
    if (before === null) return;
    const res = await api<LabCommentsHistory>(`${url}?before=${before}`);
    if (!res.ok) return;
    setMessages((prev) => mergeMessages(prev, res.data.messages));
    setBefore(res.data.next_before);
  }

  async function send({ text, image }: { text: string; image: File | null }): Promise<boolean> {
    setBusy(true);
    setError(null);
    try {
      let body: FormData | { text: string };
      if (image) {
        const fd = new FormData();
        if (text.trim()) fd.append("text", text);
        fd.append("image", image);
        body = fd;
      } else {
        body = { text };
      }
      const res = await api<ChatMessage>(url, { method: "POST", body });
      if (res.ok) {
        setMessages((prev) => mergeMessages(prev, [res.data]));
        return true;
      }
      const errCode = (res.data as { code?: string } | null)?.code;
      if (errCode === "lab_comments_closed") setIsOpen(false);
      setError(
        res.networkError
          ? t("common.networkError")
          : res.status === 429
            ? t("chat.tooFast")
            : errCode === "lab_comments_closed"
              ? t("labComments.closed")
              : t("chat.failed"),
      );
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    setError(null);
    const res = await api(`${url}/${id}`, { method: "DELETE" });
    if (!res.ok) {
      setError(t("chat.moderationFailed"));
      return;
    }
    setMessages((prev) =>
      prev.map((m) => (m.id === id ? { ...m, deleted: true, text: "", image_url: null } : m)),
    );
  }

  async function toggleState() {
    if (!stateUrl) return;
    setError(null);
    const res = await api<LabCommentsState>(stateUrl, {
      method: "PATCH",
      body: { is_open: !isOpen },
    });
    if (!res.ok) {
      setError(t("chat.moderationFailed"));
      return;
    }
    setIsOpen(res.data.is_open);
  }

  const canWrite = staff || isOpen;

  return (
    <section
      className="card section-panel lab-comments"
      aria-labelledby={`lab-comments-${code}`}
    >
      <div className="chat-header-row">
        <h3 id={`lab-comments-${code}`}>{t("labComments.title")}</h3>
        {staff && stateUrl && (
          <button
            type="button"
            className="btn-secondary btn-sm"
            onClick={() => void toggleState()}
          >
            {isOpen ? t("labComments.close") : t("labComments.open")}
          </button>
        )}
      </div>

      {before !== null && (
        <button
          type="button"
          className="btn-secondary btn-sm"
          onClick={() => void older()}
        >
          {t("labComments.older")}
        </button>
      )}

      {messages.length === 0 ? (
        <p className="muted">{t("labComments.empty")}</p>
      ) : (
        <ol className="chat-log" aria-label={t("labComments.log")}>
          {messages.map((m) => (
            <li key={m.id}>
              <p className="muted">
                <strong>{m.author.full_name}</strong>
                {m.author.role !== "student" && ` (${t("chat.instructor")})`}
                {", "}
                {showTime(m.created_at)}
              </p>
              {m.deleted ? (
                <p className="muted">{t("chat.deleted")}</p>
              ) : (
                <>
                  {m.text && (
                    <ChatMessageBody
                      text={m.text}
                      authorRole={m.author.role}
                      messageId={m.id}
                      canCopyToLab={!staff && !proctored}
                      onCopyToLab={onCopyToLab}
                    />
                  )}
                  {isSafeChatImageUrl(m.image_url) && (
                    <button
                      type="button"
                      className="chat-image-btn"
                      aria-label={t("chat.imageOpen")}
                      onClick={() =>
                        setLightbox({
                          src: m.image_url as string,
                          alt: t("chat.imageAlt", { name: m.author.full_name }),
                        })
                      }
                    >
                      <img
                        src={m.image_url}
                        alt={t("chat.imageAlt", { name: m.author.full_name })}
                        className="chat-image-thumb"
                      />
                    </button>
                  )}
                </>
              )}
              {staff && !m.deleted && (
                <button
                  type="button"
                  className="btn-danger-outline btn-sm"
                  aria-label={t("chat.delete", { name: m.author.full_name })}
                  onClick={() => void remove(m.id)}
                >
                  {t("chat.deleteShort")}
                </button>
              )}
            </li>
          ))}
        </ol>
      )}

      {!isOpen && (
        <p role="status" className="alert alert-warn">
          {staff ? t("labComments.closedStaff") : t("labComments.closed")}
        </p>
      )}

      {canWrite && (
        <ChatComposer label={t("labComments.label")} busy={busy} onSend={send} />
      )}

      {error && (
        <p role="alert" className="alert alert-error">
          {error}
        </p>
      )}

      {lightbox && (
        <ImageLightbox
          src={lightbox.src}
          alt={lightbox.alt}
          onClose={() => setLightbox(null)}
        />
      )}
    </section>
  );
}
