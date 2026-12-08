/** MLab logotipi belgisi (#515): "M" — neyron tarmoq grafi, o'rtadagi urg'u tugun "o'rganish" nuqtasi.
 * Geometriya `public/favicon.svg` va sertifikat PDF'i (`backend/apps/certificates/pdf.py`) bilan bir xil.
 * Rang — `currentColor` (sarlavhada `--nav-text`, yorug' va qorong'i rejimda), urg'u — `--logo-accent`.
 * Bezak: ekran o'quvchi uchun nom yonidagi "MLab" matnidan olinadi (`aria-hidden`).
 */
const NODES: ReadonlyArray<readonly [number, number]> = [
  [16, 46],
  [16, 18],
  [48, 18],
  [48, 46],
];

export default function LogoMark({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="9 11 46 42" aria-hidden="true" focusable="false">
      <path
        d="M16 46 V18 L32 34 L48 18 V46"
        fill="none"
        stroke="currentColor"
        strokeWidth={6}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {NODES.map(([cx, cy]) => (
        <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r={5.5} fill="currentColor" />
      ))}
      <circle cx={32} cy={34} r={7} fill="var(--logo-accent)" data-testid="logo-accent" />
    </svg>
  );
}
