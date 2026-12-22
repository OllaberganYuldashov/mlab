/** CNT-12, LAB-12, ACC-05 (#602, D-03): talaba bosh sahifasi "Davom ettirish" maqsadini aniqlash. */
import type { ApiSchema } from "./api";

export type TopicProgress = ApiSchema<"TopicProgress">;
export type MyProgress = ApiSchema<"MyProgress">;
export type LabProgress = ApiSchema<"MyLabProgressResponse">;
export type LabProgressItem = LabProgress["items"][number];

/** `AccessWindowRow.topic` va `state` OpenAPI'da `Record<string, unknown>` — shu yerda toraytiriladi. */
export type WindowRow = Omit<ApiSchema<"AccessWindowRow">, "topic" | "state"> & {
  topic: ApiSchema<"TopicRef">;
  state: ApiSchema<"LabState">;
};

export type NextWindowData = Omit<ApiSchema<"MyNextWindow">, "open" | "next"> & {
  open: WindowRow[];
  next: WindowRow | null;
};

export type LabWorkStatus = "submitted" | "in_progress" | "not_started";

export type ContinueTarget =
  | {
      kind: "open_lab";
      to: string;
      code: string;
      title: string;
      closesAt: string | null;
    }
  | {
      kind: "lecture_step";
      to: string;
      code: string;
      title: string;
      step: number;
      total: number;
    }
  | {
      kind: "in_progress_lab";
      to: string;
      code: string;
      title: string;
    }
  | {
      kind: "next_topic";
      to: string;
      code: string;
      title: string;
    }
  | {
      kind: "next_lab";
      to: string;
      code: string;
      title: string;
    }
  | {
      kind: "topics";
      to: "/topics";
    };

/** `"92.00"` -> `"92"`, `"85.50"` -> `"85.5"`, `null` -> `null`. */
export function formatScore(raw: string | null | undefined): string | null {
  if (raw === null || raw === undefined || raw.trim() === "") return null;
  const num = Number(raw);
  if (!Number.isFinite(num)) return raw;
  return Number.isInteger(num) ? String(num) : String(Math.round(num * 100) / 100);
}

export function normalizeLabStatus(
  status: string | null | undefined,
): LabWorkStatus {
  if (status === "completed" || status === "submitted") return "submitted";
  if (status === "in_progress") return "in_progress";
  return "not_started";
}

export function isLabCompleted(
  status: string | null | undefined,
  score: string | null | undefined,
): boolean {
  if (status === "completed") return true;
  if (status === "submitted" && score !== null && score !== undefined) {
    const num = Number(score);
    return Number.isFinite(num) && num >= 100;
  }
  return false;
}

/**
 * Keyingi qadam ustuvorligi (D-03):
 * 1. Hozir ochiq kirish oynasi (100 ball bilan tugatilmagan laboratoriya)
 * 2. Oxirgi jarayondagi ma'ruza qadami (`/topics/{code}?step={N}`)
 * 3. Oxirgi jarayondagi laboratoriya (`/labs/{code}`)
 * 4. Keyingi tugallanmagan ochiq mavzu (ma'ruza yoki lab) / hozir ochiq oyna
 * 5. Zaxira: `/topics`
 */
export function resolveContinueTarget(
  windows: NextWindowData | null,
  topicProgress: MyProgress | null,
  labProgress: LabProgress | null,
): ContinueTarget {
  const labItemsByCode = new Map(
    (labProgress?.items ?? []).map((item) => [item.topic_code, item]),
  );
  const topics = [...(topicProgress?.topics ?? [])].sort(
    (a, b) => a.order - b.order,
  );
  const topicsByCode = new Map(topics.map((topic) => [topic.code, topic]));

  // 1. Ochiq kirish oynasi (hali 100 ball bo'lmagan laboratoriya)
  const openWindows = windows?.open ?? [];
  const activeOpenWindow = openWindows.find((w) => {
    const lp = labItemsByCode.get(w.topic.code);
    const tp = topicsByCode.get(w.topic.code)?.lab;
    return !isLabCompleted(lp?.status ?? tp?.status, lp?.best_score ?? tp?.score);
  });
  if (activeOpenWindow) {
    return {
      kind: "open_lab",
      to: `/labs/${activeOpenWindow.topic.code}`,
      code: activeOpenWindow.topic.code,
      title: activeOpenWindow.topic.title,
      closesAt: activeOpenWindow.state.closes_at,
    };
  }

  // 2. Oxirgi jarayondagi ma'ruza qadami
  const inProgressLectures = topics.filter(
    (topic) =>
      !topic.locked &&
      topic.lecture.total > 0 &&
      topic.lecture.step > 0 &&
      !topic.lecture.completed,
  );
  const lastLecture = inProgressLectures[inProgressLectures.length - 1];
  if (lastLecture) {
    const step = Math.max(
      1,
      Math.min(lastLecture.lecture.step, lastLecture.lecture.total),
    );
    return {
      kind: "lecture_step",
      to: `/topics/${lastLecture.code}?step=${step}`,
      code: lastLecture.code,
      title: lastLecture.title,
      step,
      total: lastLecture.lecture.total,
    };
  }

  // 3. Oxirgi jarayondagi laboratoriya
  const inProgressTopicLabs = topics.filter(
    (topic) =>
      !topic.locked && !topic.locks?.lab && topic.lab?.status === "in_progress",
  );
  const lastTopicLab = inProgressTopicLabs[inProgressTopicLabs.length - 1];
  if (lastTopicLab) {
    return {
      kind: "in_progress_lab",
      to: `/labs/${lastTopicLab.code}`,
      code: lastTopicLab.code,
      title: lastTopicLab.title,
    };
  }
  const inProgressLabItems = (labProgress?.items ?? []).filter(
    (item) => item.status === "in_progress",
  );
  const lastLabItem = inProgressLabItems[inProgressLabItems.length - 1];
  if (lastLabItem) {
    return {
      kind: "in_progress_lab",
      to: `/labs/${lastLabItem.topic_code}`,
      code: lastLabItem.topic_code,
      title: lastLabItem.title,
    };
  }

  // 4. Keyingi tugallanmagan mavzu (ma'ruza yoki lab)
  const nextTopic = topics.find(
    (topic) => !topic.locked && !topic.lecture.completed,
  );
  if (nextTopic) {
    return {
      kind: "next_topic",
      to: `/topics/${nextTopic.code}`,
      code: nextTopic.code,
      title: nextTopic.title,
    };
  }

  const nextLab = topics.find(
    (topic) =>
      !topic.locked &&
      !topic.locks?.lab &&
      topic.lab !== null &&
      topic.lab.status !== "submitted",
  );
  if (nextLab) {
    return {
      kind: "next_lab",
      to: `/labs/${nextLab.code}`,
      code: nextLab.code,
      title: nextLab.title,
    };
  }

  if (openWindows[0]) {
    return {
      kind: "open_lab",
      to: `/labs/${openWindows[0].topic.code}`,
      code: openWindows[0].topic.code,
      title: openWindows[0].topic.title,
      closesAt: openWindows[0].state.closes_at,
    };
  }

  return { kind: "topics", to: "/topics" };
}
