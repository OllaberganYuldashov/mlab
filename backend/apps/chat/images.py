"""Chat rasmlarini tekshirish va qayta kodlash (COM-04, #367).

SVG, gif, katta o'lcham (> 2 MB, > 4096 px yoki > 8,3 MP) va buzilgan fayllar rad etiladi.
#494: o'lcham sarlavhadan `load()` dan OLDIN tekshiriladi — Pillow'ning process-global
`Image.MAX_IMAGE_PIXELS` i so'rovda o'zgartirilmaydi (parallel yuklashlarda poyga bo'lardi).
Maydon chegarasi 4K skrinshot (3840x2160): RGBA dekod ~33 MB (avval 4096x4096 — 64 MB).
Har qabul qilingan PNG/JPEG/WebP Pillow bilan yangidan kodlanadi - EXIF, izoh va
zararli qo'shimcha chunklar olib tashlanadi.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

from apps.chat.models import MAX_CHAT_IMAGE_BYTES, ChatImageType

MAX_IMAGE_DIM = 4096
MAX_IMAGE_PIXELS = 3840 * 2160  # #494: 4K skrinshot (~8,3 MP)
_FORMAT_MAP: dict[str, tuple[str, str]] = {
    "PNG": ("PNG", str(ChatImageType.PNG)),
    "JPEG": ("JPEG", str(ChatImageType.JPEG)),
    "WEBP": ("WEBP", str(ChatImageType.WEBP)),
}


class InvalidChatImage(ValueError):
    """Yaroqsiz yoki taqiqlangan rasm fayli."""


@dataclass(frozen=True)
class ProcessedImage:
    content_type: str
    sha256: str
    size: int
    width: int
    height: int
    data: bytes


def process_chat_image(uploaded: Any) -> ProcessedImage:
    """Yuklangan rasmni tekshiradi va metadatasiz qayta kodlaydi."""
    raw_size = getattr(uploaded, "size", None)
    if isinstance(raw_size, int) and raw_size > MAX_CHAT_IMAGE_BYTES:
        raise InvalidChatImage("Rasm hajmi 2 MB dan oshmasligi kerak.")
    raw = uploaded.read(MAX_CHAT_IMAGE_BYTES + 1)
    if not isinstance(raw, (bytes, bytearray)) or not raw:
        raise InvalidChatImage("Bo'sh rasm fayli qabul qilinmaydi.")
    if len(raw) > MAX_CHAT_IMAGE_BYTES:
        raise InvalidChatImage("Rasm hajmi 2 MB dan oshmasligi kerak.")

    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = (img.format or "").upper()
            if fmt not in _FORMAT_MAP:
                raise InvalidChatImage("Faqat PNG, JPEG yoki WebP rasm qabul qilinadi.")
            # O'lcham sarlavhadan ma'lum: piksellar xotiraga yuklanishidan OLDIN rad etiladi
            # (2 MB fayl ichidagi "dekompressiya bombasi" xotirani to'ldirmasin).
            if img.width > MAX_IMAGE_DIM or img.height > MAX_IMAGE_DIM:
                raise InvalidChatImage("Rasm o'lchami 4096x4096 pikseldan oshmasligi kerak.")
            if img.width * img.height > MAX_IMAGE_PIXELS:
                raise InvalidChatImage("Rasm 8,3 megapikseldan (3840x2160) oshmasligi kerak.")
            img.load()
            clean = ImageOps.exif_transpose(img)
            pil_fmt, mime = _FORMAT_MAP[fmt]
            if pil_fmt == "JPEG":
                clean = clean.convert("RGB")
            elif (pil_fmt == "PNG" and clean.mode not in ("RGB", "RGBA", "L", "LA")) or (
                pil_fmt == "WEBP" and clean.mode not in ("RGB", "RGBA")
            ):
                clean = clean.convert("RGBA")

            width, height = clean.size
            if width < 1 or height < 1 or width > MAX_IMAGE_DIM or height > MAX_IMAGE_DIM:
                raise InvalidChatImage("Rasm o'lchami 4096x4096 pikseldan oshmasligi kerak.")

            # Yangi rasm baytlardan yaratiladi - barcha EXIF/ICC/text chunklar olib tashlanadi.
            stripped = Image.frombytes(clean.mode, clean.size, clean.tobytes())
            out = io.BytesIO()
            save_kwargs: dict[str, Any] = {"optimize": True}
            if pil_fmt in ("JPEG", "WEBP"):
                save_kwargs["quality"] = 90
            stripped.save(out, format=pil_fmt, **save_kwargs)
            encoded = out.getvalue()
    except InvalidChatImage:
        raise
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidChatImage("Yaroqsiz yoki buzilgan rasm fayli.") from exc

    if not encoded or len(encoded) > MAX_CHAT_IMAGE_BYTES:
        raise InvalidChatImage("Qayta kodlangan rasm 2 MB chegarasidan oshdi.")
    return ProcessedImage(
        content_type=mime,
        sha256=hashlib.sha256(encoded).hexdigest(),
        size=len(encoded),
        width=width,
        height=height,
        data=encoded,
    )
