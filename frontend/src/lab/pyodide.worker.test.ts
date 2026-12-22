import { describe, expect, it, vi } from "vitest";
import { notebookCode } from "./checker";
import { MLAB_PY } from "./mlab";
import { datasetStarterNotebook, emptyNotebook } from "./notebook";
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

describe("pyodide.worker — mlab moduli va starter kod (LAB-04, #597)", () => {
  it("MLAB_MODULE: faqat sys.modules['mlab'] ga bog'lanadi, globals/builtins ga tegmaydi", () => {
    expect(MLAB_MODULE).toContain(JSON.stringify(MLAB_PY));
    expect(MLAB_MODULE).toContain('sys.modules["mlab"]');
    expect(MLAB_MODULE).toContain("del _mlab");
    expect(MLAB_MODULE).not.toContain('globals()["mlab"]');
    expect(MLAB_MODULE).not.toContain("globals()['mlab']");
    expect(MLAB_MODULE).not.toContain("builtins");
  });

  it("import mlab bilan mlab.load('iris') ishlaydi va pandas yuklanadi", async () => {
    const fake = createFakePyodide();
    const messages: FromWorker[] = [];
    const handle = createWorkerHandler(
      (msg) => messages.push(msg),
      async () => fake.py,
    );

    await handle({
      type: "run",
      id: 1,
      code: 'import mlab\ndf = mlab.load("iris")',
    });

    expect(fake.sysModules.has("mlab")).toBe(true);
    expect(fake.loadedPackages).toContainEqual(["pandas"]);
    expect(messages).toContainEqual({
      type: "done",
      id: 1,
      result: "DataFrame(iris)",
    });
  });

  it("import mlab siz mlab.load() NameError beradi (checker.ts va sandbox bilan bir xil)", async () => {
    const fake = createFakePyodide();
    const messages: FromWorker[] = [];
    const handle = createWorkerHandler(
      (msg) => messages.push(msg),
      async () => fake.py,
    );

    await handle({ type: "run", id: 2, code: 'df = mlab.load("iris")' });

    expect(fake.sysModules.has("mlab")).toBe(true);
    expect(fake.pyGlobals.has("mlab")).toBe(false);
    expect(messages).toContainEqual({
      type: "error",
      id: 2,
      message: "NameError: name 'mlab' is not defined",
    });
  });

  it("emptyNotebook va datasetStarterNotebook kodi worker'da xatosiz bajariladi", async () => {
    const fake = createFakePyodide();
    const messages: FromWorker[] = [];
    const handle = createWorkerHandler(
      (msg) => messages.push(msg),
      async () => fake.py,
    );

    await handle({
      type: "run",
      id: 3,
      code: `${notebookCode(emptyNotebook())}df = mlab.load("iris")`,
    });
    expect(messages).toContainEqual({
      type: "done",
      id: 3,
      result: "DataFrame(iris)",
    });

    const fresh = createFakePyodide();
    const freshMsgs: FromWorker[] = [];
    const handleFresh = createWorkerHandler(
      (msg) => freshMsgs.push(msg),
      async () => fresh.py,
    );
    await handleFresh({
      type: "run",
      id: 4,
      code: notebookCode(datasetStarterNotebook("titanic")),
    });
    expect(freshMsgs).toContainEqual({
      type: "done",
      id: 4,
      result: "DataFrame(titanic)",
    });
  });

  it("warmup dan keyin qayta boot qilmasdan import mlab ishlaydi", async () => {
    const fake = createFakePyodide();
    const loadPyodide = vi.fn(async () => fake.py);
    const messages: FromWorker[] = [];
    const handle = createWorkerHandler(
      (msg) => messages.push(msg),
      loadPyodide,
    );

    await handle({ type: "warmup" });
    await handle({
      type: "run",
      id: 5,
      code: 'import mlab\ndf = mlab.load("iris")',
    });

    expect(loadPyodide).toHaveBeenCalledOnce();
    expect(fake.loadedPackages).toContainEqual(["numpy", "pandas"]);
    expect(messages).toContainEqual({
      type: "done",
      id: 5,
      result: "DataFrame(iris)",
    });
  });
});
