import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import LogoMark from "./LogoMark";

describe("LogoMark (#515)", () => {
  it("bezak sifatida yashirin, rangi mavzudan olinadi", () => {
    const { container, getByTestId } = render(<LogoMark className="x" />);
    const svg = container.querySelector("svg");
    expect(svg).toHaveAttribute("aria-hidden", "true");
    expect(svg).toHaveAttribute("focusable", "false");
    expect(svg).toHaveClass("x");
    expect(container.querySelectorAll("circle")).toHaveLength(5);
    expect(getByTestId("logo-accent")).toHaveAttribute("fill", "var(--logo-accent)");
    expect(container.querySelector("path")).toHaveAttribute("stroke", "currentColor");
  });
});
