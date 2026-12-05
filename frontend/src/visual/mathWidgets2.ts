/** CNT-03 (#359): k-means, PCA, qarorlar daraxti va neyron uchun sof hisoblar. */
import { type Labeled, type Point, seeded } from "./math";

/** k-means uchun 3 ta klaster atrofidagi 36 nuqta ([0.05, 0.95]). */
export function kmeansPoints(seed: number): Point[] {
  const rand = seeded(seed);
  const jitter = () => (rand() + rand() - 1) * 0.14;
  const clamp = (v: number) => Math.min(0.95, Math.max(0.05, v));
  const centers: Point[] = [
    [0.24, 0.28],
    [0.74, 0.3],
    [0.5, 0.76],
  ];
  const out: Point[] = [];
  for (const [cx, cy] of centers) {
    for (let i = 0; i < 12; i++) out.push([clamp(cx + jitter()), clamp(cy + jitter())]);
  }
  return out;
}

export function initCentroids(points: Point[], k: number): Point[] {
  const step = Math.max(1, Math.floor(points.length / k));
  const out: Point[] = [];
  for (let i = 0; i < k; i++) {
    const p = points[(i * step) % points.length] ?? [0.5, 0.5];
    out.push([p[0], p[1]]);
  }
  return out;
}

export function assignClusters(
  points: Point[],
  centroids: Point[],
): { labels: number[]; inertia: number } {
  let inertia = 0;
  const labels = points.map(([x, y]) => {
    let best = 0;
    let bestD = Infinity;
    for (let i = 0; i < centroids.length; i++) {
      const c = centroids[i] ?? [0, 0];
      const d = (x - c[0]) ** 2 + (y - c[1]) ** 2;
      if (d < bestD) {
        bestD = d;
        best = i;
      }
    }
    inertia += bestD;
    return best;
  });
  return { labels, inertia };
}

export function updateCentroids(points: Point[], centroids: Point[], labels: number[]): Point[] {
  return centroids.map((prev, idx) => {
    let sx = 0;
    let sy = 0;
    let count = 0;
    for (let i = 0; i < points.length; i++) {
      if (labels[i] === idx) {
        const p = points[i] ?? [0, 0];
        sx += p[0];
        sy += p[1];
        count++;
      }
    }
    return count === 0 ? prev : [sx / count, sy / count];
  });
}

/** PCA uchun korrelyatsiyalangan 2D nuqtalar. */
export function correlatedPoints(seed: number): Point[] {
  const rand = seeded(seed);
  const out: Point[] = [];
  for (let i = 0; i < 28; i++) {
    const t = (rand() - 0.5) * 0.72;
    const perp = (rand() + rand() - 1) * 0.14;
    const x = Math.min(0.95, Math.max(0.05, 0.5 + t * 0.85 - perp * 0.5));
    const y = Math.min(0.95, Math.max(0.05, 0.5 + t * 0.55 + perp * 0.85));
    out.push([x, y]);
  }
  return out;
}

export interface PcaResult {
  mean: Point;
  pc1AngleDeg: number;
  totalVariance: number;
}

/** 2D PCA: kovariatsiya matritsasining asosiy xos vektori va umumiy dispersiya. */
export function fitPca(points: Point[]): PcaResult {
  const n = Math.max(1, points.length);
  const mx = points.reduce((s, [x]) => s + x, 0) / n;
  const my = points.reduce((s, [, y]) => s + y, 0) / n;
  let cxx = 0;
  let cxy = 0;
  let cyy = 0;
  for (const [x, y] of points) {
    const dx = x - mx;
    const dy = y - my;
    cxx += dx * dx;
    cxy += dx * dy;
    cyy += dy * dy;
  }
  cxx /= n;
  cxy /= n;
  cyy /= n;
  const angleRad = 0.5 * Math.atan2(2 * cxy, cxx - cyy);
  let deg = Math.round(((angleRad * 180) / Math.PI) % 180);
  if (deg < 0) deg += 180;
  return { mean: [mx, my], pc1AngleDeg: deg, totalVariance: cxx + cyy };
}

