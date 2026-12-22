/**
 * Laboratoriya avtosaqlashi (I2-17; LAB-05). Server: `PUT /api/labs/{code}/work` (optimistik `version`).
 *
 * - O'zgarish bo'lsa har 10 soniyada va har ishga tushirishda saqlanadi; bir vaqtda bitta so'rov.
 * - Tarmoq uzilsa: oxirgi holat brauzerda (localStorage, try/catch) va qayta urinish eksponensial
 *   (2 → 60 s) yoki `online` hodisasida. Sahifa qayta ochilsa, yuborilmagan nusxa tiklanadi.
 * - 409: ish boshqa oynada o'zgargan — foydalanuvchi tanlaydi (o'zimniki / serverdagi).
 * - 403 `lab_closed`: oyna yopildi — saqlash to'xtaydi, lokal nusxa qoladi; qayta ochilsa `resume()` (#594).
 * - 400 `invalid_text` (#561): matnda NUL yoki buzilgan Unicode — aniq xabar, belgi o'chirilgach saqlanadi.
 */
import { api, type ApiSchema } from "../api";
import type { Notebook } from "./notebook";

export const SAVE_INTERVAL_MS = 10_000;
const MAX_BACKOFF_MS = 60_000;

export type SaveStatus =
  | { kind: "idle" }
  | { kind: "saving" }
  | { kind: "saved"; at: string }
  | { kind: "offline"; retryInMs: number }
  | { kind: "conflict"; serverVersion: number; serverNotebook: Notebook | null }
  | { kind: "closed" }
  | { kind: "error"; invalidText?: boolean };

export type SaveOutcome =
  | { kind: "saved"; version: number; savedAt: string }
  | { kind: "conflict"; version: number; notebook: Notebook | null }
  | { kind: "closed" }
  | { kind: "offline" }
  | { kind: "error"; invalidText?: boolean };

interface LocalCopy {
  base: number;
  notebook: Notebook;
}

const PREFIX = "mlab:lab:";
const SESSION_PREFIXES = [PREFIX, "mlab:quiz:queue:", "mlab:quiz:preview:"];
const SESSION_KEYS = new Set(["mlab:announcements:seen"]);
const key = (code: string) => `${PREFIX}${code}`;

/** Chiqish va kirishda: umumiy kompyuterda keyingi talaba oldingisining qoralama va holatini ko'rmasin. */
export function clearLabDrafts(): void {
  try {
    const keys = Array.from({ length: window.localStorage.length }, (_, i) =>
      window.localStorage.key(i),
    );
    for (const k of keys) {
      if (
        k &&
        (SESSION_PREFIXES.some((p) => k.startsWith(p)) || SESSION_KEYS.has(k))
      ) {
        window.localStorage.removeItem(k);
      }
    }
  } catch {
    // localStorage yo'q — tozalaydigan narsa ham yo'q.
  }
}

// #595: sessiya tugaganda kim chiqib ketgani (shu tab uchun). O'sha foydalanuvchi qayta kirsa,
// lab qoralamalari o'chirilmaydi; boshqasi kirsa — `clearLabDrafts()` (umumiy kompyuter).
const DRAFT_OWNER = "mlab:draft-owner";

export function keepDraftsFor(owner: string): void {
  try {
    window.sessionStorage.setItem(DRAFT_OWNER, owner);
  } catch {
    // sessionStorage yo'q — qayta kirishda qoralamalar odatdagidek tozalanadi.
  }
}

/** Kirishda: sessiyasi tugagan o'sha foydalanuvchi bo'lmasa — qoralamalarni tozalaydi. */
export function clearLabDraftsUnlessOwner(owner: string): void {
  let kept: string | null;
  try {
    kept = window.sessionStorage.getItem(DRAFT_OWNER);
    window.sessionStorage.removeItem(DRAFT_OWNER);
  } catch {
    kept = null;
  }
  if (kept !== owner) clearLabDrafts();
}

export function readLocal(code: string): LocalCopy | null {
  try {
    const raw = window.localStorage.getItem(key(code));
    if (!raw) return null;
    const value = JSON.parse(raw) as LocalCopy;
    return typeof value.base === "number" && value.notebook?.format === 1
      ? value
      : null;
  } catch {
    return null;
  }
}

function writeLocal(code: string, copy: LocalCopy | null): void {
  try {
    if (copy) window.localStorage.setItem(key(code), JSON.stringify(copy));
    else window.localStorage.removeItem(key(code));
  } catch {
    // Xususiy rejim yoki to'lgan xotira — server saqlashi baribir ishlaydi.
  }
}

export async function putWorkAt(
  url: string,
  version: number,
  notebook: Notebook,
): Promise<SaveOutcome> {
  try {
    const result = await api<
      ApiSchema<"LabSaveOut"> | ApiSchema<"DatasetLabSaveOut">
    >(url, {
      method: "PUT",
      body: { version, notebook },
    });
    if (result.ok)
      return {
        kind: "saved",
        version: result.data.version,
        savedAt: result.data.saved_at,
      };
    const data = (result.data ?? {}) as {
      code?: string;
      current_version?: number;
      notebook?: Notebook | null;
    };
    if (result.status === 409 && data.code === "version_conflict")
      return {
        kind: "conflict",
        version: data.current_version ?? 0,
        notebook: data.notebook ?? null,
      };
    if (result.status === 403 && data.code === "lab_closed")
      return { kind: "closed" };
    if (result.status === 400 && data.code === "invalid_text")
      return { kind: "error", invalidText: true };
    if (result.networkError || result.status >= 500 || result.status === 429)
      return { kind: "offline" };
    return { kind: "error" };
  } catch {
    return { kind: "offline" };
  }
}

