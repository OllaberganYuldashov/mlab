import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { clearLabDrafts } from "../lab/autosave";
import { mockApi } from "../test-utils";

vi.mock("../lab/runtime", () => ({
  getRuntime: () => ({
    warmup: vi.fn(),
    run: vi.fn().mockResolvedValue({ events: [], result: "ok", error: null, durationMs: 2 }),
    restart: vi.fn(),
  }),
}));

vi.mock("../lab/CodeEditor", () => ({
  default: ({
    value,
    label,
    onChange,
    onRun,
  }: {
    value: string;
    label: string;
    onChange?: (value: string) => void;
    onRun?: (action?: "stay" | "next" | "insert") => void;
  }) => (
    <textarea
      aria-label={label}
      defaultValue={value}
      onChange={(e) => onChange?.(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === "Enter" && e.shiftKey) {
          e.preventDefault();
          onRun?.("next");
        }
      }}
    />
  ),
}));

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Test Talaba",
  role: "student",
  direction: 1,
  must_change_password: false,
};

const DATASET_WORK = {
  dataset: {
    name: "iris",
    title: "Iris gullari",
    description: "3 tur zambaq gulining 150 ta o'lchovi.",
    rows: 150,
    columns: ["sepal_length", "species"],
  },
  version: 0,
  notebook: null,
  saved_at: null,
};

beforeEach(() => {
  vi.stubGlobal("WebSocket", undefined);
  clearLabDrafts();
});

afterEach(() => {
  cleanup();
  clearLabDrafts();
  vi.unstubAllGlobals();
});

describe("dataset bo'yicha erkin laboratoriya (LAB-04, #354)", () => {
  it("boshlang'ich notebook df = mlab.load va df.head() bilan ochiladi va avtosaqlanadi", async () => {
    let putBody: unknown = null;
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/datasets/iris/work": () => ({ status: 200, body: DATASET_WORK }),
      "PUT /api/datasets/iris/work": (call) => {
        putBody = call.body;
        return {
          status: 200,
          body: { version: 1, saved_at: "2026-12-06T12:00:00Z" },
        };
      },
    });
    window.history.replaceState(null, "", "/datasets/iris/lab");
    render(<App />);

    expect(
      await screen.findByRole("heading", { name: /Iris gullari/ }),
    ).toBeInTheDocument();
    expect(screen.getByText(messages["datasetLab.ungraded"])).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: messages["datasetLab.back"] }),
    ).toHaveAttribute("href", "/datasets");

    // #580 (D-01, D-19): erkin dataset laboratoriyasida ham sticky amallar paneli va kernel indikatori bor
    const toolbar = screen.getByRole("toolbar", {
      name: messages["lab.actions.toolbar"],
    });
    expect(toolbar).toContainElement(
      screen.getByRole("button", { name: messages["lab.runAll"] }),
    );
    expect(toolbar).toContainElement(
      screen.getByRole("button", { name: messages["lab.restart"] }),
    );
    expect(screen.getByTestId("kernel-status")).toBeInTheDocument();

    const editor = screen.getByRole("textbox", {
      name: messages["lab.cell.code"].replace("{n}", "1"),
    }) as HTMLTextAreaElement;
    expect(editor.value).toBe('import mlab\ndf = mlab.load("iris")\ndf.head()');

    fireEvent.change(editor, {
      target: { value: 'import mlab\ndf = mlab.load("iris")\ndf.describe()' },
    });
    fireEvent.keyDown(editor, { key: "Enter", shiftKey: true });

    await waitFor(() => expect(putBody).not.toBeNull());
    expect((putBody as { version: number }).version).toBe(0);
    expect(await screen.findByText(/Saqlandi:/)).toBeInTheDocument();
  });

  it("409 conflict bo'lganda server versiyasini olish ishlaydi", async () => {
    const serverNb = {
      format: 1,
      cells: [{ id: "srv1", type: "code", source: 'df = mlab.load("iris")\ndf.tail()' }],
    };
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/datasets/iris/work": () => ({
        status: 200,
        body: {
          ...DATASET_WORK,
          version: 1,
          notebook: { format: 1, cells: [{ id: "c1", type: "code", source: "x = 1" }] },
        },
      }),
      "PUT /api/datasets/iris/work": () => ({
        status: 409,
        body: {
          code: "version_conflict",
          current_version: 2,
          notebook: serverNb,
        },
      }),
    });
    window.history.replaceState(null, "", "/datasets/iris/lab");
    render(<App />);

    const editor = (await screen.findByRole("textbox", {
      name: messages["lab.cell.code"].replace("{n}", "1"),
    })) as HTMLTextAreaElement;
    fireEvent.change(editor, { target: { value: "x = 2" } });
    fireEvent(window, new Event("online"));

    const btn = await screen.findByRole("button", { name: messages["save.useServer"] });
    fireEvent.click(btn);
    expect(
      ((await screen.findByRole("textbox", {
        name: messages["lab.cell.code"].replace("{n}", "1"),
      })) as HTMLTextAreaElement).value,
    ).toContain("df.tail()");
  });

  it("404, 403, tarmoq xatosi va no-talaba holatlari", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/datasets/unknown/work": () => ({ status: 404, body: {} }),
    });
    window.history.replaceState(null, "", "/datasets/unknown/lab");
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["datasetLab.notFound"],
    );
    cleanup();

    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/datasets/iris/work": () => ({ status: 403, body: {} }),
    });
    window.history.replaceState(null, "", "/datasets/iris/lab");
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["topics.noAccess"],
    );
    cleanup();

    mockApi({
      "GET /api/auth/me": () => ({
        status: 200,
        body: { ...STUDENT, role: "instructor" },
      }),
    });
    render(<App />);
    expect(
      await screen.findByRole("heading", { name: messages["notFound.title"] }),
    ).toBeInTheDocument();
  });
});
