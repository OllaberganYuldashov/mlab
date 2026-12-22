import { describe, expect, it, vi } from "vitest";
import { MLAB_PY } from "./mlab";
import type { FromWorker } from "./protocol";
import {
  createWorkerHandler,
  MLAB_MODULE,
  type Pyodide,
} from "./pyodide.worker";

interface FakeModule {
  load: (name: string) => string;
}

function createFakePyodide() {
  const sysModules = new Map<string, FakeModule>();
  const pyGlobals = new Map<string, unknown>();
  const loadedPackages: (string | string[])[] = [];
  const initScripts: string[] = [];

  const py: Pyodide = {
    setStdout: () => undefined,
    setStderr: () => undefined,
    loadPackagesFromImports: async () => undefined,
    loadPackage: async (names) => {
      loadedPackages.push(names);
    },
    runPython: (code: string) => {
      initScripts.push(code);
      if (code.includes('types.ModuleType("mlab")')) {
        const mod: FakeModule = {
          load: (name: string) => `DataFrame(${name})`,
        };
        if (/sys\.modules\[["']mlab["']\]\s*=/.test(code)) {
          sysModules.set("mlab", mod);
        }
        if (
          /globals\(\)\[["']mlab["']\]\s*=/.test(code) ||
          /^\s*mlab\s*=/m.test(code)
        ) {
          pyGlobals.set("mlab", mod);
        }
        return undefined;
      }
      if (code.includes("_mlab_figures")) {
        return {
          toJs: () => [],
          toString: () => "[]",
          destroy: () => undefined,
        };
      }
      return undefined;
    },
    runPythonAsync: async (code: string) => {
      if (/^\s*import\s+mlab\b/m.test(code)) {
        const mod = sysModules.get("mlab");
        if (!mod) throw new Error("ModuleNotFoundError: No module named 'mlab'");
        pyGlobals.set("mlab", mod);
      }
      const match = code.match(/\bmlab\.load\(["']([^"']+)["']\)/);
      if (match) {
        const mod = pyGlobals.get("mlab") as FakeModule | undefined;
        if (!mod) throw new Error("NameError: name 'mlab' is not defined");
        return mod.load(match[1] ?? "");
      }
      return undefined;
    },
  };

  return { py, sysModules, pyGlobals, loadedPackages, initScripts };
}

describe("pyodide.worker — mlab global nomlar fazosi (LAB-04, #597)", () => {
  it("MLAB_MODULE: sys.modules['mlab'] va globals()['mlab'] ikkalasiga bog'lanadi, builtins ga tegmaydi", () => {
    expect(MLAB_MODULE).toContain(JSON.stringify(MLAB_PY));
    expect(MLAB_MODULE).toContain('sys.modules["mlab"]');
    expect(MLAB_MODULE).toContain('globals()["mlab"]');
    expect(MLAB_MODULE).not.toContain("builtins");
  });

  it("mlab.load('iris') import mlab siz ishlaydi va pandas yuklanadi", async () => {
    const fake = createFakePyodide();
    const messages: FromWorker[] = [];
    const handle = createWorkerHandler(
      (msg) => messages.push(msg),
      async () => fake.py,
    );

    await handle({ type: "run", id: 1, code: 'df = mlab.load("iris")' });

    expect(fake.sysModules.has("mlab")).toBe(true);
    expect(fake.pyGlobals.has("mlab")).toBe(true);
    expect(fake.pyGlobals.get("mlab")).toBe(fake.sysModules.get("mlab"));
    expect(fake.loadedPackages).toContainEqual(["pandas"]);
    expect(messages).toContainEqual({
      type: "done",
      id: 1,
      result: "DataFrame(iris)",
    });
  });

  it("import mlab bilan ham avvalgidek ishlaydi", async () => {
    const fake = createFakePyodide();
    const messages: FromWorker[] = [];
    const handle = createWorkerHandler(
      (msg) => messages.push(msg),
      async () => fake.py,
    );

    await handle({
      type: "run",
      id: 2,
      code: 'import mlab\ndf = mlab.load("iris")',
    });

    expect(fake.sysModules.has("mlab")).toBe(true);
    expect(messages).toContainEqual({
      type: "done",
      id: 2,
      result: "DataFrame(iris)",
    });
  });

  it("worker qayta ochilganda (kernel restart) mlab global fazoda qayta tiklanadi", async () => {
    const first = createFakePyodide();
    const firstMsgs: FromWorker[] = [];
    const handle1 = createWorkerHandler(
      (msg) => firstMsgs.push(msg),
      async () => first.py,
    );
    await handle1({ type: "run", id: 1, code: 'df = mlab.load("iris")' });
    expect(firstMsgs).toContainEqual({
      type: "done",
      id: 1,
      result: "DataFrame(iris)",
    });

    // LAB-06 restart: yangi worker yangi Pyodide bilan boot() qiladi
    const second = createFakePyodide();
    const secondMsgs: FromWorker[] = [];
    const handle2 = createWorkerHandler(
      (msg) => secondMsgs.push(msg),
      async () => second.py,
    );
    await handle2({ type: "run", id: 2, code: 'df = mlab.load("titanic")' });
    expect(second.pyGlobals.has("mlab")).toBe(true);
    expect(secondMsgs).toContainEqual({
      type: "done",
      id: 2,
      result: "DataFrame(titanic)",
    });
  });

  it("warmup dan keyin ham mlab.load importsiz va qayta boot qilmasdan ishlaydi", async () => {
    const fake = createFakePyodide();
    const loadPyodide = vi.fn(async () => fake.py);
    const messages: FromWorker[] = [];
    const handle = createWorkerHandler(
      (msg) => messages.push(msg),
      loadPyodide,
    );

    await handle({ type: "warmup" });
    await handle({ type: "run", id: 3, code: 'df = mlab.load("iris")' });

    expect(loadPyodide).toHaveBeenCalledOnce();
    expect(fake.loadedPackages).toContainEqual(["numpy", "pandas"]);
    expect(messages).toContainEqual({
      type: "done",
      id: 3,
      result: "DataFrame(iris)",
    });
  });
});
