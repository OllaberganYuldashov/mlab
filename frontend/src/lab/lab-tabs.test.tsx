/** UI-10, NFR-15 (#767): chap panel tab'lari — klaviatura bilan yurish, ko'rib chiqish rejimi, urinishlar soni. */
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { afterEach, expect, it } from "vitest";
import messages from "../i18n/uz.json";
import LabTabs, { type LeftTab } from "./LabTabs";

afterEach(cleanup);

function Harness({ preview = false }: { preview?: boolean }) {
  const [active, setActive] = useState<LeftTab>("task");
  return <LabTabs active={active} onSelect={setActive} attempts={3} preview={preview} />;
}

const selected = () => screen.getByRole("tab", { selected: true });

it("strelkalar, Home va End tab'ni tanlaydi va fokusni ko'chiradi (chetidan aylanib)", async () => {
  const user = userEvent.setup();
  render(<Harness />);
  await user.click(screen.getByRole("tab", { name: messages["lab.tabs.task"] }));
  for (const [key, id] of [
    ["{ArrowRight}", "lab-tab-comments"],
    ["{ArrowRight}", "lab-tab-attempts"],
    ["{ArrowRight}", "lab-tab-task"],
    ["{ArrowLeft}", "lab-tab-attempts"],
    ["{Home}", "lab-tab-task"],
    ["{End}", "lab-tab-attempts"],
    ["a", "lab-tab-attempts"],
  ] as const) {
    await user.keyboard(key);
    expect(selected()).toHaveAttribute("id", id);
    expect(selected()).toHaveFocus();
  }
  expect(selected()).toHaveTextContent("3");
});

it("ko'rib chiqish rejimida izohlar tab'i yo'q", async () => {
  const user = userEvent.setup();
  render(<Harness preview />);
  expect(screen.getAllByRole("tab")).toHaveLength(2);
  await user.click(screen.getByRole("tab", { name: messages["lab.tabs.task"] }));
  await user.keyboard("{ArrowRight}");
  expect(selected()).toHaveAttribute("id", "lab-tab-attempts");
});
