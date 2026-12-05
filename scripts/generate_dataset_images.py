"""DAT (#353): datasetlar uchun vizual sxema rasmlarini generatsiya qiladi (PNG <= 500 KB).

Ishga tushirish: `cd backend && uv run python ../scripts/generate_dataset_images.py`
Chiqish: `frontend/public/datasets/{iris,digits,wine,breast_cancer}.png`.
"""

from __future__ import annotations

import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATASETS_DIR = ROOT / "content" / "datasets"
OUT_DIR = ROOT / "frontend" / "public" / "datasets"

BG = "#ffffff"
SURFACE = "#f7f5f0"
PRIMARY = "#1d4e89"
ACCENT = "#8a5a00"
OK = "#1e6b3a"
BAD = "#a61b1b"
TEXT = "#1f2933"
MUTED = "#52606d"
LINE = "#d9d4c7"


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def generate_iris() -> None:
    img = Image.new("RGB", (680, 300), BG)
    draw = ImageDraw.Draw(img)
    title_f, label_f, small_f = _font(18, True), _font(14, True), _font(12)

    draw.text((24, 18), "Iris gulining o'lchov belgilari (sm)", fill=TEXT, font=title_f)

    # Chap: Kosachabarg (Sepal)
    draw.rounded_rectangle((24, 58, 326, 276), radius=10, fill=SURFACE, outline=LINE, width=2)
    draw.text((40, 70), "Kosachabarg (Sepal)", fill=PRIMARY, font=label_f)
    draw.ellipse((95, 110, 255, 220), fill="#dbeafe", outline=PRIMARY, width=3)
    # Uzunlik o'qi
    draw.line((95, 240, 255, 240), fill=PRIMARY, width=2)
    draw.line((95, 234, 95, 246), fill=PRIMARY, width=2)
    draw.line((255, 234, 255, 246), fill=PRIMARY, width=2)
    draw.text((112, 246), "sepal_length (uzunlik)", fill=TEXT, font=small_f)
    # Kenglik o'qi
    draw.line((272, 110, 272, 220), fill=ACCENT, width=2)
    draw.line((266, 110, 278, 110), fill=ACCENT, width=2)
    draw.line((266, 220, 278, 220), fill=ACCENT, width=2)
    draw.text((186, 94), "sepal_width", fill=ACCENT, font=small_f)

    # O'ng: Gulbarg (Petal)
    draw.rounded_rectangle((354, 58, 656, 276), radius=10, fill=SURFACE, outline=LINE, width=2)
    draw.text((370, 70), "Gulbarg (Petal)", fill=OK, font=label_f)
    draw.ellipse((440, 125, 570, 205), fill="#dcfce7", outline=OK, width=3)
    # Uzunlik o'qi
    draw.line((440, 240, 570, 240), fill=OK, width=2)
    draw.line((440, 234, 440, 246), fill=OK, width=2)
    draw.line((570, 234, 570, 246), fill=OK, width=2)
    draw.text((442, 246), "petal_length (uzunlik)", fill=TEXT, font=small_f)
    # Kenglik o'qi
    draw.line((588, 125, 588, 205), fill=ACCENT, width=2)
    draw.line((582, 125, 594, 125), fill=ACCENT, width=2)
    draw.line((582, 205, 594, 205), fill=ACCENT, width=2)
    draw.text((520, 104), "petal_width", fill=ACCENT, font=small_f)

    img.save(OUT_DIR / "iris.png", optimize=True)


def generate_digits() -> None:
    samples: dict[int, list[int]] = {}
    with (DATASETS_DIR / "digits.csv").open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            d = int(row["digit"])
            if d not in samples:
                samples[d] = [int(float(row[f"p{i}"])) for i in range(64)]
            if len(samples) == 10:
                break

    img = Image.new("RGB", (680, 260), BG)
    draw = ImageDraw.Draw(img)
    title_f, label_f = _font(18, True), _font(13, True)
    draw.text(
        (24, 16), "Qo'lda yozilgan raqamlar (0-9, har biri 8x8 piksel)", fill=TEXT, font=title_f
    )

    cell = 9  # 8 * 9 = 72 px
    pad_x, pad_y = 24, 54
    for d in range(10):
        col = d % 5
        row_idx = d // 5
        x0 = pad_x + col * 128
        y0 = pad_y + row_idx * 100
        draw.rounded_rectangle(
            (x0, y0, x0 + 112, y0 + 90), radius=6, fill=SURFACE, outline=LINE, width=1
        )
        draw.text((x0 + 8, y0 + 6), str(d), fill=PRIMARY, font=label_f)
        pixels = samples.get(d, [0] * 64)
        gx, gy = x0 + 28, y0 + 9
        for i, val in enumerate(pixels):
            r, c = divmod(i, 8)
            shade = max(0, min(255, 255 - int(val * 255 / 16)))
            draw.rectangle(
                (gx + c * cell, gy + r * cell, gx + (c + 1) * cell - 1, gy + (r + 1) * cell - 1),
                fill=(shade, shade, shade),
            )
        draw.rectangle((gx, gy, gx + 8 * cell, gy + 8 * cell), outline=MUTED, width=1)

    img.save(OUT_DIR / "digits.png", optimize=True)


