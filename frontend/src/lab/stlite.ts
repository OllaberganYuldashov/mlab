/**
 * LAB-08, ADR-0008: brauzerdagi Streamlit (stlite). Ilova kodi — notebook'dagi birinchi qatori `# app.py` bo'lgan katak.
 * stlite JS va wheel'lari `/stlite/<versiya>/`, Python va paketlar `/pyodide/<versiya>/` — hammasi o'z serverdan (CDN yo'q).
 * Kod faqat brauzer worker'ida bajariladi (AGR-03); sessiya yoki token uzatilmaydi.
 */
import pkg from "../../package.json";
import lock from "../../pyodide.lock.json";
import { MLAB_PY } from "./mlab";
import type { Notebook } from "./notebook";
import { PYODIDE_BASE } from "./protocol";

export const STLITE_VERSION: string = pkg.dependencies["@stlite/browser"];
export const STLITE_BASE = `/stlite/${STLITE_VERSION}/`;
const APP_MARKER = /^#\s*app\.py\s*$/;
/** streamlit bog'liqliklari Pyodide lock'ida yo'q — PyPI wheel'lari o'z serverdan (`pyodide.lock.json`, digest bilan). */
const EXTRA_WHEELS = ["python_multipart-", "itsdangerous-"];

export interface StliteController {
  unmount(): void;
}
export type MountFn = (
  options: Record<string, unknown>,
  container: HTMLElement,
) => StliteController;

/** `# app.py` bilan boshlanadigan birinchi kod katagi (marker qatori olib tashlanmaydi — Python izohi). */
export function findAppSource(nb: Notebook): string | null {
  const cell = nb.cells.find(
    (c) =>
      c.type === "code" &&
      APP_MARKER.test((c.source.split("\n", 1)[0] ?? "").trim()),
  );
  return cell ? cell.source : null;
}

export function mountOptions(
  source: string,
  origin: string,
): Record<string, unknown> {
  const url = (path: string) => new URL(path, origin).href;
  const wheels = EXTRA_WHEELS.map((prefix) => {
    const entry = lock.files.find((f) => f.file.startsWith(prefix));
    if (!entry) throw new Error(`pyodide.lock.json da ${prefix} yo'q`);
    return url(PYODIDE_BASE + entry.file);
  });
  return {
    entrypoint: "app.py",
    files: { "app.py": source, "mlab.py": MLAB_PY },
    requirements: wheels,
    pyodideUrl: url(`${PYODIDE_BASE}pyodide.mjs`),
    wheelUrls: {
      stliteLib: url(`${STLITE_BASE}wheels/stlite_lib-0.1.0-py3-none-any.whl`),
      streamlit: url(
        `${STLITE_BASE}wheels/streamlit-1.65.0-cp314-none-any.whl`,
      ),
    },
    // Streamlit telemetriyasi tashqi domenga ketmasin (CSP baribir yopadi).
    streamlitConfig: { "browser.gatherUsageStats": false },
  };
}

export const STLITE_CSS_HREF = `${STLITE_BASE}stlite.css`;

export function removeStliteStyles(): void {
  document.querySelector(`link[href="${STLITE_CSS_HREF}"]`)?.remove();
}

/** stlite faqat shu sahifada dinamik yuklanadi — boshqa sahifalar bundle'i o'zgarmaydi. */
/* v8 ignore start -- haqiqiy brauzer importi; e2e (stlite.spec.ts) tekshiradi */
export async function loadStlite(): Promise<MountFn> {
  if (!document.querySelector(`link[href="${STLITE_CSS_HREF}"]`)) {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = STLITE_CSS_HREF;
    document.head.append(link);
  }
  const module = (await import(
    /* @vite-ignore */ `${STLITE_BASE}stlite.js`
  )) as {
    mount: MountFn;
  };
  return module.mount;
}
/* v8 ignore stop */
