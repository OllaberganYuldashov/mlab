/** MON-07: qadamlar bo'yicha taqsimot — jadval (ekran o'quvchi uchun) va unda CSS ustun (yangi kutubxonasiz). */
import { t } from "../i18n";
import type { MonitorStep, MonitorTile } from "./live";
import { NOT_STARTED, SUBMITTED, stepCounts } from "./steps";

function rowTitle(key: string, title: string): string {
  if (key === NOT_STARTED) return t("monitor.notStarted");
  if (key === SUBMITTED) return t("monitor.color.green");
  return title;
}

export default function StepChart({
  steps,
  tiles,
}: {
  steps: MonitorStep[];
  tiles: MonitorTile[];
}) {
  const rows = stepCounts(steps, tiles);
  const total = Math.max(tiles.length, 1);
  return (
    <table className="step-chart">
      <caption>{t("monitor.chart")}</caption>
      <thead>
        <tr>
          <th scope="col">{t("monitor.step")}</th>
          <th scope="col">{t("monitor.students")}</th>
          <th scope="col" aria-hidden="true" />
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.key}>
            <th scope="row">{rowTitle(row.key, row.title)}</th>
            <td>{row.count}</td>
            <td aria-hidden="true">
              <span
                className="step-bar"
                style={{ width: `${(row.count / total) * 100}%` }}
              />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