export async function putWork(
  code: string,
  version: number,
  notebook: Notebook,
): Promise<SaveOutcome> {
  return putWorkAt(`/api/labs/${code}/work`, version, notebook);
}

export async function putDatasetWork(
  name: string,
  version: number,
  notebook: Notebook,
): Promise<SaveOutcome> {
  return putWorkAt(`/api/datasets/${name}/work`, version, notebook);
}

interface Deps {
  save: (version: number, notebook: Notebook) => Promise<SaveOutcome>;
  schedule: (fn: () => void, ms: number) => () => void;
}

export class Autosave {
  private version: number;
  private notebook: Notebook;
  private dirty: boolean;
  private saving = false;
  private again = false;
  private failures = 0;
  private cancelRetry: (() => void) | null = null;
  private stopped = false;
  private closedByWindow = false;

  constructor(
    private readonly code: string,
    start: { version: number; notebook: Notebook; dirty: boolean },
    private readonly onStatus: (status: SaveStatus) => void,
    private readonly deps: Deps = {
      save: (version, notebook) => putWork(code, version, notebook),
      schedule: (fn, ms) => {
        const id = setTimeout(fn, ms);
        return () => clearTimeout(id);
      },
    },
  ) {
    this.version = start.version;
    this.notebook = start.notebook;
    this.dirty = start.dirty;
    if (start.dirty)
      writeLocal(code, { base: this.version, notebook: this.notebook });
  }

  /** Sahifa ochilganda: yuborilmagan lokal nusxa bo'lsa — o'sha (asosi bilan), aks holda serverdagi. */
  static initial(
    code: string,
    server: { version: number; notebook: Notebook | null },
    fallback: Notebook,
  ): { version: number; notebook: Notebook; dirty: boolean } {
    const local = readLocal(code);
    const serverNotebook = server.notebook ?? fallback;
    if (
      local &&
      JSON.stringify(local.notebook) !== JSON.stringify(server.notebook)
    )
      return { version: local.base, notebook: local.notebook, dirty: true };
    return { version: server.version, notebook: serverNotebook, dirty: false };
  }

  change(notebook: Notebook): void {
    this.notebook = notebook;
    this.dirty = true;
    writeLocal(this.code, { base: this.version, notebook });
  }

  /** Har 10 soniyada (taymer) — faqat o'zgarish bo'lsa. */
  tick(): void {
    if (this.dirty) void this.flush();
  }

  /** Darhol saqlash (ishga tushirishda, oynadan chiqishda, tarmoq qaytganda). */
  async flush(): Promise<void> {
    if (this.stopped) return;
    if (this.saving) {
      this.again = true;
      return;
    }
    this.cancelRetry?.();
    this.cancelRetry = null;
    this.saving = true;
    this.onStatus({ kind: "saving" });
    const sent = this.notebook;
    const outcome = await this.deps.save(this.version, sent);
    this.saving = false;
    if (this.stopped) return;
    switch (outcome.kind) {
      case "saved":
        this.failures = 0;
        this.version = outcome.version;
        if (this.notebook === sent) {
          this.dirty = false;
          writeLocal(this.code, null);
        } else {
          writeLocal(this.code, {
            base: this.version,
            notebook: this.notebook,
          });
        }
        this.onStatus({ kind: "saved", at: outcome.savedAt });
        break;
      case "offline": {
        this.failures += 1;
        const wait = Math.min(MAX_BACKOFF_MS, 2000 * 2 ** (this.failures - 1));
        this.cancelRetry = this.deps.schedule(() => void this.flush(), wait);
        this.onStatus({ kind: "offline", retryInMs: wait });
        return;
      }
      case "conflict":
        this.stopped = true;
        this.onStatus({
          kind: "conflict",
          serverVersion: outcome.version,
          serverNotebook: outcome.notebook,
        });
        return;
      case "closed":
        this.stopped = true;
        this.closedByWindow = true;
        this.onStatus({ kind: "closed" });
        return;
      case "error":
        this.onStatus(
          outcome.invalidText
            ? { kind: "error", invalidText: true }
            : { kind: "error" },
        );
        return;
    }
    if (this.again) {
      this.again = false;
      if (this.dirty) await this.flush();
    }
  }

  /** 409 dan keyin: o'zimnikini serverdagi versiya ustidan yozish yoki serverdagini olish. */
  resolve(
    keepMine: boolean,
    serverVersion: number,
    serverNotebook: Notebook | null,
  ): Notebook {
    this.stopped = false;
    this.version = serverVersion;
    if (keepMine) {
      void this.flush();
      return this.notebook;
    }
    this.notebook = serverNotebook ?? this.notebook;
    this.dirty = false;
    writeLocal(this.code, null);
    this.onStatus({ kind: "idle" });
    return this.notebook;
  }

  /** #594: oyna yopilgani sababli to'xtagan (lokal nusxa saqlanib turibdi). */
  get closed(): boolean {
    return this.closedByWindow;
  }

  /** #594 (ACC-06): oyna qayta ochildi — saqlash davom etadi; yuborilmagan o'zgarish darhol ketadi. */
  resume(): void {
    if (!this.closedByWindow) return;
    this.closedByWindow = false;
    this.stopped = false;
    if (this.dirty) void this.flush();
    else this.onStatus({ kind: "idle" });
  }

  stop(): void {
    this.stopped = true;
    this.cancelRetry?.();
  }
}
