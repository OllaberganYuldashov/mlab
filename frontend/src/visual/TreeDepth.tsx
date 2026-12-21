/** CNT-03 `tree-depth` (#359): qarorlar daraxti chuqurligi slayderi va qaror hududlari. */
import { useMemo, useState } from "react";
import { t } from "../i18n";
import { twoClasses } from "./math";
import { fitTree, predictTree, treeAccuracy } from "./mathWidgets2";

const SIZE = 260;
const GRID = 24;
const COLORS = ["var(--chart-1)", "var(--chart-2)"] as const;
const AREAS = ["var(--info-bg)", "var(--warn-bg)"] as const;

export default function TreeDepth({
  seed = 42,
  maxDepth = 6,
  title,
}: {
  seed?: number;
  maxDepth?: number;
  title?: string;
}) {
  const [depth, setDepth] = useState(1);
  const train = useMemo(() => twoClasses(seed), [seed]);
  const tree = useMemo(() => fitTree(train, depth), [train, depth]);

  const cells = useMemo(() => {
    const out: { x: number; y: number; label: 0 | 1 }[] = [];
    for (let i = 0; i < GRID; i++) {
      for (let j = 0; j < GRID; j++) {
        const x = (i + 0.5) / GRID;
        const y = (j + 0.5) / GRID;
        out.push({ x, y, label: predictTree(tree, x, y) });
      }
    }
    return out;
  }, [tree]);

  const accuracy = Math.round(treeAccuracy(train, tree) * 100);
  const cell = SIZE / GRID;
  return (
    <figure className="visual">
      {title && <figcaption>{title}</figcaption>}
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        role="img"
        aria-label={t("visual.tree.alt", { depth })}
      >
        {cells.map((c, i) => (
          <rect
            key={i}
            x={c.x * SIZE - cell / 2}
            y={SIZE - c.y * SIZE - cell / 2}
            width={cell}
            height={cell}
            fill={AREAS[c.label]}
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
        {t("visual.tree.depth", { value: depth })}
        <input
          type="range"
          min={1}
          max={maxDepth}
          step={1}
          value={depth}
          onChange={(e) => setDepth(Number(e.target.value))}
        />
      </label>
      <p aria-live="polite" data-testid="tree-accuracy">
        {t("visual.tree.accuracy", { value: accuracy })}
      </p>
    </figure>
  );
}
