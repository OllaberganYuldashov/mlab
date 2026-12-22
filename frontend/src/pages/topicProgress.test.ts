import { describe, expect, it } from "vitest";
import type { ApiSchema } from "../api";
import { buildTopicBadges, formatTopicScore } from "./topicProgress";

type TopicProgress = ApiSchema<"TopicProgress">;

function makeProgress(overrides: Partial<TopicProgress> = {}): TopicProgress {
  return {
    code: "M01",
    title: "ML asoslari",
    order: 1,
    lecture: { step: 0, total: 5, completed: false },
    quiz: { attempted: false, best: null },
    lab: { status: "not_started", score: null },
    independent: null,
    locked: false,
    lock_reason: null,
    locks: { topic: null, lab: null, quiz: null },
    ...overrides,
  };
}

describe("topicProgress (#601, CNT-12, LAB-12)", () => {
  it("formatTopicScore kasr oxiridagi ortiqcha nollarni olib tashlaydi", () => {
    expect(formatTopicScore("90.00")).toBe("90");
    expect(formatTopicScore("100.00")).toBe("100");
    expect(formatTopicScore("0.00")).toBe("0");
    expect(formatTopicScore("85.50")).toBe("85.5");
    expect(formatTopicScore("72.25")).toBe("72.25");
    expect(formatTopicScore("88")).toBe("88");
  });

  it("barchasi boshlanmagan holat: 3 ta belgi (belgi + matn, idle)", () => {
    const badges = buildTopicBadges(makeProgress());
    expect(badges).toEqual([
      {
        kind: "lecture",
        status: "not_started",
        tone: "idle",
        icon: "○",
        label: "Ma'ruza: ko'rilmagan",
      },
      {
        kind: "quiz",
        status: "not_started",
        tone: "idle",
        icon: "○",
        label: "Test: ishlanmagan",
      },
      {
        kind: "lab",
        status: "not_started",
        tone: "idle",
        icon: "○",
        label: "Lab: boshlanmagan",
      },
    ]);
  });

  it("barchasi yakunlangan holat: ma'ruza ko'rilgan, test foizi, lab bali", () => {
    const badges = buildTopicBadges(
      makeProgress({
        lecture: { step: 5, total: 5, completed: true },
        quiz: { attempted: true, best: 85 },
        lab: { status: "submitted", score: "90.00" },
      }),
    );
    expect(badges).toEqual([
      {
        kind: "lecture",
        status: "completed",
        tone: "ok",
        icon: "✓",
        label: "Ma'ruza: ko'rilgan",
      },
      {
        kind: "quiz",
        status: "attempted",
        tone: "ok",
        icon: "✓",
        label: "Test: 85%",
      },
      {
        kind: "lab",
        status: "submitted",
        tone: "ok",
        icon: "✓",
        label: "Lab: topshirilgan (90)",
      },
    ]);
  });

  it("jarayondagi ma'ruza va laboratoriya: qadam soni va jarayonda belgisi", () => {
    const badges = buildTopicBadges(
      makeProgress({
        lecture: { step: 2, total: 5, completed: false },
        quiz: { attempted: true, best: null },
        lab: { status: "in_progress", score: null },
      }),
    );
    expect(badges).toEqual([
      {
        kind: "lecture",
        status: "in_progress",
        tone: "info",
        icon: "◐",
        label: "Ma'ruza: 2/5 qadam",
      },
      {
        kind: "quiz",
        status: "attempted",
        tone: "ok",
        icon: "✓",
        label: "Test: ishlangan",
      },
      {
        kind: "lab",
        status: "in_progress",
        tone: "warn",
        icon: "◐",
        label: "Lab: jarayonda",
      },
    ]);
  });

  it("ballsiz topshirilgan lab va labsiz mavzu to'g'ri ko'rsatiladi", () => {
    const submittedNoScore = buildTopicBadges(
      makeProgress({
        lab: { status: "submitted", score: null },
      }),
    );
    expect(submittedNoScore[2]).toEqual({
      kind: "lab",
      status: "submitted",
      tone: "ok",
      icon: "✓",
      label: "Lab: topshirilgan",
    });

    const noLab = buildTopicBadges(
      makeProgress({
        lecture: { step: 0, total: 0, completed: false },
        lab: null,
      }),
    );
    expect(noLab).toHaveLength(2);
    expect(noLab[0]?.status).toBe("not_started");
    expect(noLab.some((b) => b.kind === "lab")).toBe(false);
  });
});
