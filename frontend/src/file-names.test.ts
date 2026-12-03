// @vitest-environment node
/// <reference types="node" />
/** #285 (LAB-01): Windows/macOS fayl tizimi katta-kichik harfni ajratmaydi — `notebook.ts` va `Notebook.tsx`
 * kabi faqat harf registri bilan farq qiladigan modullar `tsc` va Vitest importlarini chalkashtiradi. */
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const SRC = fileURLToPath(new URL(".", import.meta.url));

/** Kengaytmasiz modul nomi: `Notebook.tsx` → `notebook`, `notebook-view.test.tsx` → `notebook-view.test`. */
function stem(name: string): string {
  return name.replace(/\.(d\.ts|tsx?|jsx?|css|json)$/, "");
}

function moduleKey(name: string): string {
  return stem(name).toLowerCase();
}

function collisions(dir: string): string[] {
  const found: string[] = [];
  const seen = new Map<string, string>();
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      found.push(...collisions(join(dir, entry.name)));
      continue;
    }
    const key = moduleKey(entry.name);
    const other = seen.get(key);
    // `foo.ts` va `foo.css` — bir xil nom, to'qnashuv emas; `notebook.ts` va `Notebook.tsx` — to'qnashuv.
    if (other !== undefined && stem(other) !== stem(entry.name)) found.push(`${join(dir, other)} ↔ ${entry.name}`);
    else seen.set(key, entry.name);
  }
  return found;
}

describe("fayl nomlari (#285)", () => {
  it("src ichida faqat harf registri bilan farq qiladigan modul nomlari yo'q", () => {
    expect(collisions(SRC)).toEqual([]);
  });

  it("moduleKey registr va kengaytmani hisobga olmaydi", () => {
    expect(moduleKey("Notebook.tsx")).toBe(moduleKey("notebook.ts"));
    expect(moduleKey("NotebookView.tsx")).not.toBe(moduleKey("notebook.ts"));
  });
});
