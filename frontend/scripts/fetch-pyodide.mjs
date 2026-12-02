// ADR-0006: Pyodide fayllarini `pyodide.lock.json` bo'yicha yuklab, SHA-256 ni tekshiradi va
// `public/pyodide/<versiya>/` ga qo'yadi (Vite ularni `dist/` ga ko'chiradi). Xesh mos kelmasa — build to'xtaydi.
// Fayl allaqachon bor va xeshi to'g'ri bo'lsa — qayta yuklanmaydi. Repoga binar fayl tushmaydi (.gitignore).
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const lock = JSON.parse(readFileSync(join(root, "pyodide.lock.json"), "utf8"));
const target = join(root, "public", "pyodide", lock.version);
mkdirSync(target, { recursive: true });

const sha256 = (data) => createHash("sha256").update(data).digest("hex");

async function download(url) {
  // Node fetch HTTPS_PROXY ni hisobga olmaydi; proksi bo'lsa (bulut sessiyasi) curl ishlatiladi.
  if (process.env.HTTPS_PROXY || process.env.https_proxy) {
    return execFileSync("curl", ["-sSfL", "--retry", "3", url], { maxBuffer: 64 * 1024 * 1024 });
  }
  for (let attempt = 1; ; attempt++) {
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return Buffer.from(await response.arrayBuffer());
    } catch (error) {
      if (attempt >= 3) throw new Error(`${url}: ${error.message}`);
      await new Promise((resolve) => setTimeout(resolve, 1000 * attempt));
    }
  }
}

let fetched = 0;
for (const entry of lock.files) {
  const path = join(target, entry.file);
  if (existsSync(path) && sha256(readFileSync(path)) === entry.sha256) continue;
  const data = await download(entry.url ?? lock.base + entry.file);
  const actual = sha256(data);
  if (actual !== entry.sha256) {
    rmSync(path, { force: true });
    console.error(`XATO: ${entry.file} xeshi mos emas (kutilgan ${entry.sha256}, kelgan ${actual})`);
    process.exit(1);
  }
  writeFileSync(`${path}.part`, data);
  renameSync(`${path}.part`, path);
  fetched++;
}
console.log(`Pyodide ${lock.version}: ${lock.files.length} fayl tayyor (${fetched} ta yuklandi).`);

// ADR-0008: stlite (brauzerdagi Streamlit) — npm paketidan (`package-lock.json` integrity bilan) `public/stlite/<versiya>/`
// ga ko'chiriladi; source map'lar (~76 MB) ko'chirilmaydi. Tashqi CDN yo'q — sahifa hammasini o'z serverdan oladi.
// stlite worker'i paket ichida `data:` URL ko'rinishida; u blob → `importScripts(data:)` orqali ishga tushadi va prod CSP
// (`script-src 'self'`) uni bloklaydi. Shuning uchun worker alohida `stlite-worker.js` fayliga chiqariladi — shunda
// CSP'ga `blob:`/`data:` qo'shish kerak emas. Naqsh topilmasa (stlite yangilandi) — build to'xtaydi.
const stliteSrc = join(root, "node_modules", "@stlite", "browser");
const stliteVersion = JSON.parse(readFileSync(join(stliteSrc, "package.json"), "utf8")).version;
const stliteTarget = join(root, "public", "stlite", stliteVersion);
const WORKER_FILE = "stlite-worker.js";
if (!existsSync(join(stliteTarget, WORKER_FILE))) {
  const part = `${stliteTarget}.part`;
  rmSync(stliteTarget, { recursive: true, force: true });
  rmSync(part, { recursive: true, force: true });
  cpSync(join(stliteSrc, "build"), part, {
    recursive: true,
    filter: (path) => !path.endsWith(".map") && !path.endsWith(".d.ts"),
  });
  const marker = '"data:text/javascript;base64,';
  const chunks = readdirSync(part).filter(
    (name) => name.endsWith(".js") && readFileSync(join(part, name), "utf8").includes(marker),
  );
  if (chunks.length !== 1) {
    console.error(`XATO: stlite ${stliteVersion} da worker naqshi ${chunks.length} ta faylda (kutilgan 1) — ADR-0008`);
    process.exit(1);
  }
  const chunk = join(part, chunks[0]);
  const source = readFileSync(chunk, "utf8");
  const start = source.indexOf(marker);
  const end = source.indexOf('"', start + 1);
  if (source.indexOf(marker, end) !== -1) {
    console.error("XATO: stlite worker naqshi bir nechta — ADR-0008");
    process.exit(1);
  }
  writeFileSync(join(part, WORKER_FILE), Buffer.from(source.slice(start + marker.length, end), "base64"));
  writeFileSync(chunk, `${source.slice(0, start)}"./${WORKER_FILE}"${source.slice(end + 1)}`);
  renameSync(part, stliteTarget);
}
console.log(`stlite ${stliteVersion}: public/stlite/${stliteVersion}/ tayyor.`);
