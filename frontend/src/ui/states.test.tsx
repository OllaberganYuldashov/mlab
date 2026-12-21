/// <reference types="node" />
import { readFileSync } from "node:fs";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import { EmptyState, ErrorState, Skeleton } from "./index";

afterEach(cleanup);

function readCss(relativePath: string): string {
  return readFileSync(new URL(relativePath, import.meta.url), "utf8");
}

describe("EmptyState (NFR-12, #588)", () => {
  it("belgi (aria-hidden), sarlavha, izoh va havola harakatini ko'rsatadi", () => {
    const { container } = render(
      <EmptyState
        title="Sahifa topilmadi"
        description="Manzil noto'g'ri bo'lishi mumkin."
        action={{ label: "Ma'ruzalarga qaytish", to: "/topics" }}
        headingLevel={1}
      />,
    );

    expect(screen.getByRole("heading", { level: 1, name: "Sahifa topilmadi" })).toBeInTheDocument();
    expect(screen.getByText("Manzil noto'g'ri bo'lishi mumkin.")).toBeInTheDocument();
    const link = screen.getByRole("link", { name: "Ma'ruzalarga qaytish" });
    expect(link).toHaveAttribute("href", "/topics");
    expect(link).toHaveClass("btn", "btn-primary");

    const icon = container.querySelector(".state-icon");
    expect(icon).toHaveAttribute("aria-hidden", "true");
    expect(icon?.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
  });

  it("tugma harakatini bajaradi va ixtiyoriy maydonlarsiz ham ishlaydi", async () => {
    const onClick = vi.fn();
    render(
      <EmptyState
        title="Hali ma'lumot yo'q"
        action={{ label: "Yaratish", onClick }}
      />,
    );

    expect(screen.getByRole("heading", { level: 2, name: "Hali ma'lumot yo'q" })).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole("button", { name: "Yaratish" }));
    expect(onClick).toHaveBeenCalledTimes(1);

    cleanup();
    render(<EmptyState title="Bo'sh ro'yxat" headingLevel={3} />);
    expect(screen.getByRole("heading", { level: 3, name: "Bo'sh ro'yxat" })).toBeInTheDocument();
    expect(screen.queryByRole("button")).toBeNull();
    expect(screen.queryByRole("link")).toBeNull();
  });
});

describe("ErrorState (NFR-12, #588)", () => {
  it("role='alert', belgi (aria-hidden), sarlavha, izoh va qayta urinish tugmasini ko'rsatadi", async () => {
    const onRetry = vi.fn();
    render(
      <ErrorState
        title="Yuklab bo'lmadi"
        description="Server bilan aloqa uzildi."
        action={{ label: messages["common.retry"], onClick: onRetry }}
      />,
    );

    const alert = screen.getByRole("alert");
    expect(alert).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Yuklab bo'lmadi" })).toBeInTheDocument();
    expect(alert).toHaveTextContent("Server bilan aloqa uzildi.");
    const icon = alert.querySelector(".state-icon");
    expect(icon).toHaveAttribute("aria-hidden", "true");

    await userEvent.setup().click(screen.getByRole("button", { name: messages["common.retry"] }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("havola harakati va headingLevel propini qo'llab-quvvatlaydi", () => {
    render(
      <ErrorState
        title="Laboratoriya topilmadi"
        description="Bunday mavzu topilmadi."
        action={{ label: "Ma'ruzalarga qaytish", to: "/topics" }}
        headingLevel={3}
      />,
    );

    expect(screen.getByRole("heading", { level: 3, name: "Laboratoriya topilmadi" })).toBeInTheDocument();
    const link = screen.getByRole("link", { name: "Ma'ruzalarga qaytish" });
    expect(link).toHaveAttribute("href", "/topics");
    expect(link).toHaveClass("btn", "btn-primary");
  });
});

describe("Skeleton (NFR-12, #588)", () => {
  it("role='status', aria-busy='true' va uz.json dan aria-label bilan qatorlarni chizadi", () => {
    const { container } = render(<Skeleton variant="lines" lines={4} />);

    const status = screen.getByRole("status", { name: messages["common.loading"] });
    expect(status).toHaveAttribute("aria-busy", "true");
    expect(status).toHaveAttribute("aria-label", messages["common.loading"]);
    const bars = container.querySelectorAll(".skeleton-bar");
    expect(bars).toHaveLength(4);
    for (const bar of bars) {
      expect(bar).toHaveAttribute("aria-hidden", "true");
    }
  });

  it("card, table va block variantlari hamda width/height proplarini qo'llab-quvvatlaydi", () => {
    const { container, rerender } = render(<Skeleton variant="card" lines={3} label="Kartochka yuklanmoqda" />);
    const cardStatus = screen.getByRole("status", { name: "Kartochka yuklanmoqda" });
    expect(cardStatus).toHaveClass("card", "skeleton-card");
    // 1 sarlavha + 3 matn qatori
    expect(container.querySelectorAll(".skeleton-bar")).toHaveLength(4);

    rerender(<Skeleton variant="table" lines={3} />);
    expect(container.querySelectorAll(".skeleton-table-row")).toHaveLength(4); // 1 header + 3 rows

    rerender(<Skeleton variant="block" width="12rem" height="6rem" />);
    const block = container.querySelector(".skeleton-bar") as HTMLElement | null;
    expect(block).not.toBeNull();
    expect(block?.style.width).toBe("12rem");
    expect(block?.style.height).toBe("6rem");
  });

  it("base.css shimmer animatsiyasi va prefers-reduced-motion qoidasini belgilaydi", () => {
    const baseCss = readCss("../styles/base.css");
    expect(baseCss).toContain(".state-box");
    expect(baseCss).toContain(".state-error");
    expect(baseCss).toContain(".skeleton-bar");
    expect(baseCss).toContain("@keyframes skeleton-shimmer");
    expect(baseCss).toMatch(
      /@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)[\s\S]*?\.skeleton-bar[\s\S]*?animation\s*:\s*none/,
    );
  });
});
