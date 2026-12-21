/** CNT-03 `decision-boundary` (#358): logistik regressiya — C va chegara (threshold) slayderlari. */
import { useMemo, useState } from "react";
import { t } from "../i18n";
import { twoClasses } from "./math";
import { classificationMetrics, logisticProb, trainLogistic } from "./mathWidgets";

const SIZE = 260;
const GRID = 24;
const COLORS = ["var(--chart-1)", "var(--chart-2)"] as const;
const AREAS = ["var(--info-bg)", "var(--warn-bg)"] as const;
const C_VALUES = [0.1, 0.25, 0.5, 1, 2, 5, 10] as const;

export default function DecisionBoundary({
  seed = 42,
  title,
}: {
  seed?: number;
  title?: string;
}) {
  const [cIndex, setCIndex] = useState(3); // C = 1
  const [threshold, setThreshold] = useState(0.5);

  const c = C_VALUES[cIndex] ?? 1;
  const train = useMemo(() => twoClasses(seed), [seed]);
  const model = useMemo(() => trainLogistic(train, c), [train, c]);

  const cells = useMemo(() => {
    const out: { x: number; y: number; label: 0 | 1 }[] = [];
    for (let i = 0; i < GRID; i++) {
      for (let j = 0; j < GRID; j++) {
        const x = (i + 0.5) / GRID;
        const y = (j + 0.5) / GRID;
        const label = logisticProb(model, x, y) >= threshold ? 1 : 0;
        out.push({ x, y, label });
      }
    }
    return out;
  }, [model, threshold]);

  const metrics = useMemo(
    () => classificationMetrics(train, model, threshold),
    [train, model, threshold],
  );

  const cell = SIZE / GRID;
  return (
    <figure className="visual">
      {title && <figcaption>{title}</figcaption>}
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        role="img"
        aria-label={t("visual.boundary.alt", { c: String(c), threshold: threshold.toFixed(2) })}
      >
        {cells.map((item, i) => (
          <rect
            key={i}
            x={item.x * SIZE - cell / 2}
            y={SIZE - item.y * SIZE - cell / 2}
            width={cell}
            height={cell}
            fill={AREAS[item.label]}
          />
        ))}
        {train.map((p, i) => (
          <circle
            key={i}
            cx={p.x * SIZE}
            cy={SIZE - p.y * SIZE}
            r={4}
            fill={COLORS[p.label]}
            stroke="var(--surface)"
          />
        ))}
      </svg>
      <label className="slider">
        {t("visual.boundary.c", { value: String(c) })}
        <input
          type="range"
          min={0}
          max={C_VALUES.length - 1}
          step={1}
          value={cIndex}
          onChange={(e) => setCIndex(Number(e.target.value))}
        />
      </label>
      <label className="slider">
        {t("visual.boundary.threshold", { value: threshold.toFixed(2) })}
        <input
          type="range"
          min={0.1}
          max={0.9}
          step={0.05}
          value={threshold}
          onChange={(e) => setThreshold(Number(e.target.value))}
        />
      </label>
      <p aria-live="polite" data-testid="boundary-metrics">
        {t("visual.boundary.metrics", {
          accuracy: Math.round(metrics.accuracy * 100),
          precision: Math.round(metrics.precision * 100),
          recall: Math.round(metrics.recall * 100),
        })}
      </p>
    </figure>
  );
}
