/** CNT-03 `neuron` (#359): og'irlik (w), siljish (b) va aktivatsiya funksiyasi — chiqish grafigi. */
import { useMemo, useState } from "react";
import { t } from "../i18n";
import { type Activation, activate } from "./mathWidgets2";

const W = 320;
const H = 220;
const PAD = 28;
const X_MIN = -4;
const X_MAX = 4;

const sx = (x: number) => PAD + ((x - X_MIN) / (X_MAX - X_MIN)) * (W - 2 * PAD);
const sy = (y: number, yMin: number, yMax: number) => {
  const clamped = Math.max(yMin, Math.min(yMax, y));
  return H - PAD - ((clamped - yMin) / (yMax - yMin)) * (H - 2 * PAD);
};

export default function Neuron({ title }: { title?: string }) {
  const [w, setW] = useState(1);
  const [b, setB] = useState(0);
  const [activation, setActivation] = useState<Activation>("sigmoid");

  const [yMin, yMax] = activation === "relu" ? [-0.5, 6] : [-1.2, 1.2];

  const curve = useMemo(() => {
    const pts: string[] = [];
    for (let i = 0; i <= 80; i++) {
      const x = X_MIN + (i / 80) * (X_MAX - X_MIN);
      const y = activate(w * x + b, activation);
      pts.push(`${sx(x).toFixed(1)},${sy(y, yMin, yMax).toFixed(1)}`);
    }
    return pts.join(" ");
  }, [w, b, activation, yMin, yMax]);

  const zSample = w * 1 + b;
  const outSample = activate(zSample, activation);

  return (
    <figure className="visual">
      {title && <figcaption>{title}</figcaption>}
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={t("visual.neuron.alt", {
          activation,
          w: w.toFixed(1),
          b: b.toFixed(1),
        })}
      >
        <line x1={PAD} y1={sy(0, yMin, yMax)} x2={W - PAD} y2={sy(0, yMin, yMax)} stroke="var(--border)" />
        <line x1={sx(0)} y1={PAD} x2={sx(0)} y2={H - PAD} stroke="var(--border)" />
        <polyline fill="none" stroke="var(--chart-3)" strokeWidth={2.2} points={curve} />
        <circle cx={sx(1)} cy={sy(outSample, yMin, yMax)} r={5} fill="var(--chart-2)" stroke="var(--surface)" />
      </svg>
      <label className="slider">
        {t("visual.neuron.activation")}
        <select
          value={activation}
          onChange={(e) => setActivation(e.target.value as Activation)}
        >
          <option value="sigmoid">Sigmoid</option>
          <option value="relu">ReLU</option>
          <option value="tanh">tanh</option>
        </select>
      </label>
      <label className="slider">
        {t("visual.neuron.w", { value: w.toFixed(1) })}
        <input
          type="range"
          min={-3}
          max={3}
          step={0.2}
          value={w}
          onChange={(e) => setW(Number(e.target.value))}
        />
      </label>
      <label className="slider">
        {t("visual.neuron.b", { value: b.toFixed(1) })}
        <input
          type="range"
          min={-3}
          max={3}
          step={0.2}
          value={b}
          onChange={(e) => setB(Number(e.target.value))}
        />
      </label>
      <p aria-live="polite" data-testid="neuron-output">
        {t("visual.neuron.output", { z: zSample.toFixed(2), y: outSample.toFixed(3) })}
      </p>
    </figure>
  );
}