def generate_wine() -> None:
    img = Image.new("RGB", (680, 260), BG)
    draw = ImageDraw.Draw(img)
    title_f, label_f, small_f = _font(18, True), _font(14, True), _font(12)
    draw.text((24, 16), "Vino tarkibi: 13 ta kimyoviy belgi (3 guruh)", fill=TEXT, font=title_f)

    groups = [
        (
            "Spirt va kislotalar (4)",
            PRIMARY,
            "#e7f0fa",
            [
                "alcohol (spirt %)",
                "malic_acid (olma kisl.)",
                "ash (kul miqdori)",
                "alcalinity_of_ash",
            ],
        ),
        (
            "Fenollar va rang (6)",
            ACCENT,
            "#fef4dd",
            [
                "total_phenols",
                "flavanoids",
                "nonflavanoid_phenols",
                "proanthocyanins",
                "color_intensity, hue",
            ],
        ),
        (
            "Minerallar va maqsad (4)",
            OK,
            "#e6f4ea",
            [
                "magnesium (Mg)",
                "od280_od315 (optik)",
                "proline (aminokislota)",
                "cultivar -> 3 nav",
            ],
        ),
    ]
    for i, (heading, color, fill, items) in enumerate(groups):
        x0 = 24 + i * 216
        draw.rounded_rectangle((x0, 56, x0 + 200, 240), radius=8, fill=fill, outline=color, width=2)
        draw.text((x0 + 12, 68), heading, fill=color, font=label_f)
        for j, line in enumerate(items):
            draw.text((x0 + 12, 100 + j * 24), f"- {line}", fill=TEXT, font=small_f)

    img.save(OUT_DIR / "wine.png", optimize=True)


def generate_breast_cancer() -> None:
    img = Image.new("RGB", (680, 270), BG)
    draw = ImageDraw.Draw(img)
    title_f, label_f, small_f = _font(18, True), _font(14, True), _font(12)
    draw.text(
        (24, 16),
        "Wisconsin diagnostik dataseti: 10 o'lchov x 3 statistika = 30 belgi",
        fill=TEXT,
        font=title_f,
    )

    # Chap: 10 o'lchov
    draw.rounded_rectangle((24, 56, 336, 250), radius=8, fill=SURFACE, outline=PRIMARY, width=2)
    draw.text((38, 68), "10 ta hujayra yadrosi o'lchovi", fill=PRIMARY, font=label_f)
    left = [
        "radius (radius)",
        "texture (tekstura)",
        "perimeter (perimetr)",
        "area (yuza)",
        "smoothness (tekislik)",
    ]
    right = ["compactness", "concavity", "concave_points", "symmetry", "fractal_dimension"]
    for i, item in enumerate(left):
        draw.text((38, 100 + i * 26), f"- {item}", fill=TEXT, font=small_f)
    for i, item in enumerate(right):
        draw.text((190, 100 + i * 26), f"- {item}", fill=TEXT, font=small_f)

    # O'ng: 3 statistika + maqsad
    draw.rounded_rectangle((360, 56, 656, 174), radius=8, fill="#e7f0fa", outline=PRIMARY, width=2)
    draw.text((374, 68), "Har biri uchun 3 ta qiymat", fill=PRIMARY, font=label_f)
    draw.text((374, 98), "1. mean_*   — o'rtacha qiymat", fill=TEXT, font=small_f)
    draw.text((374, 122), "2. error_*  — standart xato", fill=TEXT, font=small_f)
    draw.text((374, 146), "3. worst_*  — eng katta 3 ta o'rtachasi", fill=TEXT, font=small_f)

    draw.rounded_rectangle((360, 188, 656, 250), radius=8, fill="#fdecec", outline=BAD, width=2)
    draw.text((374, 198), "Maqsad ustuni: diagnosis", fill=BAD, font=label_f)
    draw.text((374, 224), "malignant (xavfli) | benign (xavfsiz)", fill=TEXT, font=small_f)

    img.save(OUT_DIR / "breast_cancer.png", optimize=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generate_iris()
    generate_digits()
    generate_wine()
    generate_breast_cancer()
    for path in sorted(OUT_DIR.glob("*.png")):
        size_kb = path.stat().st_size / 1024
        print(f"{path.name}: {size_kb:.1f} KB")


if __name__ == "__main__":
    main()
