/** NFR-01, NFR-12 (#449): talaba uchun yagona umumiy `/ws/student` WebSocket menejeri (ref-counted). */

export interface StudentWsMessage {
  type?: string;
  [key: string]: unknown;
}

export interface SharedSocketLike {
  onopen?: (() => void) | null;
  onmessage: ((event: { data: string }) => void) | null;
  onclose: (() => void) | null;
  close(): void;
}

type Listener = (data: StudentWsMessage) => void;
type StateListener = (connected: boolean) => void;

const INITIAL_RETRY_MS = 1000;
const MAX_RETRY_MS = 30_000;

let socket: SharedSocketLike | null = null;
let connected = false;
let retryMs = INITIAL_RETRY_MS;
let reconnectTimer: ReturnType<typeof setTimeout> | undefined;
const listeners = new Set<Listener>();
const stateListeners = new Set<StateListener>();

function openDefault(): SharedSocketLike | null {
  if (typeof WebSocket === "undefined") return null;
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  return new WebSocket(
    `${scheme}://${window.location.host}/ws/student`,
  ) as unknown as SharedSocketLike;
}

function setConnected(next: boolean): void {
  if (connected === next) return;
  connected = next;
  for (const fn of stateListeners) fn(next);
}

function connect(): void {
  if (listeners.size === 0 || socket !== null) return;
  const ws = openDefault();
  if (!ws) {
    setConnected(false);
    return;
  }
  socket = ws;
  ws.onopen = () => {
    retryMs = INITIAL_RETRY_MS;
    setConnected(true);
  };
  ws.onmessage = (event) => {
    let data: StudentWsMessage;
    try {
      const parsed: unknown = JSON.parse(String(event.data));
      if (!parsed || typeof parsed !== "object") return;
      data = parsed as StudentWsMessage;
    } catch {
      return;
    }
    for (const fn of listeners) fn(data);
  };
  ws.onclose = () => {
    if (socket !== ws) return;
    socket = null;
    setConnected(false);
    if (listeners.size === 0) return;
    reconnectTimer = setTimeout(() => {
      reconnectTimer = undefined;
      connect();
    }, retryMs);
    retryMs = Math.min(retryMs * 2, MAX_RETRY_MS);
  };
}

function disconnect(): void {
  if (reconnectTimer !== undefined) {
    clearTimeout(reconnectTimer);
    reconnectTimer = undefined;
  }
  if (socket) {
    const current = socket;
    socket = null;
    current.onopen = null;
    current.onmessage = null;
    current.onclose = null;
    current.close();
  }
  retryMs = INITIAL_RETRY_MS;
  setConnected(false);
}

export function isStudentSocketOpen(): boolean {
  return connected;
}

/** `/ws/student` kanaliga obuna bo'ladi; barcha tinglovchilar bitta ulanishni bo'lishadi. */
export function subscribeStudentSocket(
  listener: Listener,
  onState?: StateListener,
): () => void {
  listeners.add(listener);
  if (onState) {
    stateListeners.add(onState);
    onState(connected);
  }
  if (socket === null && reconnectTimer === undefined) {
    connect();
  }
  return () => {
    listeners.delete(listener);
    if (onState) stateListeners.delete(onState);
    if (listeners.size === 0) {
      disconnect();
    }
  };
}

export function resetStudentSocket(): void {
  listeners.clear();
  stateListeners.clear();
  disconnect();
}
