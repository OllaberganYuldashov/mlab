import { describe, expect, it } from "vitest";
import messages from "../i18n/uz.json";
import type { MonitorTile, PresenceEntry } from "./live";
import {
  countByColor,
  filterTiles,
  formatActivity,
  groupTiles,
  isEntryOnline,
  pickInitialTopic,
  PRIORITY_COLORS,
  sortTiles,
  type PresenceRecord,
} from "./model";

function tile(
  id: number,
  name: string,
  patch: Partial<MonitorTile> = {},
): MonitorTile {
  return {
    student: { id, full_name: name },
    color: "blue",
    step: "train",
    step_since: null,
    errors_on_step: 0,
    last_error: "",
    ai_requests: 0,
    hints_used: 0,
    last_seen: null,
    help_requested_at: null,
    level: "B",
    variant: 1,
    attempts: 1,
    submitted: false,
    ...patch,
  };
}

function presence(
  id: number,
  online: boolean,
  activity: PresenceEntry["activity"] = null,
  receivedAt = 1000,
): PresenceRecord {
  return {
    entry: {
      student: { id, hemis_id: `30000000000${id}`, full_name: `Talaba ${id}` },
      online,
      last_seen: online ? "2026-12-22T05:00:00Z" : null,
      activity,
    },
    receivedAt,
  };
}

