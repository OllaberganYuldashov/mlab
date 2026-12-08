"""Yuklangan rasmni tekshirish va metadatasiz qayta kodlash (AUTH-09 profil rasmi).

SVG, gif, chegaradan katta (bayt, > 4096 px yoki `max_pixels`) va buzilgan fayllar rad etiladi.
Har qabul qilingan PNG/JPEG/WebP Pillow bilan yangidan kodlanadi - EXIF (GPS, qurilma),
izoh va zararli qo'shimcha chunklar olib tashlanadi.
O'lcham sarlavhadan `load()` dan OLDIN tekshiriladi; Pillow'ning process-global
`Image.MAX_IMAGE_PIXELS` i so'rovda o'zgartirilmaydi (parallel yuklashlarda poyga bo'lardi, #494).
Chat rasmlari hozircha `apps/chat/images.py` da (#494 bilan parallel o'zgargan) — keyin birlashadi.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_IMAGE_DIM = 4096
DEFAULT_MAX_PIXELS = 12_000_000  # telefon kamerasi (4000x3000); RGB dekod ~36 MB
# Pillow formati -> (saqlash formati, MIME turi)
_FORMAT_MAP: dict[str, tuple[str, str]] = {
    "PNG": ("PNG", "image/png"),
    "JPEG": ("JPEG", "image/jpeg"),
    "WEBP": ("WEBP", "image/webp"),
}
IMAGE_MIME_TYPES = tuple(mime for _, mime in _FORMAT_MAP.values())


class InvalidImage(ValueError):
    """Yaroqsiz yoki taqiqlangan rasm fayli (xabar foydalanuvchiga ko'rsatiladi)."""


@dataclass(frozen=True)
class ProcessedImage:
    content_type: str
    sha256: str
    size: int
    width: int
    height: int
    data: bytes


def _mb(limit: int) -> str:
    return f"{limit / (1024 * 1024):g} MB"


def reencode_image(
    uploaded: Any,
    *,
    max_bytes: int,
    fit: int | None = None,
    max_pixels: int = DEFAULT_MAX_PIXELS,
) -> ProcessedImage:
    """Yuklangan rasmni tekshiradi va metadatasiz qayta kodlaydi.

    `fit` berilsa, rasm nisbati saqlangan holda `fit x fit` ichiga kichraytiriladi (avatar).
    """
    too_big = f"Rasm hajmi {_mb(max_bytes)} dan oshmasligi kerak."
    raw_size = getattr(uploaded, "size", None)
    if isinstance(raw_size, int) and raw_size > max_bytes:
        raise InvalidImage(too_big)
    raw = uploaded.read(max_bytes + 1)
    if not isinstance(raw, (bytes, bytearray)) or not raw:
        raise InvalidImage("Bo'sh rasm fayli qabul qilinmaydi.")
    if len(raw) > max_bytes:
        raise InvalidImage(too_big)

    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = (img.format or "").upper()
            if fmt not in _FORMAT_MAP:
                raise InvalidImage("Faqat PNG, JPEG yoki WebP rasm qabul qilinadi.")
            # O'lcham sarlavhadan ma'lum: piksellar xotiraga yuklanishidan OLDIN rad etiladi
            # (kichik fayl ichidagi "dekompressiya bombasi" xotirani to'ldirmasin).
            if img.width > MAX_IMAGE_DIM or img.height > MAX_IMAGE_DIM:
                raise InvalidImage("Rasm o'lchami 4096x4096 pikseldan oshmasligi kerak.")
            if img.width * img.height > max_pixels:
                raise InvalidImage(
                    f"Rasm {max_pixels / 1_000_000:g} megapikseldan oshmasligi kerak."
                )
            if fit is not None and fmt == "JPEG":
                # JPEG dekodlashda kichraytiriladi (1/2..1/8): to'liq nusxa xotiraga tushmaydi.
                img.draft("RGB", (fit, fit))
            img.load()
            if fit is not None:
                # Kichraytirish transpose/convert'dan OLDIN: keyingi nusxalar ham kichik.
                img.thumbnail((fit, fit), Image.Resampling.LANCZOS)
            clean = ImageOps.exif_transpose(img)
            pil_fmt, mime = _FORMAT_MAP[fmt]
            if pil_fmt == "JPEG":
                clean = clean.convert("RGB")
            elif (pil_fmt == "PNG" and clean.mode not in ("RGB", "RGBA", "L", "LA")) or (
                pil_fmt == "WEBP" and clean.mode not in ("RGB", "RGBA")
            ):
                clean = clean.convert("RGBA")
            if fit is not None:
                # exif_transpose 90° burishi mumkin — chegara baribir `fit x fit`.
                clean.thumbnail((fit, fit), Image.Resampling.LANCZOS)

            width, height = clean.size
            if width < 1 or height < 1 or width > MAX_IMAGE_DIM or height > MAX_IMAGE_DIM:
                raise InvalidImage("Rasm o'lchami 4096x4096 pikseldan oshmasligi kerak.")

            # Yangi rasm baytlardan yaratiladi - barcha EXIF/ICC/text chunklar olib tashlanadi.
            stripped = Image.frombytes(clean.mode, clean.size, clean.tobytes())
            out = io.BytesIO()
            save_kwargs: dict[str, Any] = {"optimize": True}
            if pil_fmt in ("JPEG", "WEBP"):
                save_kwargs["quality"] = 90
            stripped.save(out, format=pil_fmt, **save_kwargs)
            encoded = out.getvalue()
    except InvalidImage:
        raise
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidImage("Yaroqsiz yoki buzilgan rasm fayli.") from exc

    if not encoded or len(encoded) > max_bytes:
        raise InvalidImage(f"Qayta kodlangan rasm {_mb(max_bytes)} chegarasidan oshdi.")
    return ProcessedImage(
        content_type=mime,
        sha256=hashlib.sha256(encoded).hexdigest(),
        size=len(encoded),
        width=width,
        height=height,
        data=encoded,
    )
