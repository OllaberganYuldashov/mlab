import { useState } from "react";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";
import ErrorBoundary from "./ErrorBoundary";
import messages from "./i18n/uz.json";
import RunnableCode from "./lab/RunnableCode";
import type { RunEvent, RunResult } from "./lab/runtime";
import { STLITE_BASE } from "./lab/stlite";
import StreamlitPanel from "./lab/StreamlitPanel";
import LabPage from "./pages/LabPage";
import { navigate, usePath } from "./router";
import { mockApi } from "./test-utils";
import LineFit from "./visual/LineFit";

const fakeRuntime = vi.hoisted(() => ({
  next: null as null | ((emit: (e: RunEvent) => void) => Promise<RunResult>),
  restart: vi.fn(),
  warmup: vi.fn(),
}));

vi.mock("./lab/runtime", () => ({
  getRuntime: () => ({
    status: "ready",
    onStatus: () => () => undefined,
    run: (_code: string, emit: (e: RunEvent) => void) =>
      fakeRuntime.next?.(emit),
    restart: () => fakeRuntime.restart(),
    warmup: () => fakeRuntime.warmup(),
  }),
}));

vi.mock("./lab/CodeEditor", () => ({
  default: ({ value, label }: { value: string; label: string }) => (
    <textarea aria-label={label} defaultValue={value} />
  ),
}));

beforeEach(() => {
  vi.stubGlobal("WebSocket", undefined);
  window.localStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  document
    .querySelectorAll(`link[href="${STLITE_BASE}stlite.css"]`)
    .forEach((el) => el.remove());
});

