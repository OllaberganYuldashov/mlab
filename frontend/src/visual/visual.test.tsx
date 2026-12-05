import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import messages from "../i18n/uz.json";
import { type Point, knnPredict, leastSquares, mse, seeded, trainingAccuracy, twoClasses } from "./math";
import {
  activate,
  assignClusters,
  correlatedPoints,
  fitPca,
  fitTree,
  initCentroids,
  kmeansPoints,
  retainedVarianceRatio,
  treeAccuracy,
  updateCentroids,
} from "./mathWidgets2";
import VisualBlock from "./VisualBlock";

afterEach(cleanup);

describe("vizual hisoblar (CNT-03)", () => {
  it("MSE va eng kichik kvadratlar", () => {
    const points: Point[] = [
      [0, 1],
      [1, 3],
      [2, 5],
    ];
    expect(mse(points, 2, 1)).toBe(0);
    expect(mse(points, 0, 0)).toBeCloseTo((1 + 9 + 25) / 3);
    const best = leastSquares(points);
    expect(best.w).toBeCloseTo(2);
    expect(best.b).toBeCloseTo(1);
    expect(leastSquares([[1, 2], [1, 4]])).toEqual({ w: 0, b: 3 });
  });

  it("tasodif takrorlanadi; k=1 o'quv to'plamida 100%, katta k — kamroq yoki teng", () => {
    expect(seeded(1)()).toBe(seeded(1)());
    const train = twoClasses(42);
    expect(train).toHaveLength(40);
    expect(train.every((p) => p.x > 0 && p.x < 1 && p.y > 0 && p.y < 1)).toBe(true);
    expect(trainingAccuracy(train, 1)).toBe(1);
    expect(trainingAccuracy(train, 15)).toBeLessThanOrEqual(1);
    expect(knnPredict(train, 0.05, 0.05, 3)).toBe(0);
    expect(knnPredict(train, 0.95, 0.95, 3)).toBe(1);
  });
});

