/// <reference types="node" />
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

function readRelative(path: string): string {
  return readFileSync(new URL(path, import.meta.url), "utf8");
}

function parseTokens(css: string): Record<string, string> {
  const tokens: Record<string, string> = {};
  const re = /(--[a-z0-9-]+)\s*:\s*([^;]+);/gi;
  let match: RegExpExecArray | null;
  while ((match = re.exec(css)) !== null) {
    const key = match[1];
    const val = match[2];
    if (key && val) tokens[key] = val.trim();
  }
  return tokens;
}

function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace("#", "");
  if (clean.length !== 6) {
    throw new Error(`Expected 6-digit hex color, got: ${hex}`);
  }
  const n = Number.parseInt(clean, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function channelLuminance(c: number): number {
  const s = c / 255;
  return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
}

/** WCAG 2.1 nisbiy yorqinlik formulasi (https://www.w3.org/TR/WCAG21/#dfn-contrast-ratio). */
function contrastRatio(hexA: string, hexB: string): number {
  const [r1, g1, b1] = hexToRgb(hexA);
  const [r2, g2, b2] = hexToRgb(hexB);
  const l1 = 0.2126 * channelLuminance(r1) + 0.7152 * channelLuminance(g1) + 0.0722 * channelLuminance(b1);
  const l2 = 0.2126 * channelLuminance(r2) + 0.7152 * channelLuminance(g2) + 0.0722 * channelLuminance(b2);
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}

describe("dizayn tizimi tokenlari (NFR-13, NFR-15, UI-02)", () => {
  it("tokens.css yorug' rejim A palitrasi va semantik tokenlarni belgilaydi", () => {
    const tokens = parseTokens(readRelative("./tokens.css"));

    // UI-01 A (sokin akademik) asosiy ranglari
    expect(tokens["--bg"]).toBe("#f7f5f0");
    expect(tokens["--surface"]).toBe("#ffffff");
    expect(tokens["--text"]).toBe("#1f2933");
    expect(tokens["--muted"]).toBe("#52606d");
    expect(tokens["--primary"]).toBe("#1d4e89");
    expect(tokens["--on-primary"]).toBe("#ffffff");
    expect(tokens["--accent"]).toBe("#8a5a00");
    expect(tokens["--line"]).toBe("#d9d4c7");
    expect(tokens["--nav-bg"]).toBe("#1d4e89");
    expect(tokens["--nav-text"]).toBe("#ffffff");
    expect(tokens["--code-bg"]).toBe("#fbfaf7");
    expect(tokens["--code-text"]).toBe("#1f2933");

    // Holat ranglari
    for (const key of [
      "--ok",
      "--ok-bg",
      "--warn",
      "--warn-bg",
      "--bad",
      "--bad-bg",
      "--on-bad",
      "--idle",
      "--idle-bg",
      "--info",
      "--info-bg",
      "--focus",
      "--border",
    ]) {
      expect(tokens[key], `missing token ${key}`).toBeDefined();
    }

    // Shrift, oraliq, radius va soya tokenlari
    for (const key of [
      "--font-sans",
      "--font-heading",
      "--font-mono",
      "--space-1",
      "--space-2",
      "--space-3",
      "--space-4",
      "--space-6",
      "--radius-sm",
      "--radius",
      "--radius-md",
      "--radius-pill",
      "--shadow-sm",
      "--shadow-md",
    ]) {
      expect(tokens[key], `missing token ${key}`).toBeDefined();
    }
  });

  it("barcha matn juftliklari WCAG 2.1 AA kontrast chegarasidan (≥ 4.5:1) o'tadi", () => {
    const tokens = parseTokens(readRelative("./tokens.css"));
    const color = (name: string): string => {
      const value = tokens[name];
      if (!value) throw new Error(`Missing color token ${name}`);
      return value;
    };

    const textPairs: [string, string][] = [
      ["--text", "--bg"],
      ["--text", "--surface"],
      ["--text", "--surface-subtle"],
      ["--muted", "--bg"],
      ["--muted", "--surface"],
      ["--primary", "--bg"],
      ["--primary", "--surface"],
      ["--on-primary", "--primary"],
      ["--on-primary", "--primary-hover"],
      ["--nav-text", "--nav-bg"],
      ["--accent", "--bg"],
      ["--accent", "--surface"],
      ["--code-text", "--code-bg"],
      ["--ok", "--bg"],
      ["--ok", "--surface"],
      ["--ok", "--ok-bg"],
      ["--warn", "--bg"],
      ["--warn", "--surface"],
      ["--warn", "--warn-bg"],
      ["--bad", "--bg"],
      ["--bad", "--surface"],
      ["--bad", "--bad-bg"],
      ["--on-bad", "--bad"],
      ["--on-bad", "--bad-hover"],
      ["--idle", "--bg"],
      ["--idle", "--surface"],
      ["--idle", "--idle-bg"],
      ["--info", "--bg"],
      ["--info", "--surface"],
      ["--info", "--info-bg"],
      // Jonli panel plitkalari va xabar kartochkalaridagi asosiy matn
      ["--text", "--ok-bg"],
      ["--text", "--warn-bg"],
      ["--text", "--bad-bg"],
      ["--text", "--idle-bg"],
      ["--text", "--info-bg"],
    ];

    for (const [fg, bg] of textPairs) {
      const ratio = contrastRatio(color(fg), color(bg));
      expect(ratio, `${fg} (${color(fg)}) on ${bg} (${color(bg)}) = ${ratio.toFixed(2)}:1`).toBeGreaterThanOrEqual(4.5);
    }

    // WCAG 1.4.11 Non-text contrast (chegara va fokus halqasi ≥ 3:1)
    for (const [fg, bg] of [
      ["--border", "--surface"],
      ["--border", "--bg"],
      ["--focus", "--surface"],
      ["--focus", "--bg"],
    ] as const) {
      const ratio = contrastRatio(color(fg), color(bg));
      expect(ratio, `${fg} on ${bg} = ${ratio.toFixed(2)}:1`).toBeGreaterThanOrEqual(3.0);
    }
  });

  it("umumiy komponent uslublari va klaviatura fokusi base.css da bor", () => {
    const baseCss = readRelative("./base.css");
    for (const selector of [
      ":focus-visible",
      ".site-header",
      ".site-nav",
      ".btn-primary",
      ".btn-secondary",
      ".btn-danger",
      "button:disabled",
      ".field",
      ".card",
      ".table",
      ".alert",
      ".alert-error",
      ".alert-success",
      ".badge",
    ]) {
      expect(baseCss, `base.css must define ${selector}`).toContain(selector);
    }
  });

  it("komponent uslub fayllarida qotirilgan hex rang yo'q (hammasi tokenlardan)", () => {
    const hexColor = /#[0-9a-f]{3,8}\b/i;
    for (const name of ["base.css", "content.css", "lab.css", "monitor.css"]) {
      const withoutComments = readRelative(`./${name}`).replace(/\/\*[\s\S]*?\*\//g, "");
      expect(hexColor.test(withoutComments), `${name} contains hardcoded hex color`).toBe(false);
    }
  });

  it("App.tsx tokens.css ni base.css dan oldin yuklaydi", () => {
    const appSource = readRelative("../App.tsx");
    const tokensIdx = appSource.indexOf("./styles/tokens.css");
    const baseIdx = appSource.indexOf("./styles/base.css");
    expect(tokensIdx).toBeGreaterThan(-1);
    expect(baseIdx).toBeGreaterThan(tokensIdx);
  });
});
