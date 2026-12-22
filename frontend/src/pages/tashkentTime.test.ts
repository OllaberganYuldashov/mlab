/** ACC-03, ACC-04 (#605): Asia/Tashkent (UTC+05:00) datetime-local <-> ISO-8601 birlik testlari. */
import { describe, expect, it } from "vitest";
import { isoToTashkentLocal, tashkentLocalToIso } from "./tashkentTime";

describe("tashkentTime (Asia/Tashkent UTC+05:00)", () => {
  it("tashkentLocalToIso: YYYY-MM-DDTHH:mm ni +05:00 sifatida ISO UTC ga aylantiradi", () => {
    expect(tashkentLocalToIso("2026-12-25T14:30")).toBe("2026-12-25T09:30:00.000Z");
    expect(tashkentLocalToIso("2026-12-01T10:00")).toBe("2026-12-01T05:00:00.000Z");
    // Yarim tundan o'tish: 01:30 Toshkent = oldingi kun 20:30 UTC
    expect(tashkentLocalToIso("2026-12-25T01:30")).toBe("2026-12-24T20:30:00.000Z");
    // Yil chegarasi: 2027-01-01 00:15 Toshkent = 2026-12-31 19:15 UTC
    expect(tashkentLocalToIso("2027-01-01T00:15")).toBe("2026-12-31T19:15:00.000Z");
    // Kabisa yili
    expect(tashkentLocalToIso("2028-02-29T00:00")).toBe("2028-02-28T19:00:00.000Z");
    // Soniyalar bilan kiritilsa ham qabul qilinadi
    expect(tashkentLocalToIso("2026-12-25T14:30:45")).toBe("2026-12-25T09:30:45.000Z");
  });

  it("tashkentLocalToIso: host vaqt zonasidan qat'i nazar aniq +05:00 siljishni saqlaydi", () => {
    const iso = tashkentLocalToIso("2026-07-15T12:00");
    expect(iso).not.toBeNull();
    const utcMs = Date.parse(iso as string);
    const asIfUtcMs = Date.UTC(2026, 6, 15, 12, 0, 0);
    // 12:00 Toshkent == 07:00 UTC -> farq aynan +5 soat
    expect(asIfUtcMs - utcMs).toBe(5 * 60 * 60 * 1000);
  });

  it("tashkentLocalToIso: noto'g'ri yoki bo'sh qiymatlar uchun null qaytaradi", () => {
    expect(tashkentLocalToIso("")).toBeNull();
    expect(tashkentLocalToIso("   ")).toBeNull();
    expect(tashkentLocalToIso("emas")).toBeNull();
    expect(tashkentLocalToIso("25.12.2026 14:30")).toBeNull();
    expect(tashkentLocalToIso("2026-02-29T10:00")).toBeNull();
    expect(tashkentLocalToIso("2026-02-31T10:00")).toBeNull();
    expect(tashkentLocalToIso("2026-04-31T10:00")).toBeNull();
    expect(tashkentLocalToIso("2026-13-01T10:00")).toBeNull();
    expect(tashkentLocalToIso("2026-12-01T24:00")).toBeNull();
    expect(tashkentLocalToIso("2026-12-01T10:60")).toBeNull();
  });

  it("isoToTashkentLocal: har qanday ISO ofsetni Asia/Tashkent YYYY-MM-DDTHH:mm ga o'giradi", () => {
    expect(isoToTashkentLocal("2026-12-25T09:30:00Z")).toBe("2026-12-25T14:30");
    expect(isoToTashkentLocal("2026-12-25T09:30:00.000Z")).toBe("2026-12-25T14:30");
    expect(isoToTashkentLocal("2026-12-25T14:30:00+05:00")).toBe("2026-12-25T14:30");
    expect(isoToTashkentLocal("2026-12-25T04:30:00-05:00")).toBe("2026-12-25T14:30");
    // Yarim tundan o'tish: 2026-12-01 19:05 UTC = 2026-12-02 00:05 Toshkent
    expect(isoToTashkentLocal("2026-12-01T19:05:00Z")).toBe("2026-12-02T00:05");
    // Yil chegarasi: 2026-12-31 19:15 UTC = 2027-01-01 00:15 Toshkent
    expect(isoToTashkentLocal("2026-12-31T19:15:00Z")).toBe("2027-01-01T00:15");
  });

  it("isoToTashkentLocal: bo'sh yoki noto'g'ri qiymatlar uchun bo'sh satr qaytaradi", () => {
    expect(isoToTashkentLocal(null)).toBe("");
    expect(isoToTashkentLocal(undefined)).toBe("");
    expect(isoToTashkentLocal("")).toBe("");
    expect(isoToTashkentLocal("not-a-date")).toBe("");
  });

  it("ikki yo'nalishda ham to'liq teskari (round-trip) ishlaydi", () => {
    const samples = [
      "2026-01-01T00:00",
      "2026-06-15T23:59",
      "2026-12-25T14:30",
      "2028-02-29T04:59",
    ];
    for (const local of samples) {
      const iso = tashkentLocalToIso(local);
      expect(iso).not.toBeNull();
      expect(isoToTashkentLocal(iso)).toBe(local);
    }
  });
});
