/**
 * "Topshirish" (I3-09; AGR-02, AGR-04, AGR-05, AGR-06): server API va urinish holatini kuzatish.
 * Holat manbai — server (`GET /api/submissions/{id}`). WebSocket `submission.status` xabari faqat "hozir qayta
 * so'ra" signali: xabar yo'qolsa ham (Redis uzilishi, tarmoq) zaxira so'rov holatni baribir yangilaydi.
 */
import { api, type ApiResult, type ApiSchema } from "../api";
import { subscribeStudentSocket } from "../ws/studentSocket";

export type SubmissionStatus = ApiSchema<"SubmissionOutStatusEnum">;
export type SubmissionPolicy = ApiSchema<"SubmissionPolicyEnum">;
/** INT-02: tushunish savollari holati. */
export type Understanding = ApiSchema<"UnderstandingEnum">;

export type ResultTest = ApiSchema<"ResultTest">;
export type ResultStep = ApiSchema<"ResultStep">;

/** Ro'yxat (`SubmissionItem`) va batafsil (`SubmissionDetailOut`) javoblarni birlashtiruvchi tip. */
export type Submission = ApiSchema<"SubmissionItem"> &
  Partial<Pick<ApiSchema<"SubmissionDetailOut">, "result" | "questions">>;

export type SubmissionList = ApiSchema<"SubmissionListOut">;

export const isOpen = (s: Pick<Submission, "status">): boolean =>
  s.status === "queued" || s.status === "running";

/** `lab` — laboratoriya (AGR-02), `independent` — mustaqil topshiriq (AGR-07, ACC-10, #593). */
export type SubmitTarget = "lab" | "independent";

const submissionsPath = (
  code: string,
  target: SubmitTarget,
  previewSectionId?: number,
): string => {
  if (previewSectionId !== undefined) {
    return `/api/sections/${previewSectionId}/preview/labs/${code}/submissions`;
  }
  return target === "independent"
    ? `/api/labs/${code}/independent/submissions`
    : `/api/labs/${code}/submissions`;
};

export function listSubmissions(
  code: string,
  target: SubmitTarget = "lab",
  previewSectionId?: number,
): Promise<ApiResult<SubmissionList>> {
  return api<SubmissionList>(submissionsPath(code, target, previewSectionId));
}

export function submitCode(
  code: string,
  source: string,
  target: SubmitTarget = "lab",
  previewSectionId?: number,
): Promise<ApiResult<Submission>> {
  return api<Submission>(submissionsPath(code, target, previewSectionId), {
    method: "POST",
    body: { code: source },
  });
}

export function answerQuestions(
  id: number,
  answers: number[],
): Promise<ApiResult<Submission>> {
  return api<Submission>(`/api/submissions/${id}/answers`, {
    method: "POST",
    body: { answers },
  });
}

export function getSubmission(
  id: number,
  preview?: { sectionId: number; code: string },
): Promise<ApiResult<Submission>> {
  const url = preview
    ? `/api/sections/${preview.sectionId}/preview/labs/${preview.code}/submissions/${id}`
    : `/api/submissions/${id}`;
  return api<Submission>(url);
}

interface SocketLike {
  onmessage: ((event: { data: string }) => void) | null;
  onclose: (() => void) | null;
  close(): void;
}

/** Zaxira so'rov oralig'i: WebSocket xabari kelmasa ham holat shuncha vaqtda yangilanadi. */
export const POLL_MS = 5000;

/**
 * Bitta urinishni tugaguncha kuzatadi: WebSocket xabari yoki har `POLL_MS` da — `GET`. Tugagach (done/error)
 * yoki `stop()` da ulanish va taymer yopiladi. Bir vaqtda bitta so'rov (ketma-ket xabarlar so'rov yog'dirmaydi).
 */
export function watchSubmission(
  id: number,
  onUpdate: (submission: Submission) => void,
  options: {
    fetch?: (id: number) => Promise<ApiResult<Submission>>;
    socket?: () => SocketLike | null;
    pollMs?: number;
    useStudentSocket?: boolean;
  } = {},
): () => void {
  const fetchOne = options.fetch ?? getSubmission;
  const pollMs = options.pollMs ?? POLL_MS;
  let stopped = false;
  let inFlight = false;
  let again = false;
  let socket: SocketLike | null = null;
  let unsubscribeShared: (() => void) | null = null;

  const stop = () => {
    if (stopped) return;
    stopped = true;
    clearInterval(timer);
    unsubscribeShared?.();
    unsubscribeShared = null;
    if (socket) {
      socket.onclose = null;
      socket.close();
    }
  };

  const refresh = async () => {
    if (stopped) return;
    if (inFlight) {
      again = true;
      return;
    }
    inFlight = true;
    try {
      const res = await fetchOne(id);
      if (!stopped && res.ok) {
        onUpdate(res.data);
        if (!isOpen(res.data)) stop();
      }
    } finally {
      inFlight = false;
      if (again && !stopped) {
        again = false;
        void refresh();
      }
    }
  };

  const connect = () => {
    if (stopped || !options.socket) return;
    socket = options.socket();
    if (!socket) return;
    socket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data) as {
          type?: string;
          id?: number;
        };
        if (message.type === "submission.status" && message.id === id)
          void refresh();
      } catch {
        // Tushunarsiz xabar — e'tiborsiz (holat baribir so'rov bilan yangilanadi).
      }
    };
    // Uzilsa — keyingi zaxira so'rovda qayta ulanamiz (server 15 daqiqada yopadi).
    socket.onclose = () => {
      socket = null;
    };
  };

  const timer = setInterval(() => {
    if (options.socket && !socket) connect();
    void refresh();
  }, pollMs);
  if (options.socket) {
    connect();
  } else if (options.useStudentSocket !== false) {
    unsubscribeShared = subscribeStudentSocket((message) => {
      if (message.type === "submission.status" && message.id === id) {
        void refresh();
      }
    });
  }
  return stop;
}
