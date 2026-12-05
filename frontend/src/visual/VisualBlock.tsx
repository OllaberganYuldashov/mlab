import { t } from "../i18n";
import KMeansSteps from "./KMeansSteps";
import Knn from "./Knn";
import LineFit from "./LineFit";
import Neuron from "./Neuron";
import PcaProject from "./PcaProject";
import TreeDepth from "./TreeDepth";
import type { Point } from "./math";

interface Spec {
  widget: string;
  title?: string;
  points?: Point[];
  seed?: number;
  k_max?: number;
  max_depth?: number;
}

function parse(source: string): Spec | null {
  try {
    return JSON.parse(source) as Spec;
  } catch {
    return null;
  }
}

/** CNT-03: ```visual bloki (backend importda tekshirib JSON qilgan) → mos vidjet. */
export default function VisualBlock({ source }: { source: string }) {
  const spec = parse(source);
  if (spec?.widget === "line-fit") return <LineFit points={spec.points} title={spec.title} />;
  if (spec?.widget === "knn") return <Knn seed={spec.seed} kMax={spec.k_max} title={spec.title} />;
  if (spec?.widget === "kmeans-steps")
    return <KMeansSteps seed={spec.seed} kMax={spec.k_max} title={spec.title} />;
  if (spec?.widget === "pca-project")
    return <PcaProject seed={spec.seed} title={spec.title} />;
  if (spec?.widget === "tree-depth")
    return <TreeDepth seed={spec.seed} maxDepth={spec.max_depth} title={spec.title} />;
  if (spec?.widget === "neuron") return <Neuron title={spec.title} />;
  return <p className="muted">{t("visual.unknown")}</p>;
}
