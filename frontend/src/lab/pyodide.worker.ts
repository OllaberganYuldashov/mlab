/**
 * Pyodide Web Worker (I2-13; LAB-02, LAB-03, ADR-0006). Python shu oqimda ishlaydi — sahifa qotmaydi.
 * Fayllar o'z serverdan (`/pyodide/<versiya>/`), paketlar kod importlariga qarab yuklanadi.
 * Worker'ga sessiya yoki token berilmaydi; `document` yo'q — CSRF token o'qilmaydi.
 */
import {
  type FromWorker,
  PYODIDE_BASE,
  SEABORN_WHEEL,
  type ToWorker,
} from "./protocol";
import { MLAB_PY } from "./mlab";

export interface PyProxyLike {
  toJs(): unknown;
  toString(): string;
  destroy(): void;
}

export interface Pyodide {
  runPython(code: string): unknown;
  runPythonAsync(code: string): Promise<unknown>;
  loadPackage(
    names: string | string[],
    options?: { messageCallback?: (m: string) => void },
  ): Promise<unknown>;
  loadPackagesFromImports(
    code: string,
    options?: { messageCallback?: (m: string) => void },
  ): Promise<unknown>;
  setStdout(options: { batched: (line: string) => void }): void;
  setStderr(options: { batched: (line: string) => void }): void;
}

export type LoadPyodide = (options: { indexURL: string }) => Promise<Pyodide>;

const quiet = { messageCallback: () => undefined };

// matplotlib grafiklarini PNG (base64) qilib oladi va yopadi: DOM'da SVG to'planmaydi (NFR-02 xotira).
const FIGURES = `
import sys
def _mlab_figures():
    if "matplotlib.pyplot" not in sys.modules:
        return []
    import base64, io
    import matplotlib.pyplot as plt
    out = []
    for num in plt.get_fignums():
        buf = io.BytesIO()
        plt.figure(num).savefig(buf, format="png", bbox_inches="tight", dpi=90)
        out.append(base64.b64encode(buf.getvalue()).decode())
    plt.close("all")
    return out
_mlab_figures()
`;

// LAB-04 (#597): `mlab` moduli — manbasi `mlab.ts` da (stlite ilovasi ham shu faylni oladi, ADR-0008).
// Faqat `sys.modules["mlab"]` ga bog'lanadi: `checker.ts` va server `sandbox/runner.py` alohida nomlar
// fazosida bajarilgani uchun talaba kodi `import mlab` bilan yoziladi (bo'sh/dataset starter notebook'larda tayyor).
export const MLAB_MODULE = `
import sys, types
_mlab = types.ModuleType("mlab")
exec(${JSON.stringify(MLAB_PY)}, _mlab.__dict__)
sys.modules["mlab"] = _mlab
del _mlab
`;

function show(value: unknown): string | null {
  if (value === undefined || value === null) return null;
  if (typeof value === "object" && "toString" in value && "destroy" in value) {
    const proxy = value as PyProxyLike;
    const text = proxy.toString();
    proxy.destroy();
    return text;
  }
  return String(value);
}

export function createWorkerHandler(
  post: (message: FromWorker) => void,
  loadPyodide: LoadPyodide,
): (message: ToWorker) => Promise<void> {
  let current = 0;
  let booting: Promise<Pyodide> | null = null;

  function boot(): Promise<Pyodide> {
    booting ??= (async () => {
      try {
        post({ type: "status", status: "loading" });
        const py = await loadPyodide({ indexURL: PYODIDE_BASE });
        py.setStdout({
          batched: (text) => post({ type: "stdout", id: current, text }),
        });
        py.setStderr({
          batched: (text) => post({ type: "stderr", id: current, text }),
        });
        py.runPython("import os; os.environ['MPLBACKEND'] = 'AGG'");
        py.runPython(MLAB_MODULE);
        post({ type: "status", status: "ready" });
        return py;
      } catch (error) {
        booting = null;
        post({ type: "status", status: "idle" });
        throw error;
      }
    })();
    return booting;
  }

  // `imports` — paketlarni qaysi koddan aniqlash (AGR-01 "Tekshirish": talaba kodi dastur ichida satr bo'lib turadi).
  async function run(id: number, code: string, imports = code): Promise<void> {
    current = id;
    try {
      const py = await boot();
      await py.loadPackagesFromImports(imports, quiet);
      if (/\bmlab\b/.test(imports)) await py.loadPackage(["pandas"], quiet);
      if (/^\s*(import|from)\s+seaborn\b/m.test(imports) && SEABORN_WHEEL) {
        await py.loadPackage(["numpy", "pandas", "matplotlib", "scipy"], quiet);
        await py.loadPackage(`${PYODIDE_BASE}${SEABORN_WHEEL}`, quiet);
      }
      const result = show(await py.runPythonAsync(code));
      const figures = py.runPython(FIGURES) as PyProxyLike;
      const pngs = figures.toJs() as string[];
      figures.destroy();
      for (const png of pngs) post({ type: "figure", id, png });
      post({ type: "done", id, result });
    } catch (error) {
      post({
        type: "error",
        id,
        message: error instanceof Error ? error.message : String(error),
      });
    }
  }

  // NFR-02: laboratoriya ochilganda fonda tayyorlanish — talaba o'qib turganda Python va eng ko'p ishlatiladigan
  // paketlar yuklanadi; birinchi katak tezroq ishlaydi. Xato bo'lsa jim — keyingi `run` qayta urinadi.
  async function warmup(): Promise<void> {
    try {
      const py = await boot();
      await py.loadPackage(["numpy", "pandas"], quiet);
    } catch {
      booting = null;
    }
  }

  let queue: Promise<void> = Promise.resolve();
  return (message: ToWorker) => {
    if (message.type === "run") {
      queue = queue.then(() => run(message.id, message.code, message.imports));
    } else if (message.type === "warmup") {
      queue = queue.then(warmup);
    }
    return queue;
  };
}

async function defaultLoadPyodide(options: {
  indexURL: string;
}): Promise<Pyodide> {
  const module = (await import(
    /* @vite-ignore */ `${PYODIDE_BASE}pyodide.mjs`
  )) as {
    loadPyodide: LoadPyodide;
  };
  return module.loadPyodide(options);
}

if (typeof window === "undefined") {
  const ctx = self as unknown as {
    postMessage(message: FromWorker, transfer?: Transferable[]): void;
    onmessage: ((event: MessageEvent<ToWorker>) => void) | null;
  };
  const handle = createWorkerHandler(
    (message) => ctx.postMessage(message),
    defaultLoadPyodide,
  );
  ctx.onmessage = (event) => {
    void handle(event.data);
  };
}
