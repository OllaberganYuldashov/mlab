/** CNT-03 `pca-project` (#359): 2D nuqtalar, bosh komponent o'qi va proyeksiya dispersiyasi. */
import { useMemo, useState } from "react";
import { t } from "../i18n";
import {
  correlatedPoints,
  fitPca,
  projectPoint,
  retainedVarianceRatio,
} from "./mathWidgets2";

const SIZE = 260;

export default function PcaProject({
  seed = 11,
  title,
}: {
  seed?: number;
  title?: string;
}) {
  const points = useMemo(() => correlatedPoints(seed), [seed]);
  const pca = useMemo(() => fitPca(points), [points]);
  const [angle, setAngle] = useState(0);

  const ratio = useMemo(
    () => retainedVarianceRatio(points, pca.mean, angle, pca.totalVariance),
    [points, pca, angle],
  );

  const rad = (angle * Math.PI) / 180;
  const ux = Math.cos(rad);
  const uy = Math.sin(rad);
  const [mx, my] = pca.mean;
  const x1 = (mx - 0.65 * ux) * SIZE;
  const y1 = SIZE - (my - 0.65 * uy) * SIZE;
  const x2 = (mx + 0.65 * ux) * SIZE;
  const y2 = SIZE - (my + 0.65 * uy) * SIZE;

  return (
    <figure className="visual">
      {title && <figcaption>{title}</figcaption>}
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        role="img"
        aria-label={t("visual.pca.alt", { angle, variance: Math.round(ratio * 100) })}
      >
        <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="var(--chart-3)" strokeWidth={2.2} />
        {points.map((p, i) => {
          const proj = projectPoint(p, pca.mean, angle);
          return (
            <g key={i}>
              <line
                x1={p[0] * SIZE}
                y1={SIZE - p[1] * SIZE}
                x2={proj[0] * SIZE}
                y2={SIZE - proj[1] * SIZE}
                stroke="var(--border)"
                strokeDasharray="2 2"
              />
              <circle cx={p[0] * SIZE} cy={SIZE - p[1] * SIZE} r={3.5} fill="var(--chart-1)" stroke="var(--surface)" />
              <circle cx={proj[0] * SIZE} cy={SIZE - proj[1] * SIZE} r={2.8} fill="var(--chart-2)" />
            </g>
          );
        })}
      </svg>
      <label className="slider">
        {t("visual.pca.angle", { value: angle })}
        <input
          type="range"
          min={0}
          max={179}
          step={1}
          value={angle}
          onChange={(e) => setAngle(Number(e.target.value))}
        />
      </label>
      <p aria-live="polite" data-testid="pca-variance">
        {t("visual.pca.variance", { value: Math.round(ratio * 100) })}
      </p>
      <button
        type="button"
        className="btn-secondary btn-sm"
        onClick={() => setAngle(pca.pc1AngleDeg)}
      >
        {t("visual.pca.best")}
      </button>
    </figure>
  );
}
