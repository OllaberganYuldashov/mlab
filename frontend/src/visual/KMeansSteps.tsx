/** CNT-03 `kmeans-steps` (#359): k-means klasterlash — k slayderi va "Keyingi qadam" bilan markazlar siljishi. */
import { useMemo, useState } from "react";
import { t } from "../i18n";
import type { Point } from "./math";
import { assignClusters, initCentroids, kmeansPoints, updateCentroids } from "./mathWidgets2";

const SIZE = 260;
const PALETTE = [
  "var(--chart-1)",
  "var(--chart-2)",
  "var(--chart-3)",
  "var(--chart-4)",
  "var(--chart-5)",
  "var(--chart-6)",
] as const;

export default function KMeansSteps({
  seed = 5,
  kMax = 5,
  title,
}: {
  seed?: number;
  kMax?: number;
  title?: string;
}) {
  const points = useMemo(() => kmeansPoints(seed), [seed]);
  const [k, setK] = useState(Math.min(3, kMax));
  const [step, setStep] = useState(0);
  const [centroids, setCentroids] = useState<Point[]>(() =>
    initCentroids(kmeansPoints(seed), Math.min(3, kMax)),
  );

  const { labels, inertia } = useMemo(
    () => assignClusters(points, centroids),
    [points, centroids],
  );

  function changeK(nextK: number) {
    setK(nextK);
    setStep(0);
    setCentroids(initCentroids(points, nextK));
  }

  function nextStep() {
    setCentroids((prev) => updateCentroids(points, prev, assignClusters(points, prev).labels));
    setStep((s) => s + 1);
  }

  function reset() {
    setStep(0);
    setCentroids(initCentroids(points, k));
  }

  return (
    <figure className="visual">
      {title && <figcaption>{title}</figcaption>}
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        role="img"
        aria-label={t("visual.kmeans.alt", { k, step })}
      >
        {points.map(([x, y], i) => {
          const cluster = labels[i] ?? 0;
          const color = PALETTE[cluster % PALETTE.length] ?? "var(--chart-1)";
          return (
            <circle
              key={i}
              cx={x * SIZE}
              cy={SIZE - y * SIZE}
              r={4}
              fill={color}
              stroke="var(--surface)"
            />
          );
        })}
        {centroids.map(([cx, cy], i) => {
          const color = PALETTE[i % PALETTE.length] ?? "var(--chart-1)";
          return (
            <g key={`c-${i}`}>
              <circle
                cx={cx * SIZE}
                cy={SIZE - cy * SIZE}
                r={7}
                fill={color}
                stroke="var(--text)"
                strokeWidth={2}
              />
            </g>
          );
        })}
      </svg>
      <label className="slider">
        {t("visual.kmeans.k", { k })}
        <input
          type="range"
          min={2}
          max={kMax}
          step={1}
          value={k}
          onChange={(e) => changeK(Number(e.target.value))}
        />
      </label>
      <p aria-live="polite" data-testid="kmeans-status">
        {t("visual.kmeans.status", { step, inertia: inertia.toFixed(3) })}
      </p>
      <div className="links">
        <button type="button" className="btn-secondary btn-sm" onClick={nextStep}>
          {t("visual.kmeans.next")}
        </button>
        <button type="button" className="btn-secondary btn-sm" onClick={reset}>
          {t("visual.kmeans.reset")}
        </button>
      </div>
    </figure>
  );
}