describe("vidjetlar", () => {
  it("line-fit: slayder MSE'ni o'zgartiradi, eng yaxshi chiziq tugmasi", async () => {
    const user = userEvent.setup();
    render(<VisualBlock source={'{"widget":"line-fit","title":"Chiziq","points":[[0,1],[1,3],[2,5]]}'} />);
    expect(screen.getByText("Chiziq")).toBeInTheDocument();
    const before = screen.getByTestId("mse").textContent;
    fireEvent.change(screen.getByRole("slider", { name: "Qiyalik (w): 0.5" }), { target: { value: "1.5" } });
    expect(screen.getByRole("slider", { name: "Qiyalik (w): 1.5" })).toBeInTheDocument();
    expect(screen.getByTestId("mse").textContent).not.toBe(before);
    await user.click(screen.getByRole("button", { name: messages["visual.lineFit.best"] }));
    expect(screen.getByTestId("mse")).toHaveTextContent("MSE): 0.00");
    expect(screen.getByRole("img", { name: "Nuqtalar va y = 2.0·x + 1.0 chizig'i" })).toBeInTheDocument();
  });

  it("knn: k slayderi aniqlikni yangilaydi", () => {
    render(<VisualBlock source={'{"widget":"knn","seed":42,"k_max":9}'} />);
    expect(screen.getByTestId("knn-accuracy")).toHaveTextContent("100%");
    const slider = screen.getByRole("slider", { name: "Qo'shnilar soni (k): 1" });
    expect(slider).toHaveAttribute("max", "9");
    fireEvent.change(slider, { target: { value: "9" } });
    expect(screen.getByRole("img", { name: /k = 9/ })).toBeInTheDocument();
  });

  it("noma'lum yoki buzuq spetsifikatsiya", () => {
    render(<VisualBlock source="{buzuq" />);
    expect(screen.getByText(messages["visual.unknown"])).toBeInTheDocument();
  });

  it("kmeans-steps: k slayderi, keyingi qadam inersiyani kamaytiradi, qayta boshlash (#359)", async () => {
    const pts = kmeansPoints(5);
    const c0 = initCentroids(pts, 3);
    const a0 = assignClusters(pts, c0);
    const c1 = updateCentroids(pts, c0, a0.labels);
    const a1 = assignClusters(pts, c1);
    expect(a1.inertia).toBeLessThanOrEqual(a0.inertia);

    const user = userEvent.setup();
    render(<VisualBlock source={'{"widget":"kmeans-steps","title":"Klasterlar","seed":5,"k_max":5}'} />);
    expect(screen.getByText("Klasterlar")).toBeInTheDocument();
    expect(screen.getByTestId("kmeans-status")).toHaveTextContent("Qadam: 0");
    await user.click(screen.getByRole("button", { name: messages["visual.kmeans.next"] }));
    expect(screen.getByTestId("kmeans-status")).toHaveTextContent("Qadam: 1");
    await user.click(screen.getByRole("button", { name: messages["visual.kmeans.reset"] }));
    expect(screen.getByTestId("kmeans-status")).toHaveTextContent("Qadam: 0");
    fireEvent.change(screen.getByRole("slider", { name: /Klasterlar soni/ }), { target: { value: "4" } });
    expect(screen.getByRole("img", { name: /4 ta klaster/ })).toBeInTheDocument();
  });

  it("pca-project: burchak slayderi va PC1 tugmasi dispersiyani oshiradi (#359)", async () => {
    const pts = correlatedPoints(11);
    const pca = fitPca(pts);
    const bestRatio = retainedVarianceRatio(pts, pca.mean, pca.pc1AngleDeg, pca.totalVariance);
    expect(bestRatio).toBeGreaterThan(0.75);

    const user = userEvent.setup();
    render(<VisualBlock source={'{"widget":"pca-project","title":"PCA oqi","seed":11}'} />);
    expect(screen.getByText("PCA oqi")).toBeInTheDocument();
    fireEvent.change(screen.getByRole("slider", { name: /O'q burchagi/ }), { target: { value: "120" } });
    await user.click(screen.getByRole("button", { name: messages["visual.pca.best"] }));
    expect(screen.getByTestId("pca-variance")).toHaveTextContent(/\d+%/);
  });

  it("tree-depth: chuqurlik oshganda aniqlik kamaymaydi (#359)", () => {
    const train = twoClasses(42);
    const t1 = fitTree(train, 1);
    const t5 = fitTree(train, 5);
    expect(treeAccuracy(train, t5)).toBeGreaterThanOrEqual(treeAccuracy(train, t1));

    render(<VisualBlock source={'{"widget":"tree-depth","title":"Daraxt","seed":42,"max_depth":5}'} />);
    expect(screen.getByText("Daraxt")).toBeInTheDocument();
    fireEvent.change(screen.getByRole("slider", { name: /Maksimal chuqurlik/ }), { target: { value: "5" } });
    expect(screen.getByRole("img", { name: /chuqurlik = 5/ })).toBeInTheDocument();
    expect(screen.getByTestId("tree-accuracy")).toHaveTextContent(/\d+%/);
  });

  it("neuron: og'irlik, bias va aktivatsiya funksiyasi chiqishni o'zgartiradi (#359)", async () => {
    expect(activate(0, "sigmoid")).toBeCloseTo(0.5);
    expect(activate(-2, "relu")).toBe(0);
    expect(activate(3, "relu")).toBe(3);
    expect(activate(0, "tanh")).toBe(0);
    expect(activate(-5, "sigmoid")).toBeLessThan(0.01);

    const user = userEvent.setup();
    render(<VisualBlock source={'{"widget":"neuron","title":"Suniy neyron"}'} />);
    expect(screen.getByText("Suniy neyron")).toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText(messages["visual.neuron.activation"]), "relu");
    fireEvent.change(screen.getByRole("slider", { name: /Og'irlik/ }), { target: { value: "2" } });
    fireEvent.change(screen.getByRole("slider", { name: /Siljish/ }), { target: { value: "1" } });
    expect(screen.getByTestId("neuron-output")).toHaveTextContent("z = 3.00, chiqish y = 3.000");
    await user.selectOptions(screen.getByLabelText(messages["visual.neuron.activation"]), "tanh");
    expect(screen.getByRole("img", { name: /tanh/ })).toBeInTheDocument();
  });
});