describe("monitor model: saralash, guruhlash, filtr, onlayn holat (MON-09, #581)", () => {
  it("ustuvorlik tartibi: yordam (red) -> qiynalmoqda (yellow) -> ishlayapti (blue) -> faol emas (gray) -> topshirdi (green)", () => {
    expect(PRIORITY_COLORS).toEqual(["red", "yellow", "blue", "gray", "green"]);

    const tiles = [
      tile(1, "Topshirgan", { color: "green", submitted: true }),
      tile(2, "Faol Emas", { color: "gray" }),
      tile(3, "Ishlayapti", { color: "blue" }),
      tile(4, "Qiynalmoqda", { color: "yellow" }),
      tile(5, "Yordam Kecha", {
        color: "red",
        help_requested_at: "2026-12-22T05:05:00Z",
      }),
      tile(6, "Yordam Oldin", {
        color: "red",
        help_requested_at: "2026-12-22T05:01:00Z",
      }),
      tile(7, "Qizil Yordamsiz", { color: "red", help_requested_at: null }),
    ];

    const sorted = sortTiles(tiles);
    expect(sorted.map((t) => t.student.id)).toEqual([6, 5, 7, 4, 3, 2, 1]);
  });

  it("bir xil holat ichida onlayn talabalar oflayndan oldin, keyin FIO bo'yicha", () => {
    const tiles = [
      tile(1, "Zokirov", { color: "blue" }),
      tile(2, "Aliyev", { color: "blue" }),
      tile(3, "Karimov", { color: "blue" }),
    ];
    const map = new Map<number, PresenceRecord>([
      [1, presence(1, true, { kind: "lab", topic: "M04", step: "", path: "" })],
      [2, presence(2, false)],
      [3, presence(3, true, { kind: "lab", topic: "M04", step: "", path: "" })],
    ]);
    const sorted = sortTiles(tiles, map, 1000, 60);
    expect(sorted.map((t) => t.student.id)).toEqual([3, 1, 2]);
  });

  it("3 ta ustuvor guruh: Diqqat talab (red, yellow), Faol (blue), Qolganlar (gray, green); bo'sh guruh yashiriladi", () => {
    const tiles = sortTiles([
      tile(1, "A", { color: "green", submitted: true }),
      tile(2, "B", { color: "red", help_requested_at: "2026-12-22T05:01:00Z" }),
      tile(3, "C", { color: "yellow" }),
      tile(4, "D", { color: "blue" }),
      tile(5, "E", { color: "gray" }),
    ]);

    const groups = groupTiles(tiles);
    expect(groups.map((g) => g.key)).toEqual(["attention", "active", "rest"]);
    expect(groups[0]?.tiles.map((t) => t.student.id)).toEqual([2, 3]);
    expect(groups[1]?.tiles.map((t) => t.student.id)).toEqual([4]);
    expect(groups[2]?.tiles.map((t) => t.student.id)).toEqual([5, 1]);

    // Faqat Faol talaba bo'lsa, faqat bitta guruh qaytadi.
    const onlyActive = groupTiles([tile(4, "D", { color: "blue" })]);
    expect(onlyActive.map((g) => g.key)).toEqual(["active"]);
  });

  it("filtr: holat va 'Faqat onlayn' birgalikda ishlaydi, sanoqlar to'g'ri", () => {
    const tiles = sortTiles([
      tile(1, "A", { color: "red" }),
      tile(2, "B", { color: "yellow" }),
      tile(3, "C", { color: "blue" }),
      tile(4, "D", { color: "blue" }),
    ]);
    const map = new Map<number, PresenceRecord>([
      [1, presence(1, true)],
      [2, presence(2, false)],
      [3, presence(3, true)],
      [4, presence(4, false)],
    ]);

    expect(filterTiles(tiles, { status: "blue", onlineOnly: false }, map, 1000, 60).map((t) => t.student.id)).toEqual([3, 4]);
    expect(filterTiles(tiles, { status: null, onlineOnly: true }, map, 1000, 60).map((t) => t.student.id)).toEqual([1, 3]);
    expect(filterTiles(tiles, { status: "blue", onlineOnly: true }, map, 1000, 60).map((t) => t.student.id)).toEqual([3]);

    expect(countByColor(tiles, false, map, 1000, 60)).toEqual({
      all: 4,
      online: 2,
      red: 1,
      yellow: 1,
      blue: 2,
      gray: 0,
      green: 0,
    });
    expect(countByColor(tiles, true, map, 1000, 60)).toEqual({
      all: 2,
      online: 2,
      red: 1,
      yellow: 0,
      blue: 1,
      gray: 0,
      green: 0,
    });
  });

  it("isEntryOnline vaqt oynasidan o'tgach oflaynga aylanadi", () => {
    const rec = presence(1, true, null, 10_000);
    expect(isEntryOnline(rec, 40_000, 60)).toBe(true);
    expect(isEntryOnline(rec, 70_000, 60)).toBe(true);
    expect(isEntryOnline(rec, 70_001, 60)).toBe(false);
    expect(isEntryOnline(presence(1, false, null, 10_000), 10_000, 60)).toBe(false);
    expect(isEntryOnline(undefined, 10_000, 60)).toBe(false);
  });

  it("formatActivity ma'ruza, lab, test va boshqa sahifani o'zbekcha formatlaydi", () => {
    expect(
      formatActivity(
        presence(1, true, { kind: "lecture", topic: "M04", step: "3", path: "/topics/M04" }).entry,
        true,
      ),
    ).toBe(`${messages["monitor.activity.lecture"]} M04 · 3-qadam`);
    expect(
      formatActivity(
        presence(1, true, { kind: "lab", topic: "M04", step: "train", path: "/labs/M04" }).entry,
        true,
      ),
    ).toBe(`${messages["monitor.activity.lab"]} M04 · train`);
    expect(
      formatActivity(
        presence(1, true, { kind: "quiz", topic: "M04", step: "", path: "/topics/M04/quiz" }).entry,
        true,
      ),
    ).toBe(`${messages["monitor.activity.quiz"]} M04`);
    expect(
      formatActivity(
        presence(1, true, { kind: "other", topic: null, step: "", path: "/" }).entry,
        true,
      ),
    ).toBe(messages["monitor.activity.other"]);
    expect(
      formatActivity(
        presence(1, false, { kind: "lab", topic: "M04", step: "", path: "" }).entry,
        false,
      ),
    ).toBe("");
  });

  it("pickInitialTopic ochiq oynali mavzuni avtomatik tanlaydi; bo'lmasa birinchisini", () => {
    expect(
      pickInitialTopic([
        { topic: { code: "M01", title: "Kirish" }, state: { status: "closed" } },
        { topic: { code: "M04", title: "Regressiya" }, state: { status: "open" } },
      ]),
    ).toBe("M04");
    expect(
      pickInitialTopic([
        { topic: { code: "M01", title: "Kirish" }, state: { status: "closed" } },
        { topic: { code: "M02", title: "Ikkinchi" }, state: { status: "upcoming" } },
      ]),
    ).toBe("M01");
    expect(pickInitialTopic([])).toBe("");
  });
});
