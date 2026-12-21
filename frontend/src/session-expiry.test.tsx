/**
 * #595 (AUTH-02, NFR-12): mehmon chuqur havolasi va sessiya tugashi — login'ga `?next=` bilan.
 *
 * - Kirmagan foydalanuvchi himoyalangan yo'lda "Sahifa topilmadi" emas, login'ni ko'radi
 *   (ommaviy yo'llar ro'yxati teskari: qolganlari himoyalangan).
 * - API 401/403 `not_authenticated` → "Sessiya tugadi" xabari, `?next=` bilan login; o'sha
 *   foydalanuvchi qayta kirsa lab qoralamasi o'chmaydi.
 * - `?next=` faqat ichki ilova yo'li (open redirect yo'q).
 */
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { api, SESSION_EXPIRED } from "./api";
import messages from "./i18n/uz.json";
import { isPublicPath, safeNext } from "./nav";
import { mockApi } from "./test-utils";

const PW = "Yaxshi-Parol-2026";
const ME = {
  hemis_id: "123456789012",
  full_name: "Test Talaba",
  role: "student",
  direction: null,
  must_change_password: false,
  photo_url: null,
};
const DRAFT = "mlab:lab:M04";
const NOT_AUTH = { status: 403, body: { detail: "Kirish talab qilinadi.", code: "not_authenticated" } };

function visit(url: string) {
  window.history.replaceState(null, "", url);
}

async function login(hemisId = ME.hemis_id) {
  const user = userEvent.setup();
  await user.type(await screen.findByLabelText(messages["field.hemisId"]), hemisId);
  await user.type(screen.getByLabelText(messages["field.password"]), PW);
  await user.click(screen.getByRole("button", { name: messages["login.submit"] }));
}

beforeEach(() => {
  document.cookie = "csrftoken=tok123; path=/";
  window.localStorage.clear();
  window.sessionStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  document.cookie = "csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT";
});

describe("safeNext (#595: faqat ichki ilova yo'li)", () => {
  it.each([
    ["/labs/M04", "/labs/M04"],
    ["/topics/M04", "/topics/M04"],
    ["/topics/M04/quiz", "/topics/M04/quiz"],
    ["/topics", "/topics"],
    ["/sections/1", "/sections/1"],
    ["/sections/12/chat", "/sections/12/chat"],
    ["/sections/12/monitor", "/sections/12/monitor"],
    ["/datasets/iris/lab", "/datasets/iris/lab"],
    ["/my-scores", "/my-scores"],
    ["/login", null],
    ["/labs/../admin", null],
    ["/labs/M04?x=1", null],
    ["/sections/1/evil", null],
    ["https://evil.example/labs/M04", null],
    ["//evil.example", null],
    ["/\\evil.example", null],
    ["", null],
  ])("%s -> %s", (raw, expected) => {
    expect(safeNext(raw)).toBe(expected);
  });

  it("ommaviy yo'llar — login talab qilinmaydi", () => {
    for (const path of ["/", "/login", "/register", "/policy", "/verify/abc", "/join/abcdefghijklmnop"]) {
      expect(isPublicPath(path), path).toBe(true);
    }
    for (const path of ["/labs/M04", "/topics", "/sections/1", "/my-data", "/nimadir"]) {
      expect(isPublicPath(path), path).toBe(false);
    }
  });
});

describe("api: sessiya tugashi hodisasi", () => {
  it("faqat 401/403 not_authenticated da hodisa; permission_denied da yo'q", async () => {
    const seen = vi.fn();
    window.addEventListener(SESSION_EXPIRED, seen);
    mockApi({
      "GET /api/a": () => NOT_AUTH,
      "GET /api/b": () => ({ status: 403, body: { code: "permission_denied" } }),
      "GET /api/c": () => ({ status: 401, body: { code: "not_authenticated" } }),
    });
    await api("/api/b");
    expect(seen).not.toHaveBeenCalled();
    await api("/api/a");
    await api("/api/c");
    expect(seen).toHaveBeenCalledTimes(2);
    window.removeEventListener(SESSION_EXPIRED, seen);
  });
});

describe("mehmon chuqur havolasi (#540 F3)", () => {
  it.each(["/labs/M04", "/topics/M04", "/sections/1"])(
    "%s → /login?next= → kirgach o'sha sahifa",
    async (path) => {
      mockApi({
        "GET /api/auth/me": () => NOT_AUTH,
        "POST /api/auth/login": () => ({ status: 200, body: { ...ME, role: "instructor" } }),
      });
      visit(path);
      render(<App />);
      await waitFor(() => expect(window.location.pathname).toBe("/login"));
      expect(new URLSearchParams(window.location.search).get("next")).toBe(path);
      expect(screen.queryByText(messages["notFound.title"])).not.toBeInTheDocument();
      // Mehmon uchun "Sessiya tugadi" emas — u hali kirmagan.
      expect(screen.queryByText(messages["auth.sessionExpired"])).not.toBeInTheDocument();
      await login();
      await waitFor(() => expect(window.location.pathname).toBe(path));
    },
  );

  it("tashqi next — kirgach bosh sahifa", async () => {
    mockApi({
      "GET /api/auth/me": () => NOT_AUTH,
      "POST /api/auth/login": () => ({ status: 200, body: ME }),
    });
    visit("/login?next=https://evil.example");
    render(<App />);
    await login();
    await waitFor(() => expect(window.location.pathname).toBe("/"));
  });
});

describe("sessiya tugadi (AUTH-02)", () => {
  async function expire(): Promise<void> {
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: ME }),
      "POST /api/auth/login": () => ({ status: 200, body: ME }),
      "GET /api/x": () => NOT_AUTH,
    });
    visit("/my-scores");
    render(<App />);
    // Kirgan: sahifa o'z ma'lumotini so'radi (me'dan keyingi birinchi API chaqiruvi).
    await waitFor(() => expect(calls.some((c) => c.path !== "/api/auth/me")).toBe(true));
    await act(async () => {
      await api("/api/x");
    });
  }

  it("xabar, ?next= bilan login va o'sha foydalanuvchining lab qoralamasi saqlanadi", async () => {
    window.localStorage.setItem(DRAFT, '{"base":1}');
    await expire();
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    expect(new URLSearchParams(window.location.search).get("next")).toBe("/my-scores");
    expect(await screen.findByText(messages["auth.sessionExpired"])).toBeInTheDocument();
    expect(window.localStorage.getItem(DRAFT)).not.toBeNull();
    await login();
    await waitFor(() => expect(window.location.pathname).toBe("/my-scores"));
    expect(window.localStorage.getItem(DRAFT)).not.toBeNull();
    expect(screen.queryByText(messages["auth.sessionExpired"])).not.toBeInTheDocument();
  });

  it("boshqa foydalanuvchi kirsa — oldingi qoralama o'chiriladi (umumiy kompyuter)", async () => {
    window.localStorage.setItem(DRAFT, '{"base":1}');
    await expire();
    await screen.findByText(messages["auth.sessionExpired"]);
    mockApi({
      "POST /api/auth/login": () => ({ status: 200, body: { ...ME, hemis_id: "999999999999" } }),
    });
    await login("999999999999");
    await waitFor(() => expect(window.location.pathname).toBe("/my-scores"));
    expect(window.localStorage.getItem(DRAFT)).toBeNull();
  });
});
