import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import HelpQueue from "./HelpQueue";
import { helpQueue } from "./queue";
import type { MonitorTile } from "./live";

function tile(id: number, name: string, help: string | null): MonitorTile {
  return {
    student: { id, full_name: name },
    color: help ? "red" : "blue",
    step: "",
    step_since: null,
    errors_on_step: 0,
    last_error: "",
    ai_requests: 0,
    hints_used: 0,
    last_seen: null,
    help_requested_at: help,
    level: null,
    variant: null,
    attempts: 0,
    submitted: false,
  };
}

const TILES = [
  tile(1, "Aliyev Vali", "2026-12-01T05:09:00Z"),
  tile(2, "Karimova Oygul", null),
  tile(3, "Toshev Bek", "2026-12-01T05:02:00Z"),
];

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("MON-04: yordam navbati (o'qituvchi)", () => {
  it("faqat so'raganlar, so'ralgan vaqt bo'yicha", () => {
    expect(helpQueue(TILES).map((x) => x.student.id)).toEqual([3, 1]);
  });

  it("'Ko'rildi' serverga ketadi va yangi plitka qaytariladi; xato — xabar", async () => {
    let ok = true;
    const calls = mockApi({
      "POST /api/sections/5/monitoring/help/3/seen": () =>
        ok
          ? { status: 200, body: tile(3, "Toshev Bek", null) }
          : { status: 404 },
    });
    const onSeen = vi.fn();
    render(
      <HelpQueue sectionId={5} topic="M07" tiles={TILES} onSeen={onSeen} />,
    );
    const user = userEvent.setup();
    expect(screen.getByRole("heading", { name: /\(2\)/ })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: /\(2\)/ })).toHaveClass(
      "help-queue",
      "help-queue-active",
    );
    const items = within(screen.getByRole("list")).getAllByRole("listitem");
    expect(items[0]).toHaveTextContent("Toshev Bek");
    await user.click(
      screen.getByRole("button", { name: "Toshev Bek: ko'rildi" }),
    );
    expect(calls.find((c) => c.method === "POST")?.body).toEqual({
      topic: "M07",
    });
    expect(onSeen).toHaveBeenCalledWith(
      expect.objectContaining({ help_requested_at: null }),
    );
    ok = false;
    await user.click(
      screen.getByRole("button", { name: "Toshev Bek: ko'rildi" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["monitor.queue.failed"],
    );
  });

  it("navbat bo'sh", () => {
    render(
      <HelpQueue
        sectionId={5}
        topic="M07"
        tiles={[TILES[1] as MonitorTile]}
        onSeen={vi.fn()}
      />,
    );
    expect(
      screen.getByText(messages["monitor.queue.empty"]),
    ).toBeInTheDocument();
    expect(screen.getByRole("region", { name: /\(0\)/ })).not.toHaveClass(
      "help-queue-active",
    );
  });
});