export function projectPoint(point: Point, mean: Point, angleDeg: number): Point {
  const rad = (angleDeg * Math.PI) / 180;
  const ux = Math.cos(rad);
  const uy = Math.sin(rad);
  const dot = (point[0] - mean[0]) * ux + (point[1] - mean[1]) * uy;
  return [mean[0] + dot * ux, mean[1] + dot * uy];
}

export function retainedVarianceRatio(
  points: Point[],
  mean: Point,
  angleDeg: number,
  totalVariance: number,
): number {
  if (totalVariance <= 1e-12) return 1;
  const rad = (angleDeg * Math.PI) / 180;
  const ux = Math.cos(rad);
  const uy = Math.sin(rad);
  let sumSq = 0;
  for (const [x, y] of points) {
    const dot = (x - mean[0]) * ux + (y - mean[1]) * uy;
    sumSq += dot * dot;
  }
  return Math.min(1, sumSq / points.length / totalVariance);
}

export type TreeNode =
  | { leaf: true; label: 0 | 1 }
  | { leaf: false; axis: "x" | "y"; threshold: number; left: TreeNode; right: TreeNode };

function gini(rows: Labeled[]): number {
  if (rows.length === 0) return 0;
  const p1 = rows.filter((r) => r.label === 1).length / rows.length;
  return 1 - p1 * p1 - (1 - p1) * (1 - p1);
}

function majority(rows: Labeled[]): 0 | 1 {
  const ones = rows.filter((r) => r.label === 1).length;
  return ones * 2 >= rows.length ? 1 : 0;
}

/** Gini mezonli oddiy CART qarorlar daraxti (maxDepth: 1..6). */
export function fitTree(rows: Labeled[], maxDepth: number, depth = 0): TreeNode {
  if (depth >= maxDepth || rows.length <= 2 || gini(rows) === 0) {
    return { leaf: true, label: majority(rows) };
  }
  let bestScore = Infinity;
  let bestAxis: "x" | "y" = "x";
  let bestThreshold = 0.5;
  let bestLeft: Labeled[] = [];
  let bestRight: Labeled[] = [];

  for (const axis of ["x", "y"] as const) {
    const vals = [...new Set(rows.map((r) => r[axis]))].sort((a, b) => a - b);
    for (let i = 0; i < vals.length - 1; i++) {
      const thr = ((vals[i] ?? 0) + (vals[i + 1] ?? 0)) / 2;
      const left = rows.filter((r) => r[axis] <= thr);
      const right = rows.filter((r) => r[axis] > thr);
      if (left.length === 0 || right.length === 0) continue;
      const score = (left.length * gini(left) + right.length * gini(right)) / rows.length;
      if (score < bestScore) {
        bestScore = score;
        bestAxis = axis;
        bestThreshold = thr;
        bestLeft = left;
        bestRight = right;
      }
    }
  }
  if (bestLeft.length === 0 || bestRight.length === 0) {
    return { leaf: true, label: majority(rows) };
  }
  return {
    leaf: false,
    axis: bestAxis,
    threshold: bestThreshold,
    left: fitTree(bestLeft, maxDepth, depth + 1),
    right: fitTree(bestRight, maxDepth, depth + 1),
  };
}

export function predictTree(node: TreeNode, x: number, y: number): 0 | 1 {
  let cur = node;
  while (!cur.leaf) {
    const v = cur.axis === "x" ? x : y;
    cur = v <= cur.threshold ? cur.left : cur.right;
  }
  return cur.label;
}

export function treeAccuracy(rows: Labeled[], node: TreeNode): number {
  const right = rows.filter((r) => predictTree(node, r.x, r.y) === r.label).length;
  return right / Math.max(1, rows.length);
}

export type Activation = "sigmoid" | "relu" | "tanh";

export function activate(z: number, kind: Activation): number {
  if (kind === "relu") return Math.max(0, z);
  if (kind === "tanh") return Math.tanh(z);
  if (z >= 0) return 1 / (1 + Math.exp(-z));
  const ez = Math.exp(z);
  return ez / (1 + ez);
}
