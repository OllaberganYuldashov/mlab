/** CNT-03 (#358): gradient tushish, polinom regressiya va logistik chegara uchun sof hisoblar. */
import { type Labeled, type Point, seeded } from "./math";

export interface GdStep {
  x: number;
  loss: number;
}

/** L(x) = x^2 bo'yicha gradient tushish trayektoriyasi (x_{t+1} = x_t - lr * 2 * x_t). */
export function gradientDescentPath(startX: number, lr: number, steps: number): GdStep[] {
  const path: GdStep[] = [];
  let x = startX;
  for (let i = 0; i <= steps; i++) {
    const clamped = Math.max(-50, Math.min(50, x));
    path.push({ x: clamped, loss: clamped * clamped });
    x = clamped - lr * 2 * clamped;
  }
  return path;
}

/** Deterministik sin(2*pi*x) + shovqin: o'qitish va test to'plamlari. */
export function sineDataset(seed: number): { train: Point[]; test: Point[] } {
  const rand = seeded(seed);
  const noise = () => (rand() + rand() - 1) * 0.28;
  const train: Point[] = [];
  const test: Point[] = [];
  for (let i = 0; i < 12; i++) {
    const x = (i + 0.5) / 12;
    train.push([x, Math.sin(2 * Math.PI * x) + noise()]);
  }
  for (let i = 0; i < 10; i++) {
    const x = (i + 0.35) / 10;
    test.push([x, Math.sin(2 * Math.PI * x) + noise()]);
  }
  return { train, test };
}

/** Polinom regressiya: normal tenglamalar + kichik L2 barqarorlashtirish (Gauss usuli). */
export function fitPoly(points: Point[], degree: number): number[] {
  const m = degree + 1;
  const A: number[][] = Array.from({ length: m }, () => Array<number>(m + 1).fill(0));
  for (const [x, y] of points) {
    const pows: number[] = [1];
    for (let k = 1; k < 2 * m; k++) pows.push((pows[k - 1] ?? 1) * x);
    for (let i = 0; i < m; i++) {
      const row = A[i];
      if (!row) continue;
      for (let j = 0; j < m; j++) row[j] = (row[j] ?? 0) + (pows[i + j] ?? 0);
      row[m] = (row[m] ?? 0) + (pows[i] ?? 0) * y;
    }
  }
  for (let i = 0; i < m; i++) {
    const row = A[i];
    if (row) row[i] = (row[i] ?? 0) + 1e-7;
  }
  for (let col = 0; col < m; col++) {
    let pivot = col;
    for (let r = col + 1; r < m; r++) {
      if (Math.abs(A[r]?.[col] ?? 0) > Math.abs(A[pivot]?.[col] ?? 0)) pivot = r;
    }
    const tmp = A[col];
    const piv = A[pivot];
    if (tmp && piv) {
      A[col] = piv;
      A[pivot] = tmp;
    }
    const diag = A[col]?.[col] ?? 1;
    if (Math.abs(diag) < 1e-12) continue;
    for (let r = col + 1; r < m; r++) {
      const factor = (A[r]?.[col] ?? 0) / diag;
      for (let c = col; c <= m; c++) {
        const row = A[r];
        if (row) row[c] = (row[c] ?? 0) - factor * (A[col]?.[c] ?? 0);
      }
    }
  }
  const coeffs = Array<number>(m).fill(0);
  for (let r = m - 1; r >= 0; r--) {
    let sum = A[r]?.[m] ?? 0;
    for (let c = r + 1; c < m; c++) sum -= (A[r]?.[c] ?? 0) * (coeffs[c] ?? 0);
    const diag = A[r]?.[r] ?? 1;
    coeffs[r] = Math.abs(diag) < 1e-12 ? 0 : sum / diag;
  }
  return coeffs;
}

export function evalPoly(coeffs: number[], x: number): number {
  let acc = 0;
  let xp = 1;
  for (const c of coeffs) {
    acc += c * xp;
    xp *= x;
  }
  return acc;
}

export function polyMse(points: Point[], coeffs: number[]): number {
  return (
    points.reduce((sum, [x, y]) => sum + (evalPoly(coeffs, x) - y) ** 2, 0) /
    Math.max(1, points.length)
  );
}

export interface LogisticModel {
  w1: number;
  w2: number;
  b: number;
}

export function sigmoid(z: number): number {
  if (z >= 0) return 1 / (1 + Math.exp(-z));
  const ez = Math.exp(z);
  return ez / (1 + ez);
}

/** L2-regulyarizatsiyali logistik regressiya (C — regulyarizatsiyaning teskarisi). */
export function trainLogistic(train: Labeled[], c: number): LogisticModel {
  let w1 = 0;
  let w2 = 0;
  let b = 0;
  const n = Math.max(1, train.length);
  const reg = 1 / Math.max(0.05, c);
  const lr = 1.2;
  for (let iter = 0; iter < 150; iter++) {
    let g1 = 0;
    let g2 = 0;
    let gb = 0;
    for (const p of train) {
      const err = sigmoid(w1 * p.x + w2 * p.y + b) - p.label;
      g1 += err * p.x;
      g2 += err * p.y;
      gb += err;
    }
    w1 -= lr * (g1 / n + (reg / n) * w1);
    w2 -= lr * (g2 / n + (reg / n) * w2);
    b -= lr * (gb / n);
  }
  return { w1, w2, b };
}

export function logisticProb(model: LogisticModel, x: number, y: number): number {
  return sigmoid(model.w1 * x + model.w2 * y + model.b);
}

export function classificationMetrics(
  train: Labeled[],
  model: LogisticModel,
  threshold: number,
): { accuracy: number; precision: number; recall: number } {
  let tp = 0;
  let fp = 0;
  let fn = 0;
  let tn = 0;
  for (const p of train) {
    const pred = logisticProb(model, p.x, p.y) >= threshold ? 1 : 0;
    if (pred === 1 && p.label === 1) tp++;
    else if (pred === 1 && p.label === 0) fp++;
    else if (pred === 0 && p.label === 1) fn++;
    else tn++;
  }
  const total = Math.max(1, tp + fp + fn + tn);
  return {
    accuracy: (tp + tn) / total,
    precision: tp + fp === 0 ? 0 : tp / (tp + fp),
    recall: tp + fn === 0 ? 0 : tp / (tp + fn),
  };
}
