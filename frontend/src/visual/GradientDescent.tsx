/** CNT-03 `gradient-descent` (#358): o'rganish tezligi va qadamlar — yo'qotish egri chizig'ida nuqta harakati. */
import { useMemo, useState } from "react";
import { t } from "../i18n";
import { gradientDescentPath } from "./mathWidgets";

const W = 320;
const H = 220;
const PAD = 28;
const X_MIN = -4;
const X_MAX = 4;
const Y_MAX = 16.5;

export default function GradientDescent({
  startX = -3,
  lr: initialLr = 0.25,
  steps: initialSteps = 6,
  title,
}: {
  startX?: number;
  lr?: number;
  steps?: number;
  title?: string;
}) {
  const [lr, setLr] = useState(initialLr);
  const [steps, setSteps] = useState(initialSteps);
  const [x0, setX0] = useState(startX);

  const path = useMemo(() => gradientDescentPath(x0, lr, steps), [x0, lr, steps]);
  const current = path[path.length - 1] ?? { x: x0, loss: x0 * x0 };
  const diverged = Math.abs(current.x) > Math.abs(x0) + 0.05 && Math.abs(x0) > 0.01;

  const sx = (x: number) =>
    PAD + ((Math.max(X_MIN, Math.min(X_MAX, x)) - X_MIN) / (X_MAX - X_MIN)) * (W - 2 * PAD);
  const sy = (y: number) => H - PAD - (Math.min(Y_MAX, y) / Y_MAX) * (H - 2 * PAD);

  const curve = useMemo(() => {
    const pts: string[] = [];
    for (let i = 0; i <= 80; i++) {
      const x = X_MIN + (i / 80) * (X_MAX - X_MIN);
      pts.push(`${sx(x).toFixed(1)},${sy(x * x).toFixed(1)}`);
    }
    return pts.join(" ");
  }, []);

  return (
    <figure className="visual">
      {title && <figcaption>{title}</figcaption>}
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={t("visual.gd.alt", { lr: lr.toFixed(2), steps, x: current.x.toFixed(2) })}
      >
        <line x1={PAD} y1={H - PAD} x2={W - PAD} y2={H - PAD} stroke="var(--border)" />
        <line x1={sx(0)} y1={PAD} x2={sx(0)} y2={H - PAD} stroke="var(--border)" strokeDasharray="3 3" />
        <polyline fill="none" stroke="var(--chart-1)" strokeWidth={2} points={curve} />
        {path.slice(1).map((pt, i) => {
          const prev = path[i];
          if (!prev) return null;
          return (
            <line
              key={i}
              x1={sx(prev.x)}
              y1={sy(prev.loss)}
              x2={sx(pt.x)}
              y2={sy(pt.loss)}
              stroke="var(--chart-2)"
              strokeWidth={1.8}
            />
          );
        })}
        {path.map((pt, i) => (
          <circle
            key={i}
            cx={sx(pt.x)}
            cy={sy(pt.loss)}
            r={i === path.length - 1 ? 5.5 : 3}
            fill={i === path.length - 1 ? (diverged ? "var(--chart-5)" : "var(--chart-3)") : "var(--chart-2)"}
            stroke="var(--surface)"
          />
        ))}
      </svg>
      <label className="slider">
        {t("visual.gd.lr", { value: lr.toFixed(2) })}
        <input
          type="range"
          min={0.05}
          max={1.15}
          step={0.05}
          value={lr}
          onChange={(e) => setLr(Number(e.target.value))}
        />
      </label>
      <label className="slider">
        {t("visual.gd.steps", { value: steps })}
        <input
          type="range"
          min={0}
          max={25}
          step={1}
          value={steps}
          onChange={(e) => setSteps(Number(e.target.value))}
        />
      </label>
      <label className="slider">
        {t("visual.gd.startX", { value: x0.toFixed(1) })}
        <input
          type="range"
          min={-3.5}
          max={3.5}
          step={0.5}
          value={x0}
          onChange={(e) => setX0(Number(e.target.value))}
        />
      </label>
      <p aria-live="polite" data-testid="gd-status">
        {t("visual.gd.status", { x: current.x.toFixed(2), loss: current.loss.toFixed(3) })}
        {diverged ? ` — ${t("visual.gd.diverged")}` : ""}
      </p>
    </figure>
  );
}
