import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import { buildGlossaryMap, type GlossaryTerm } from "./glossary";
import { GlossaryPopover } from "./GlossaryPopover";
import messages from "./i18n/uz.json";
import { Markdown } from "./Markdown.view";

afterEach(cleanup);

const OVERFITTING: GlossaryTerm = {
  slug: "overfitting",
  term: "Overfitting (qayta o'qitish)",
  definition: "Model shovqinni yodlab olib, yangi ma'lumotda yomon ishlashi.",
  example: "Train 99%, test 62%.",
  topics: ["M05", "M06"],
};

describe("CNT-02 (#357): Markdown [[atama]] va GlossaryPopover", () => {
  it("[[atama]] va [[ko'rinadigan matn|atama]] havolalarini popover bilan chiqaradi", async () => {
    const map = buildGlossaryMap([OVERFITTING]);
    const user = userEvent.setup();

    render(
      <Markdown
        text={"Birinchi [[overfitting]], ikkinchi [[qayta o'qitish|Overfitting (qayta o'qitish)]], noma'lum [[yoq]], va HTML [[<script>alert(1)</script>|overfitting]]."}
        renderGlossaryTerm={(label, target, key) => {
          const entry = map.get(target.toLowerCase());
          return entry ? <GlossaryPopover key={key} label={label} entry={entry} /> : label;
        }}
      />,
    );

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.querySelector("script")).toBeNull();
    expect(screen.getByText(/noma'lum yoq/)).toBeInTheDocument();

    const trigger = screen.getByRole("button", { name: "overfitting" });
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(trigger).toHaveAttribute("aria-haspopup", "dialog");

    await user.click(trigger);
    expect(trigger).toHaveAttribute("aria-expanded", "true");
    const dialog = screen.getByRole("dialog", { name: OVERFITTING.term });
    expect(dialog).toHaveTextContent(OVERFITTING.definition);
    expect(dialog).toHaveTextContent(OVERFITTING.example);
    expect(screen.getByRole("link", { name: "M05" })).toHaveAttribute("href", "/topics/M05");

    // Escape bosilganda yopiladi va fokus tugmaga qaytadi
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(document.activeElement).toBe(trigger);

    // Tashqariga bosilganda ham yopiladi
    const pipedTrigger = screen.getByRole("button", { name: "qayta o'qitish" });
    await user.click(pipedTrigger);
    expect(screen.getByRole("dialog", { name: OVERFITTING.term })).toBeInTheDocument();
    await user.click(document.body);
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("mobil tor ekranda ham popover ko'rinish chegarasidan chiqmaydi", async () => {
    const origW = window.innerWidth;
    const origH = window.innerHeight;
    Object.defineProperty(window, "innerWidth", { value: 360, configurable: true });
    Object.defineProperty(window, "innerHeight", { value: 640, configurable: true });
    try {
      const user = userEvent.setup();
      render(<GlossaryPopover label="Overfitting" entry={OVERFITTING} />);
      const trigger = screen.getByRole("button", { name: "Overfitting" });
      await user.click(trigger);
      const dialog = screen.getByRole("dialog", { name: OVERFITTING.term });
      expect(dialog.style.left).toMatch(/^\d+px$/);
      expect(dialog.style.top).toMatch(/^\d+px$/);
      expect(Number.parseInt(dialog.style.left, 10)).toBeGreaterThanOrEqual(12);

      await user.click(screen.getByRole("button", { name: messages["glossary.close"] }));
      expect(screen.queryByRole("dialog")).toBeNull();
      expect(document.activeElement).toBe(trigger);
    } finally {
      Object.defineProperty(window, "innerWidth", { value: origW, configurable: true });
      Object.defineProperty(window, "innerHeight", { value: origH, configurable: true });
    }
  });
});
