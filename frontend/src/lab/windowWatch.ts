/**
 * #594 (ACC-06, LAB-05): laboratoriya oynasi holatini kuzatish. `/ws/student` dagi `window.changed`
 * (shu mavzu) kelganda avval oxirgi o'zgarishlar yuboriladi (yopilish oldidan), so'ng siyosat qayta
 * so'raladi; WS ishlamasa — yopiq holatda davriy tekshiruv. Oyna ochilsa `onOpened(policy)`.
 */
import { api, type ApiSchema } from "../api";
import {
  subscribeStudentSocket,
  type StudentWsMessage,
} from "../ws/studentSocket";

export const POLL_MS = 30_000;

export type LabPolicy = ApiSchema<"LabWorkOut">["policy"];

export interface WatchHandlers {
  isClosed: () => boolean;
  onClosing: () => void;
  onOpened: (policy: LabPolicy) => void;
}

interface WatchDeps {
  fetchPolicy: (code: string) => Promise<LabPolicy | null>;
  subscribe: (fn: (message: StudentWsMessage) => void) => () => void;
  every: (fn: () => void, ms: number) => () => void;
}

async function fetchPolicy(code: string): Promise<LabPolicy | null> {
  const result = await api<ApiSchema<"LabWorkOut">>(`/api/labs/${code}/work`);
  return result.ok ? result.data.policy : null;
}

const defaults: WatchDeps = {
  fetchPolicy,
  subscribe: subscribeStudentSocket,
  every: (fn, ms) => {
    const id = setInterval(fn, ms);
    return () => clearInterval(id);
  },
};

export function watchLabWindow(
  code: string,
  handlers: WatchHandlers,
  deps: WatchDeps = defaults,
): () => void {
  let active = true;
  const check = async () => {
    const policy = await deps.fetchPolicy(code);
    if (active && policy && policy !== "closed" && handlers.isClosed())
      handlers.onOpened(policy);
  };
  const unsubscribe = deps.subscribe((message) => {
    if (message.type !== "window.changed" || message.topic !== code) return;
    handlers.onClosing();
    void check();
  });
  const cancel = deps.every(() => {
    if (handlers.isClosed()) void check();
  }, POLL_MS);
  return () => {
    active = false;
    unsubscribe();
    cancel();
  };
}
