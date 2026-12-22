import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import messages from "./i18n/uz.json";
import { mockApi } from "./test-utils";

function visibleTexts(root: HTMLElement): string[] {
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const texts: string[] = [];
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent?.trim();
    if (text) texts.push(text);
  }
  return texts;
}

describe("App", () => {
  beforeEach(() => {
    window.history.replaceState(null, "", "/");
    mockApi({ "GET /api/auth/me": () => ({ status: 403, body: {} }) });
  });
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  it("sarlavha o'zbekcha tarjima faylidan", async () => {
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent(messages["app.title"]);
  });

  it("NFR-14: sahifadagi hamma matn uz.json dan (qattiq yozilgan matn yo'q)", async () => {
    const { container } = render(<App />);
    await screen.findByRole("heading", { level: 1 });
    const allowed = new Set(Object.values(messages));
    const texts = visibleTexts(container);
    expect(texts.length).toBeGreaterThan(0);
    for (const text of texts) {
      expect(allowed, `tarjima faylida yo'q: "${text}"`).toContain(text);
    }
  });

  it("asosiy landmark'lar bor (NFR-13)", async () => {
    render(<App />);
    await screen.findByRole("heading", { level: 1 });
    expect(screen.getByRole("main")).toBeInTheDocument();
  });

  it.each([
    ["/login", messages["login.title"]],
    ["/register", messages["register.title"]],
    ["/policy", messages["policy.title"]],
    ["/verify/AbCdEfGhIjKlMnOpQrStUvWxYz012345", messages["cert.verify.title"]],
  ])("NFR-12 (#596): mehmon %s sahifasida /api/auth/me chaqirmaydi", async (path, heading) => {
    window.history.replaceState(null, "", path);
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 403, body: {} }),
      "GET /api/directions": () => ({ status: 200, body: [] }),
      "GET /api/policy": () => ({ status: 200, body: { version: "2026-11-22" } }),
      "GET /api/certificates/verify/AbCdEfGhIjKlMnOpQrStUvWxYz012345": () => ({
        status: 404,
        body: {},
      }),
    });
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: heading })).toBeInTheDocument();
    expect(calls.some((c) => c.path === "/api/auth/me")).toBe(false);
  });

  it("NFR-12 (#596): /policy dan bosh sahifaga o'tganda sessiya bir marta tekshiriladi", async () => {
    window.history.replaceState(null, "", "/policy");
    const calls = mockApi({
      "GET /api/auth/me": () => ({
        status: 200,
        body: {
          hemis_id: "300000000001",
          full_name: "Aliyev Vali",
          role: "student",
          direction: 1,
          must_change_password: false,
          photo_url: null,
        },
      }),
      "GET /api/policy": () => ({ status: 200, body: { version: "2026-11-22" } }),
      "GET /api/me/membership": () => ({ status: 200, body: { membership: null } }),
    });
    render(<App />);
    await screen.findByRole("heading", { level: 1, name: messages["policy.title"] });
    expect(calls.some((c) => c.path === "/api/auth/me")).toBe(false);

    await userEvent.setup().click(screen.getByRole("link", { name: messages["app.title"] }));
    expect(await screen.findByText("Salom, Aliyev Vali!")).toBeInTheDocument();
    expect(calls.filter((c) => c.path === "/api/auth/me")).toHaveLength(1);
  });
});
