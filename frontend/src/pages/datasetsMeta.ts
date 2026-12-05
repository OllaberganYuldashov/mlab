/** DAT (#353): 4 ta kurs dataseti uchun vizual sxema, o'zbekcha ustun izohlari va haqiqiy head(5) jadvali. */
import type { MessageKey } from "../i18n";

export interface DatasetColumnDoc {
  name: string;
  desc: string;
}

export interface DatasetVisualMeta {
  image: string;
  altKey: MessageKey;
  columns: readonly DatasetColumnDoc[];
  previewColumns: readonly string[];
  previewRows: readonly (readonly string[])[];
}

export const DATASETS_META: Readonly<Record<string, DatasetVisualMeta>> = {
  iris: {
    image: "/datasets/iris.png",
    altKey: "datasets.alt.iris",
    columns: [
      { name: "sepal_length", desc: "Kosachabarg uzunligi (sm)" },
      { name: "sepal_width", desc: "Kosachabarg kengligi (sm)" },
      { name: "petal_length", desc: "Gulbarg uzunligi (sm)" },
      { name: "petal_width", desc: "Gulbarg kengligi (sm)" },
      { name: "species", desc: "Gul turi (setosa, versicolor, virginica)" },
    ],
    previewColumns: ["sepal_length", "sepal_width", "petal_length", "petal_width", "species"],
    previewRows: [
      ["5.1", "3.5", "1.4", "0.2", "setosa"],
      ["4.9", "3.0", "1.4", "0.2", "setosa"],
      ["4.7", "3.2", "1.3", "0.2", "setosa"],
      ["4.6", "3.1", "1.5", "0.2", "setosa"],
      ["5.0", "3.6", "1.4", "0.2", "setosa"],
    ],
  },
  wine: {
    image: "/datasets/wine.png",
    altKey: "datasets.alt.wine",
    columns: [
      { name: "alcohol, malic_acid, ash, alcalinity_of_ash", desc: "Spirt darajasi, olma kislotasi va kul tarkibi" },
      { name: "total_phenols, flavanoids, proanthocyanins", desc: "Fenol va flavonoid moddalari" },
      { name: "color_intensity, hue, od280_od315", desc: "Rang to'yinganligi, tus va optik zichlik" },
      { name: "magnesium, proline", desc: "Magniy va prolin aminokislotasi miqdori" },
      { name: "cultivar", desc: "Uzum navi (class_0, class_1, class_2)" },
    ],
    previewColumns: ["alcohol", "malic_acid", "magnesium", "flavanoids", "proline", "cultivar"],
    previewRows: [
      ["14.23", "1.71", "127", "3.06", "1065", "class_0"],
      ["13.2", "1.78", "100", "2.76", "1050", "class_0"],
      ["13.16", "2.36", "101", "3.24", "1185", "class_0"],
      ["14.37", "1.95", "113", "3.49", "1480", "class_0"],
      ["13.24", "2.59", "118", "2.69", "735", "class_0"],
    ],
  },
  breast_cancer: {
    image: "/datasets/breast_cancer.png",
    altKey: "datasets.alt.breast_cancer",
    columns: [
      { name: "mean_* (10 ta ustun)", desc: "Hujayra yadrosi o'lchovlarining o'rtacha qiymati (radius, tekstura, perimetr, yuza…)" },
      { name: "error_* (10 ta ustun)", desc: "Har bir o'lchovning standart xatoligi" },
      { name: "worst_* (10 ta ustun)", desc: "Eng katta 3 ta qiymatning o'rtachasi" },
      { name: "diagnosis", desc: "Tashxis: malignant (xavfli) yoki benign (xavfsiz)" },
    ],
    previewColumns: ["mean_radius", "mean_texture", "mean_perimeter", "mean_area", "worst_radius", "diagnosis"],
    previewRows: [
      ["17.99", "10.38", "122.8", "1001", "25.38", "malignant"],
      ["20.57", "17.77", "132.9", "1326", "24.99", "malignant"],
      ["19.69", "21.25", "130", "1203", "23.57", "malignant"],
      ["11.42", "20.38", "77.58", "386.1", "14.91", "malignant"],
      ["20.29", "14.34", "135.1", "1297", "22.54", "malignant"],
    ],
  },
  digits: {
    image: "/datasets/digits.png",
    altKey: "datasets.alt.digits",
    columns: [
      { name: "p0 .. p63", desc: "8×8 tasvirning 64 ta piksel yorqinligi (0 — oq, 16 — to'q qora), satr bo'yicha" },
      { name: "digit", desc: "Qo'lda yozilgan raqam sinfi (0 dan 9 gacha)" },
    ],
    previewColumns: ["p0", "p2", "p3", "p4", "p5", "…", "p60", "p61", "digit"],
    previewRows: [
      ["0", "5", "13", "9", "1", "…", "10", "0", "0"],
      ["0", "0", "12", "13", "5", "…", "16", "10", "1"],
      ["0", "0", "4", "15", "12", "…", "11", "16", "2"],
      ["0", "7", "15", "13", "1", "…", "13", "9", "3"],
      ["0", "0", "1", "11", "0", "…", "16", "4", "4"],
    ],
  },
};