describe("NFR-12 frontend chekka buglar (#444)", () => {
  it("router.ts hash va query o'zgarishida qayta chizadi", () => {
    window.history.replaceState(null, "", "/login");
    let renders = 0;
    function Probe() {
      renders += 1;
      const path = usePath();
      return (
        <div data-testid="loc">
          {path}|{window.location.search}|{window.location.hash}
        </div>
      );
    }
    render(<Probe />);
    expect(screen.getByTestId("loc")).toHaveTextContent("/login||");

    act(() => navigate("/login?registered=1"));
    expect(screen.getByTestId("loc")).toHaveTextContent(
      "/login|?registered=1|",
    );

    act(() => navigate("/topics"));
    const beforeHash = renders;
    act(() => navigate("/topics#labs"));
    expect(renders).toBeGreaterThan(beforeHash);
    expect(screen.getByTestId("loc")).toHaveTextContent("/topics||#labs");

    const beforeEvent = renders;
    window.history.replaceState(null, "", "/topics#quiz");
    act(() => {
      window.dispatchEvent(new HashChangeEvent("hashchange"));
    });
    expect(renders).toBeGreaterThan(beforeEvent);
    expect(screen.getByTestId("loc")).toHaveTextContent("/topics||#quiz");
  });

  it("LabPage.startResize unmount bo'lganda pointer listener'larni olib tashlaydi", async () => {
    mockApi({
      "GET /api/labs/M01/work": () => ({
        status: 200,
        body: {
          version: 1,
          notebook: {
            format: 1,
            cells: [{ id: "c1", type: "code", source: "x = 1" }],
          },
          saved_at: "2026-12-05T05:00:00Z",
          policy: "on_time",
          paste_limit: 200,
          proctored: false,
        },
      }),
      "GET /api/course/topics": () => ({
        status: 200,
        body: {
          course: { slug: "ml", title: "ML" },
          topics: [
            {
              code: "M01",
              title: "ML",
              order: 1,
              steps: 1,
              questions: 0,
              lab: { status: "open", opens_at: null, closes_at: null },
            },
          ],
        },
      }),
    });
    const addSpy = vi.spyOn(window, "addEventListener");
    const removeSpy = vi.spyOn(window, "removeEventListener");
    try {
      const { unmount } = render(<LabPage code="M01" />);
      const sep = await screen.findByRole("separator", {
        name: messages["lab.task.resize"],
      });
      fireEvent.pointerDown(sep, { clientX: 300 });
      const moveAdds = addSpy.mock.calls.filter(
        ([name]) => name === "pointermove",
      ).length;
      const upAdds = addSpy.mock.calls.filter(
        ([name]) => name === "pointerup",
      ).length;
      expect(moveAdds).toBeGreaterThanOrEqual(1);
      expect(upAdds).toBeGreaterThanOrEqual(1);

      unmount();
      const moveRemoves = removeSpy.mock.calls.filter(
        ([name]) => name === "pointermove",
      ).length;
      const upRemoves = removeSpy.mock.calls.filter(
        ([name]) => name === "pointerup",
      ).length;
      expect(moveRemoves).toBeGreaterThanOrEqual(moveAdds);
      expect(upRemoves).toBeGreaterThanOrEqual(upAdds);
    } finally {
      addSpy.mockRestore();
      removeSpy.mockRestore();
    }
  });

  it("RunnableCode To'xtatish tugmasida btn-secondary klassi ishlatiladi", async () => {
    let finish: (r: RunResult) => void = () => undefined;
    fakeRuntime.next = () => new Promise((resolve) => (finish = resolve));
    const user = userEvent.setup();
    render(<RunnableCode code="while True: pass" />);
    await user.click(screen.getByRole("button", { name: messages["lab.run"] }));
    const stopBtn = await screen.findByRole("button", {
      name: messages["lab.stop"],
    });
    expect(stopBtn).toHaveClass("btn-secondary");
    expect(stopBtn).not.toHaveClass("secondary");
    await act(async () => finish({ ok: true, result: null, error: null }));
  });

  it("LineFit bo'sh nuqtalar va bitta nuqtada NaN chiqarmaydi", async () => {
    const user = userEvent.setup();
    const { container } = render(<LineFit points={[]} />);
    expect(screen.getByTestId("mse").textContent).not.toContain("NaN");
    expect(container.innerHTML).not.toContain("NaN");
    await user.click(
      screen.getByRole("button", { name: messages["visual.lineFit.best"] }),
    );
    expect(screen.getByTestId("mse").textContent).not.toContain("NaN");
    expect(container.innerHTML).not.toContain("NaN");

    cleanup();
    const single = render(<LineFit points={[[0, 0]]} />);
    expect(single.container.innerHTML).not.toContain("NaN");
  });

  it("api.ts buzilgan percent-encoded cookie'da yiqilmaydi", async () => {
    document.cookie = "csrftoken=%E0%A4%A";
    const fetchMock = vi.fn<typeof fetch>(async (input) => {
      if (input === "/api/auth/csrf") {
        document.cookie = "csrftoken=clean-tok";
        return new Response(null, { status: 204 });
      }
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);
    const res = await api("/api/test", { method: "POST", body: { a: 1 } });
    expect(res.ok).toBe(true);
    expect(fetchMock).toHaveBeenCalledWith("/api/auth/csrf", {
      credentials: "same-origin",
    });
  });

  it("stlite.css StreamlitPanel to'xtatilganda va unmount bo'lganda head'dan olinadi", async () => {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = `${STLITE_BASE}stlite.css`;
    document.head.append(link);

    const unmountApp = vi.fn();
    const { unmount } = render(
      <StreamlitPanel
        getNotebook={() => ({
          format: 1,
          cells: [{ id: "a", type: "code", source: "# app.py\nprint(1)" }],
        })}
        loader={() => Promise.resolve(() => ({ unmount: unmountApp }))}
      />,
    );
    await userEvent
      .setup()
      .click(screen.getByRole("button", { name: messages["lab.app.run"] }));
    await screen.findByRole("button", { name: messages["lab.app.stop"] });
    unmount();
    expect(
      document.querySelector(`link[href="${STLITE_BASE}stlite.css"]`),
    ).toBeNull();
  });

  it("ErrorBoundary render xatosini tutadi va o'zbekcha fallback ko'rsatadi", async () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const onReload = vi.fn();
    let shouldThrow = true;
    function Bomb() {
      if (shouldThrow) throw new Error("boom");
      return <p>tiklandi</p>;
    }
    try {
      render(
        <ErrorBoundary onReload={onReload}>
          <Bomb />
        </ErrorBoundary>,
      );
      expect(screen.getByRole("alert")).toHaveTextContent(
        messages["errorBoundary.title"],
      );
      expect(
        screen.getByText(messages["errorBoundary.body"]),
      ).toBeInTheDocument();
      shouldThrow = false;
      await userEvent
        .setup()
        .click(
          screen.getByRole("button", {
            name: messages["errorBoundary.reload"],
          }),
        );
      expect(onReload).toHaveBeenCalledTimes(1);
      expect(screen.getByText("tiklandi")).toBeInTheDocument();
    } finally {
      spy.mockRestore();
    }
  });

  it("ErrorBoundary: resetKey o'zgarsa xato tozalanadi, sog' bola qayta yaratilmaydi (fokus saqlanadi)", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => undefined);
    let mounts = 0;
    let shouldThrow = false;
    function Child() {
      const [id] = useState(() => ++mounts);
      if (shouldThrow) throw new Error("boom");
      return <p>bola {id}</p>;
    }
    try {
      const { rerender } = render(
        <ErrorBoundary resetKey="/a">
          <Child />
        </ErrorBoundary>,
      );
      rerender(
        <ErrorBoundary resetKey="/b">
          <Child />
        </ErrorBoundary>,
      );
      expect(screen.getByText("bola 1")).toBeInTheDocument();
      expect(mounts).toBe(1);

      shouldThrow = true;
      rerender(
        <ErrorBoundary resetKey="/c">
          <Child />
        </ErrorBoundary>,
      );
      expect(screen.getByRole("alert")).toHaveTextContent(
        messages["errorBoundary.title"],
      );
      shouldThrow = false;
      rerender(
        <ErrorBoundary resetKey="/d">
          <Child />
        </ErrorBoundary>,
      );
      expect(screen.queryByRole("alert")).toBeNull();
      expect(screen.getByText(/^bola \d+$/)).toBeInTheDocument();
    } finally {
      spy.mockRestore();
    }
  });
});
