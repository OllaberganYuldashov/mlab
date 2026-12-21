/** #582 (MON-10, J2): o'qituvchi yuqori panelida "Jonli (N)" chipi va onlaynlar ro'yxati. */
import {
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ApiSchema } from "../api";
import messages from "../i18n/uz.json";
import SiteHeader from "../SiteHeader";
import { mockApi } from "../test-utils";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const TEACHER = {
  hemis_id: "T1",
  full_name: "O'qituvchi",
  role: "instructor" as const,
  direction: null,
  must_change_password: false,
  photo_url: null,
};

const LIVE: ApiSchema<"LiveCount"> = {
  count: 2,
  students: [
    {
      student: { id: 1, hemis_id: "111", full_name: "Ali Valiyev" },
      online: true,
      last_seen: "2026-12-20T10:00:00+05:00",
      activity: { kind: "lab", topic: "M03", step: "", path: "/labs/M03" },
      section: { id: 7, name: "ML-1" },
    },
    {
      student: { id: 2, hemis_id: "222", full_name: "Vali Aliyev" },
      online: true,
      last_seen: "2026-12-20T10:00:00+05:00",
      activity: null,
      section: { id: 7, name: "ML-1" },
    },
  ],
};

describe("Jonli (N) chipi (#582)", () => {
  it("o'qituvchi: soni, bosilganda ro'yxat; Escape yopadi va fokus tugmaga qaytadi", async () => {
    mockApi({ "GET /api/me/live-count": () => ({ status: 200, body: LIVE }) });
    render(<SiteHeader me={TEACHER} />);
    const chip = await screen.findByRole("button", {
      name: messages["live.chip"].replace("{n}", "2"),
    });
    expect(chip).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(chip);
    const list = screen.getByRole("region", { name: messages["live.title"] });
    expect(within(list).getByText("Ali Valiyev")).toBeInTheDocument();
    expect(within(list).getByText(/M03/)).toBeInTheDocument();
    expect(within(list).getAllByText(/ML-1/)).toHaveLength(2);
    await userEvent.keyboard("{Escape}");
    expect(
      screen.queryByRole("region", { name: messages["live.title"] }),
    ).toBeNull();
    expect(chip).toHaveFocus();
  });

  it("hech kim yo'q — bo'sh holat matni", async () => {
    mockApi({
      "GET /api/me/live-count": () => ({
        status: 200,
        body: { count: 0, students: [] },
      }),
    });
    render(<SiteHeader me={TEACHER} />);
    await userEvent.click(
      await screen.findByRole("button", {
        name: messages["live.chip"].replace("{n}", "0"),
      }),
    );
    expect(screen.getByText(messages["live.empty"])).toBeInTheDocument();
  });

  it("talabaga chip ko'rsatilmaydi va so'rov ketmaydi; xato — chip yo'q", async () => {
    const calls = mockApi({});
    render(<SiteHeader me={{ ...TEACHER, role: "student" }} />);
    await waitFor(() =>
      expect(calls.some((c) => c.path === "/api/me/live-count")).toBe(false),
    );
    expect(screen.queryByRole("button", { name: /Jonli/ })).toBeNull();
    cleanup();
    const calls2 = mockApi({
      "GET /api/me/live-count": () => ({ status: 500 }),
    });
    render(<SiteHeader me={TEACHER} />);
    await waitFor(() =>
      expect(calls2.some((c) => c.path === "/api/me/live-count")).toBe(true),
    );
    expect(screen.queryByRole("button", { name: /Jonli/ })).toBeNull();
  });
});
