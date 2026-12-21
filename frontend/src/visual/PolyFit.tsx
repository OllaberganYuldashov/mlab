/** CNT-03 `poly-fit` (#358): polinom darajasi slayderi — underfitting/overfitting, o'qitish va test MSE. */
import { useMemo, useState } from "react";
import { t } from "../i18n";
import { evalPoly, fitPoly, polyMse, sineDataset } from "./mathWidgets";

const W = 320;
const H = 220;
const PAD = 28;
const Y_MIN = -1.8;
const Y_MAX = 1.8;

export default function PolyFit({
  seed = 7,
  maxDegree = 9,
  title,
}: {
  seed?: number;
  maxDegree?: number;
  title?: string;
}) {
  const [degree, setDegree] = useState(1);
  const { train, test } = useMemo(() => sineDataset(seed), [seed]);
  const coeffs = useMemo(() => fitPoly(train, degree), [train, degree]);
  const trainErr = useMemo(() => polyMse(train, coeffs), [train, coeffs]);
  const testErr = useMemo(() => polyMse(test, coeffs), [test, coeffs]);

  const sx = (x: number) => PAD + x * (W - 2 * PAD);
  const sy = (y: number) => {
    const clamped = Math.max(Y_MIN, Math.min(Y_MAX, y));
    return H - PAD - ((clamped - Y_MIN) / (Y_MAX - Y_MIN)) * (H - 2 * PAD);
  };

  const trueCurve = useMemo(() => {
    const pts: string[] = [];
    for (let i = 0; i <= 60; i++) {
      const x = i / 60;
      pts.push(`${sx(x).toFixed(1)},${sy(Math.sin(2 * Math.PI * x)).toFixed(1)}`);
    }
    return pts.join(" ");
  }, []);

  const fitCurve = useMemo(() => {
    const pts: string[] = [];
    for (let i = 0; i <= 60; i++) {
      const x = i / 60;
      pts.push(`${sx(x).toFixed(1)},${sy(evalPoly(coeffs, x)).toFixed(1)}`);
    }
    return pts.join(" ");
  }, [coeffs]);

  const diagnosisKey =
    degree <= 1
      ? "visual.poly.underfit"
      : degree >= 6 && testErr > trainErr * 2
        ? "visual.poly.overfit"
        : "visual.poly.balanced";

  return (
    <figure className="visual">
      {title && <figcaption>{title}</figcaption>}
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={t("visual.poly.alt", { degree })}
      >
        <line x1={PAD} y1={sy(0)} x2={W - PAD} y2={sy(0)} stroke="var(--border)" strokeDasharray="3 3" />
        <line x1={PAD} y1={PAD} x2={PAD} y2={H - PAD} stroke="var(--border)" />
        <polyline fill="none" stroke="var(--border)" strokeDasharray="4 3" strokeWidth={1.5} points={trueCurve} />
        <polyline fill="none" stroke="var(--chart-3)" strokeWidth={2.2} points={fitCurve} />
        {train.map(([x, y], i) => (
          <circle key={`tr-${i}`} cx={sx(x)} cy={sy(y)} r={3.8} fill="var(--chart-1)" stroke="var(--surface)" />
        ))}
        {test.map(([x, y], i) => (
          <circle key={`te-${i}`} cx={sx(x)} cy={sy(y)} r={3.8} fill="var(--chart-2)" stroke="var(--surface)" />
        ))}
      </svg>
      <label className="slider">
        {t("visual.poly.degree", { value: degree })}
        <input
          type="range"
          min={1}
          max={maxDegree}
          step={1}
          value={degree}
          onChange={(e) => setDegree(Number(e.target.value))}
        />
      </label>
      <p aria-live="polite" data-testid="poly-metrics">
        {t("visual.poly.metrics", {
          train: trainErr.toFixed(3),
          test: testErr.toFixed(3),
          state: t(diagnosisKey),
        })}
      </p>
    </figure>
  );
}
