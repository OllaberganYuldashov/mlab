import type { ApiSchema } from "../api";
import { t } from "../i18n";

export type TopicProgress = ApiSchema<"TopicProgress">;
export type BadgeTone = "ok" | "info" | "warn" | "idle";

export interface TopicStatusBadge {
  kind: "lecture" | "quiz" | "lab";
  status: string;
  tone: BadgeTone;
  icon: string;
  label: string;
}

/** Serverdan kelgan o'nlik ballni (`"90.00"`, `"85.50"`) qisqa ko'rinishga keltiradi. */
export function formatTopicScore(score: string): string {
  return score.includes(".") ? score.replace(/\.?0+$/, "") : score;
}

/**
 * CNT-12, LAB-12 (#601, D-09): har mavzu uchun 3 ta nointeraktiv holat belgisi (belgi + matn, faqat rang emas).
 */
export function buildTopicBadges(progress: TopicProgress): TopicStatusBadge[] {
  const badges: TopicStatusBadge[] = [];

  if (progress.lecture.completed) {
    badges.push({
      kind: "lecture",
      status: "completed",
      tone: "ok",
      icon: "✓",
      label: t("topics.status.lecture.completed"),
    });
  } else if (progress.lecture.step > 0 && progress.lecture.total > 0) {
    badges.push({
      kind: "lecture",
      status: "in_progress",
      tone: "info",
      icon: "◐",
      label: t("topics.status.lecture.inProgress", {
        step: progress.lecture.step,
        total: progress.lecture.total,
      }),
    });
  } else {
    badges.push({
      kind: "lecture",
      status: "not_started",
      tone: "idle",
      icon: "○",
      label: t("topics.status.lecture.notStarted"),
    });
  }

  if (progress.quiz.attempted) {
    badges.push({
      kind: "quiz",
      status: "attempted",
      tone: "ok",
      icon: "✓",
      label:
        progress.quiz.best !== null
          ? t("topics.status.quiz.best", { percent: progress.quiz.best })
          : t("topics.status.quiz.attempted"),
    });
  } else {
    badges.push({
      kind: "quiz",
      status: "not_started",
      tone: "idle",
      icon: "○",
      label: t("topics.status.quiz.notStarted"),
    });
  }

  if (progress.lab !== null) {
    if (progress.lab.status === "submitted") {
      badges.push({
        kind: "lab",
        status: "submitted",
        tone: "ok",
        icon: "✓",
        label:
          progress.lab.score !== null
            ? t("topics.status.lab.submittedScore", {
                score: formatTopicScore(progress.lab.score),
              })
            : t("topics.status.lab.submitted"),
      });
    } else if (progress.lab.status === "in_progress") {
      badges.push({
        kind: "lab",
        status: "in_progress",
        tone: "warn",
        icon: "◐",
        label: t("topics.status.lab.inProgress"),
      });
    } else {
      badges.push({
        kind: "lab",
        status: "not_started",
        tone: "idle",
        icon: "○",
        label: t("topics.status.lab.notStarted"),
      });
    }
  }

  return badges;
}
