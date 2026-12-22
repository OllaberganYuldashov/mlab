import { describe, expect, it } from "vitest";
import type { MonitorTile } from "./live";
import { stepCounts } from "./steps";

function tile(id: number, step: string, submitted = false): MonitorTile {
  return {
    student: { id, full_name: `T${id}` },
    color: submitted ? "green" : "blue",
    step,
    step_since: null,
    errors_on_step: 0,
    last_error: "",
    ai_requests: 0,
    hints_used: 0,
    last_seen: null,
    help_requested_at: null,
    level: null,
    variant: null,
    attempts: 0,
    submitted,
  };
}

const STEPS = [
  { key: "load", title: "Yuklash" },
  { key: "train", title: "O'qitish" },
  { key: "eval", title: "Baholash" },
];

describe("stepCounts (MON-07)", () => {
  it("boshlamagan, har qadam tartibda (0 ham), topshirgan; noma'lum qadam oxirida", () => {
    const rows = stepCounts(STEPS, [
      tile(1, ""),
      tile(2, "train"),
      tile(3, "train"),
      tile(4, "load"),
      tile(5, "train", true),
      tile(6, "old"),
    ]);
    expect(rows.map((r) => [r.key, r.count])).toEqual([
      ["", 1],
      ["load", 1],
      ["train", 2],
      ["eval", 0],
      ["old", 1],
      ["*submitted", 1],
    ]);
    expect(rows[2]?.title).toBe("O'qitish");
    expect(rows[4]?.title).toBe("old");
  });

  it("bo'sh guruh — hamma qator 0", () => {
    expect(stepCounts(STEPS, []).every((r) => r.count === 0)).toBe(true);
  });
});
