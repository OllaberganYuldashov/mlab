/**
 * #582 (MON-09, MON-10): talaba sahifasi faoliyat kontekstini `POST /api/me/presence` ga yuboradi —
 * ochilganda, kontekst (qadam) o'zgarganda va har `HEARTBEAT_MS` da (tab ko'rinib turganda).
 * Xato (a'zo emas — 403, tarmoq) sahifani buzmaydi: keyingi heartbeat qayta urinadi.
 */
import { useEffect } from "react";
import { api, type ApiSchema } from "../api";

export const HEARTBEAT_MS = 25_000;

export type PresenceContext = Pick<
  ApiSchema<"PresenceInRequest">,
  "kind" | "topic" | "step"
>;

function send(ctx: PresenceContext): void {
  const body: PresenceContext = { kind: ctx.kind };
  if (ctx.topic) body.topic = ctx.topic;
  if (ctx.step) body.step = ctx.step;
  void api("/api/me/presence", { method: "POST", body }).catch(() => undefined);
}

export function usePresence(ctx: PresenceContext | null): void {
  const kind = ctx?.kind;
  const topic = ctx?.topic;
  const step = ctx?.step;
  useEffect(() => {
    if (!kind) return;
    const current = { kind, topic, step };
    send(current);
    const id = setInterval(() => {
      if (document.visibilityState !== "hidden") send(current);
    }, HEARTBEAT_MS);
    return () => clearInterval(id);
  }, [kind, topic, step]);
}
