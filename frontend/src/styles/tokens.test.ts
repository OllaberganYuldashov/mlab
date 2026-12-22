/// <reference types="node" />
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const STYLES_DIR = dirname(fileURLToPath(import.meta.url));

function readRelative(path: string): string {
  return readFileSync(join(STYLES_DIR, path), "utf8");
}

function listPageStyles(): string[] {
  return readdirSync(join(STYLES_DIR, "pages"))
    .filter((name) => name.endsWith(".css"))
    .sort()
    .map((name) => `pages/${name}`);
}

function listComponentStyles(): string[] {
  return ["base.css", "layout.css", ...listPageStyles(), "content.css", "lab.css", "monitor.css"];
}

function parseTokens(block: string): Record<string, string> {
  const tokens: Record<string, string> = {};
  const re = /(--[a-z0-9-]+)\s*:\s*([^;]+);/gi;
  let match: RegExpExecArray | null;
  while ((match = re.exec(block)) !== null) {
    const key = match[1];
    const val = match[2];
    if (key && val) tokens[key] = val.trim();
  }
  return tokens;
}

function extractBlock(css: string, selector: string): string {
  const idx = css.indexOf(selector);
  if (idx === -1) throw new Error(`Selector not found: ${selector}`);
  const open = css.indexOf("{", idx);
  let depth = 0;
  for (let i = open; i < css.length; i++) {
    if (css[i] === "{") depth++;
    else if (css[i] === "}") {
      depth--;
      if (depth === 0) return css.slice(open + 1, i);
    }
  }
  throw new Error(`Unclosed block for selector: ${selector}`);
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

function assertPaletteContrast(label: string, tokens: Record<string, string>) {
  const color = (name: string): string => {
    const value = tokens[name];
    if (!value) throw new Error(`[${label}] Missing color token ${name}`);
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
    ["--primary", "--code-bg"],
    ["--accent", "--code-bg"],
    ["--ok", "--code-bg"],
    ["--bad", "--code-bg"],
    ["--muted", "--code-bg"],
    ["--code-text", "--info-bg"],
    ["--primary", "--info-bg"],
    ["--accent", "--info-bg"],
    ["--ok", "--info-bg"],
    ["--bad", "--info-bg"],
    ["--muted", "--info-bg"],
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
    ["--text", "--ok-bg"],
    ["--text", "--warn-bg"],
    ["--text", "--bad-bg"],
    ["--text", "--idle-bg"],
    ["--text", "--info-bg"],
  ];

  for (const [fg, bg] of textPairs) {
    const ratio = contrastRatio(color(fg), color(bg));
    expect(
      ratio,
      `[${label}] ${fg} (${color(fg)}) on ${bg} (${color(bg)}) = ${ratio.toFixed(2)}:1`,
    ).toBeGreaterThanOrEqual(4.5);
  }

  for (const [fg, bg] of [
    ["--border", "--surface"],
    ["--border", "--bg"],
    ["--focus", "--surface"],
    ["--focus", "--bg"],
    ["--chart-1", "--surface"],
    ["--chart-2", "--surface"],
    ["--chart-3", "--surface"],
    ["--chart-4", "--surface"],
    ["--chart-5", "--surface"],
    ["--chart-6", "--surface"],
    ["--chart-1", "--bg"],
    ["--chart-2", "--bg"],
    ["--chart-3", "--bg"],
    ["--chart-4", "--bg"],
    ["--chart-5", "--bg"],
    ["--chart-6", "--bg"],
  ] as const) {
    const ratio = contrastRatio(color(fg), color(bg));
    expect(ratio, `[${label}] ${fg} on ${bg} = ${ratio.toFixed(2)}:1`).toBeGreaterThanOrEqual(3.0);
  }
}

describe("dizayn tizimi tokenlari (NFR-13, NFR-15, UI-02, UI-02b)", () => {
  it("tokens.css yorug' (A) va qorong'i (C) palitralari hamda prefers-color-scheme qoidasini belgilaydi", () => {
    const css = readRelative("./tokens.css");
    const light = parseTokens(extractBlock(css, ":root {"));
    const dark = parseTokens(extractBlock(css, ':root[data-theme="dark"]'));
    const media = extractBlock(css, "@media (prefers-color-scheme: dark)");

    // UI-01 A (yorug')
    expect(light["--bg"]).toBe("#f7f5f0");
    expect(light["--surface"]).toBe("#ffffff");
    expect(light["--text"]).toBe("#1f2933");
    expect(light["--primary"]).toBe("#1d4e89");
    expect(light["--plot-bg"]).toBe("#ffffff");

    // UI-01 C (qorong'i IDE)
    expect(dark["--bg"]).toBe("#0f172a");
    expect(dark["--surface"]).toBe("#1e293b");
    expect(dark["--text"]).toBe("#e2e8f0");
    expect(dark["--muted"]).toBe("#94a3b8");
    expect(dark["--primary"]).toBe("#38bdf8");
    expect(dark["--on-primary"]).toBe("#0f172a");
    expect(dark["--accent"]).toBe("#fbbf24");
    expect(dark["--nav-bg"]).toBe("#020617");
    expect(dark["--code-bg"]).toBe("#020617");
    expect(dark["--ok"]).toBe("#4ade80");
    expect(dark["--bad"]).toBe("#f87171");

    // Tizim rejimi uchun @media (prefers-color-scheme: dark) + :root:not([data-theme="light"])
    expect(media).toContain(':root:not([data-theme="light"])');
    const mediaTokens = parseTokens(media);
    expect(mediaTokens["--bg"]).toBe("#0f172a");
    expect(mediaTokens["--primary"]).toBe("#38bdf8");
    for (let i = 1; i <= 6; i++) {
      expect(light[`--chart-${i}`]).toMatch(/^#[0-9a-f]{6}$/i);
      expect(dark[`--chart-${i}`]).toMatch(/^#[0-9a-f]{6}$/i);
      expect(mediaTokens[`--chart-${i}`]).toBe(dark[`--chart-${i}`]);
    }
  });

  it("yorug' (A) va qorong'i (C) rejimlarda barcha juftliklar WCAG 2.1 AA kontrast chegarasidan o'tadi", () => {
    const css = readRelative("./tokens.css");
    assertPaletteContrast("A (light)", parseTokens(extractBlock(css, ":root {")));
    assertPaletteContrast("C (dark)", parseTokens(extractBlock(css, ':root[data-theme="dark"]')));
  });

  it("umumiy komponent uslublari, mavzu almashtirgich va klaviatura fokusi tegishli uslub fayllarida bor", () => {
    const baseCss = readRelative("./base.css");
    const layoutCss = readRelative("./layout.css");
    const authCss = readRelative("./pages/auth.css");
    const allCss = listComponentStyles()
      .map((name) => readRelative(`./${name}`))
      .join("\n");

    for (const selector of [
      ":focus-visible",
      ".skip-link",
      ".btn-primary",
      ".btn-secondary",
      ".btn-danger",
      ".btn-danger-outline",
      ".switch",
      "button:disabled",
      ".field",
      ".card",
      ".table",
      ".alert",
      ".alert-error",
      ".alert-success",
      ".badge",
      ".file-picker",
      ".file-picker-input:focus-visible + .file-picker-btn",
    ]) {
      expect(baseCss, `base.css must define ${selector}`).toContain(selector);
    }

    for (const selector of [".site-header", ".site-nav", ".theme-switcher"]) {
      expect(layoutCss, `layout.css must define ${selector}`).toContain(selector);
    }

    expect(authCss).toContain(".consent-intro");
    expect(allCss).not.toContain(".auth-card-wide");
    expect(allCss).not.toContain(".consent legend");
    expect(allCss).not.toContain(".btn-ghost");
  });

  it("komponent uslub fayllarida qotirilgan hex rang va xom z-index yo'q, matplotlib rasmlari --plot-bg bilan", () => {
    const hexColor = /#[0-9a-f]{3,8}\b/i;
    const rawZIndex = /\bz-index\s*:\s*\d+/i;
    for (const name of listComponentStyles()) {
      const withoutComments = readRelative(`./${name}`).replace(/\/\*[\s\S]*?\*\//g, "");
      expect(hexColor.test(withoutComments), `${name} contains hardcoded hex color`).toBe(false);
      expect(rawZIndex.test(withoutComments), `${name} contains hardcoded numeric z-index`).toBe(false);
    }
    const labCss = readRelative("./lab.css");
    expect(labCss).toContain("var(--plot-bg)");
    expect(labCss).not.toContain("opacity: 0.35");
  });

  it("App.tsx uslublarni to'g'ri kaskad tartibida yuklaydi (tokens → base → layout → pages → content → lab → monitor)", () => {
    const appSource = readRelative("../App.tsx");
    const tokensIdx = appSource.indexOf("./styles/tokens.css");
    const baseIdx = appSource.indexOf("./styles/base.css");
    const layoutIdx = appSource.indexOf("./styles/layout.css");
    const contentIdx = appSource.indexOf("./styles/content.css");
    const labIdx = appSource.indexOf("./styles/lab.css");
    const monitorIdx = appSource.indexOf("./styles/monitor.css");

    expect(tokensIdx).toBeGreaterThan(-1);
    expect(baseIdx).toBeGreaterThan(tokensIdx);
    expect(layoutIdx).toBeGreaterThan(baseIdx);
    expect(contentIdx).toBeGreaterThan(layoutIdx);
    expect(labIdx).toBeGreaterThan(contentIdx);
    expect(monitorIdx).toBeGreaterThan(labIdx);

    for (const pageFile of listPageStyles()) {
      const idx = appSource.indexOf(`./styles/${pageFile}`);
      expect(idx, `App.tsx must import ./styles/${pageFile}`).toBeGreaterThan(layoutIdx);
      expect(idx, `./styles/${pageFile} must load before content.css`).toBeLessThan(contentIdx);
    }
  });

  it("NFR-08 (#590, D-20): breakpoint va z-index tokenlari, layout.css primitivlari hamda ajratilgan pages/*.css", () => {
    const tokensCss = readRelative("./tokens.css");
    const light = parseTokens(extractBlock(tokensCss, ":root {"));

    expect(light["--bp-sm"]).toBe("480px");
    expect(light["--bp-md"]).toBe("720px");
    expect(light["--bp-lg"]).toBe("1200px");

    const zSticky = Number(light["--z-sticky"]);
    const zHeader = Number(light["--z-header"]);
    const zDropdown = Number(light["--z-dropdown"]);
    const zPopover = Number(light["--z-popover"]);
    const zModal = Number(light["--z-modal"]);
    const zSkip = Number(light["--z-skip"]);
    for (const z of [zSticky, zHeader, zDropdown, zPopover, zModal, zSkip]) {
      expect(Number.isFinite(z) && z > 0).toBe(true);
    }
    expect(zSticky).toBeLessThan(zHeader);
    expect(zHeader).toBeLessThan(zDropdown);
    expect(zDropdown).toBeLessThan(zPopover);
    expect(zPopover).toBeLessThan(zModal);
    expect(zModal).toBeLessThan(zSkip);

    const layoutCss = readRelative("./layout.css");
    for (const selector of [
      ".app {",
      ".app-wide {",
      ".app-narrow {",
      ".page-header {",
      ".stack {",
      ".stack-sm {",
      ".stack-lg {",
      ".cluster,",
      ".row {",
      ".grid {",
      ".site-header {",
      ".site-nav {",
    ]) {
      expect(layoutCss, `layout.css must define ${selector}`).toContain(selector);
    }

    const pageFiles = listPageStyles();
    expect(pageFiles.length).toBeGreaterThanOrEqual(8);
    expect(pageFiles).toContain("pages/auth.css");
    expect(pageFiles).toContain("pages/sections.css");
    expect(pageFiles).toContain("pages/profile.css");
    expect(pageFiles).toContain("pages/student-card.css");

    const baseLineCount = readRelative("./base.css").split(/\r?\n/).length;
    expect(baseLineCount).toBeLessThan(900);
  });

  it("tipografika shkalasi (--h1/--h2/--h3), tizim shriftlari, serif chegarasi va .lecture-body 72ch (#589, NFR-13, CNT-02)", () => {
    const tokensCss = readRelative("./tokens.css").replace(/\r\n/g, "\n");
    const baseCss = readRelative("./base.css").replace(/\r\n/g, "\n");
    const contentCss = readRelative("./content.css").replace(/\r\n/g, "\n");
    const light = parseTokens(extractBlock(tokensCss, ":root {"));

    // Sarlavha shkalasi tokenlari mavjud
    expect(light["--h1"]).toBeTruthy();
    expect(light["--h2"]).toBeTruthy();
    expect(light["--h3"]).toBeTruthy();
    expect(light["--font-serif"]).toBeTruthy();
    expect(light["--font-sans"]).toBeTruthy();
    expect(light["--font-mono"]).toBeTruthy();

    // Yuklanmaydigan shriftlar ro'yxatdan olib tashlangan
    expect(tokensCss).not.toContain("Source Sans 3");
    expect(tokensCss).not.toContain("Cascadia Mono");

    // base.css sarlavhalari tokenlar orqali; serif faqat h1 da, h2/h3 va karta sarlavhalari sans
    const sharedHeadingBlock = extractBlock(baseCss, "\n\nh1,\nh2,\nh3 {");
    expect(sharedHeadingBlock).not.toContain("font-family:");

    const h1Block = extractBlock(baseCss, "\n\nh1 {");
    expect(h1Block).toContain("font-size: var(--h1)");
    expect(h1Block).toContain("font-family: var(--font-serif)");

    const h2Block = extractBlock(baseCss, "\n\nh2 {");
    expect(h2Block).toContain("font-size: var(--h2)");
    expect(h2Block).toContain("font-family: var(--font-sans)");

    const h3Block = extractBlock(baseCss, "\n\nh3 {");
    expect(h3Block).toContain("font-size: var(--h3)");
    expect(h3Block).toContain("font-family: var(--font-sans)");

    const cardHeadingBlock = extractBlock(baseCss, "\n\n.card h2,\n.card h3,\n.card-title {");
    expect(cardHeadingBlock).toContain("font-family: var(--font-sans)");

    // Ma'ruza matni kengligi 72ch bilan chegaralangan
    const lectureBodyBlock = extractBlock(contentCss, "\n.lecture-body {");
    expect(lectureBodyBlock).toContain("max-width: 72ch");
  });

  it("NFR-15 (#583): keng konteyner tokenlari, ichki scrollsiz jadval va sticky ustunlar belgilangan", () => {
    const tokensCss = readRelative("./tokens.css");
    const light = parseTokens(extractBlock(tokensCss, ":root {"));
    expect(light["--container-default"]).toBe("60rem");
    expect(light["--container-wide"]).toBe("90rem");

    const layoutCss = readRelative("./layout.css");
    const appBlock = extractBlock(layoutCss, ".app {");
    const wideBlock = extractBlock(layoutCss, ".app-wide {");
    expect(appBlock).toContain("var(--container-default)");
    expect(wideBlock).toContain("var(--container-wide)");

    const baseCss = readRelative("./base.css");
    const tableWrapBlock = extractBlock(baseCss, ".compact-table-wrap {");
    expect(tableWrapBlock).not.toMatch(/max-height\s*:/i);

    const stickyHeadBlock = extractBlock(baseCss, ".compact-table-wrap .table thead th {");
    expect(stickyHeadBlock).toMatch(/position\s*:\s*sticky/i);
    expect(stickyHeadBlock).toMatch(/top\s*:\s*0/i);
    expect(stickyHeadBlock).toContain("var(--surface-subtle)");

    const stickyColBlock = extractBlock(
      baseCss,
      ".compact-table-wrap .table th:first-child,\n.compact-table-wrap .table td:first-child {",
    );
    expect(stickyColBlock).toMatch(/position\s*:\s*sticky/i);
    expect(stickyColBlock).toMatch(/left\s*:\s*0/i);
    expect(stickyColBlock).toContain("var(--surface)");

    expect(layoutCss).toContain(".section-header-compact");
    expect(layoutCss).toContain(".section-header-meta");
  });
});
