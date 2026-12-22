import type { ApiSchema } from "./api";
import { t } from "./i18n";

export type SequenceLockReason = ApiSchema<"ReasonEnum">;

export interface SequenceLockInfo {
  reason: SequenceLockReason | null;
  detail: string;
  topic: string | null;
}

export function sequenceLockMessage(
  reason: SequenceLockReason | null,
  detail: unknown,
  topic?: string | null,
): string {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (reason === "lecture") return t("sequence.lecture");
  if (reason === "lab") return t("sequence.lab");
  if (reason === "previous_topic") {
    return t("sequence.previous_topic", { title: topic ?? "" });
  }
  return t("sequence.lockedTitle");
}

/** ACC-13 (#603): 403 `sequence_locked` javobini ajratib oladi; boshqa xatolarda `null`. */
export function parseSequenceLock(result: {
  status: number;
  data: unknown;
}): SequenceLockInfo | null {
  if (
    result.status !== 403 ||
    !result.data ||
    typeof result.data !== "object"
  ) {
    return null;
  }
  const body = result.data as {
    code?: unknown;
    reason?: unknown;
    detail?: unknown;
    topic?: unknown;
  };
  if (body.code !== "sequence_locked") return null;
  const reason: SequenceLockReason | null =
    body.reason === "previous_topic" ||
    body.reason === "lecture" ||
    body.reason === "lab"
      ? body.reason
      : null;
  const topic =
    typeof body.topic === "string" && body.topic.trim() ? body.topic : null;
  return {
    reason,
    topic,
    detail: sequenceLockMessage(reason, body.detail, topic),
  };
}

export function lockAction(
  lock: SequenceLockInfo,
  currentTopic?: string,
): { label: string; to: string } {
  if (lock.reason === "previous_topic" && lock.topic) {
    return {
      label: t("sequence.goPrerequisite", { code: lock.topic }),
      to: `/topics/${lock.topic}`,
    };
  }
  if (lock.reason === "lecture" && currentTopic) {
    return {
      label: t("sequence.goLecture"),
      to: `/topics/${currentTopic}`,
    };
  }
  if (lock.reason === "lab" && currentTopic) {
    return {
      label: t("sequence.goLab"),
      to: `/labs/${currentTopic}`,
    };
  }
  return { label: t("notFound.backToTopics"), to: "/topics" };
}
