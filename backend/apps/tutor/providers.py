"""AI provayder qatlami (AI-07, AI-04; I4-12, ADR-0001).

AI faqat shu interfeys orqali chaqiriladi — pullik modelga o'tish (R4) faqat yangi implementatsiya:
- `GeminiProvider` — prod: Gemini REST API (`generateContent`), standart kutubxona `urllib` bilan
  (yangi bog'liqlik yo'q). Kalit faqat `x-goog-api-key` sarlavhasida — URL va loglarga tushmaydi.
- `FakeProvider` — testlar va bulut sessiyasi: tarmoqqa chiqmaydi, so'rovni `calls` ga yozadi.

Xatolar (error-handling-as-design): har muvaffaqiyatsizlik — `AiUnavailable(reason)`; `reason` faqat
log va metrika uchun, talabaga umumiy xabar ko'rsatiladi. Qayta urinish (retry-amplification):
faqat vaqtinchalik xatoda (5xx, timeout, tarmoq), **ko'pi bilan 1 marta**, jitter bilan. 429 (kvota)
va 4xx qayta urinilmaydi — ular yukni oshiradi yoki foydasiz. Mijoz (brauzer) qayta urinmaydi.
"""

from __future__ import annotations

import http.client
import json
import random
import re
import time
import urllib.error
import urllib.request
from collections import deque
from dataclasses import dataclass
from typing import Protocol

from django.conf import settings

from apps.tutor import prompts

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
REQUEST_TIMEOUT = 20.0  # s, bitta urinish
TOTAL_TIMEOUT = 20.0  # s, umumiy kutish byudjeti (AI-07, #448)
MIN_ATTEMPT_TIMEOUT = 1.0  # s, qayta urinish uchun eng kam qoldiq
MAX_ATTEMPTS = 2  # 1 asosiy + 1 qayta urinish
RETRY_MIN_DELAY = 0.5  # s, jitter quyi chegarasi
RETRY_MAX_DELAY = 1.5  # s, jitter yuqori chegarasi
MAX_RESPONSE = 256_000  # bayt
MAX_OUTPUT_TOKENS = 1024
FAKE_HISTORY = 100
_MODEL = re.compile(r"^[A-Za-z0-9._-]+$")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """3xx ga ergashilmaydi: urllib sarlavhalarni (kalit bilan) yangi manzilga ham yuboradi."""

    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)
_TRANSIENT_HTTP = frozenset({500, 502, 503, 504})


# #552 (S-10): kvota faqat vaqtinchalik xatoda qaytadi — timeout, 5xx va tarmoq (urinishlar
# tugagach `unavailable`). `bad_response` (masalan, xavfsizlik filtri), 4xx `upstream` va
# `rate_limited` da so'rov sarflangan sanaladi: rad etiladigan so'rovlar limitdan
# tashqari bo'lmasin.
REFUNDABLE_REASONS = frozenset({"timeout", "unavailable"})


class AiUnavailable(RuntimeError):
    """AI javob bera olmadi.

    `reason`: timeout | unavailable (5xx, tarmoq) | rate_limited | upstream (4xx) | bad_response.
    """

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason

    @property
    def refundable(self) -> bool:
        """Talaba kvotasi qaytariladimi (#552)."""
        return self.reason in REFUNDABLE_REASONS


@dataclass(frozen=True)
class TutorPrompt:
    """Provayderga yuboriladigan hamma narsa (AI-04): shaxsiy ma'lumot maydoni yo'q.

    `question`, `code`, `check` va `history` — talaba matni: faqat `user_text` dagi ajratgichli
    teg ichida ketadi (AI-10), `system` ga qo'shilmaydi.
    """

    system: str
    question: str
    code: str
    topic: str
    check: str = ""  # oxirgi "Tekshir" natijasi (test nomlari va xabarlar)
    history: tuple[tuple[str, str], ...] = ()  # (savol, javob), eskisidan yangisiga
    nonce: str = ""


class Provider(Protocol):
    def answer(self, prompt: TutorPrompt, budget: float = ...) -> str:
        """JSON matni (`prompts.RESPONSE_SCHEMA`), uni `guard` tahlil qiladi.

        `budget` — barcha urinishlar uchun umumiy vaqt, s."""


def user_text(prompt: TutorPrompt) -> str:
    past = "\n\n".join(f"Talaba: {q}\nUstoz: {a}" for q, a in prompt.history)
    block = prompts.student_block(
        prompt.nonce,
        [
            ("Oldingi suhbat", past),
            ("Kod", prompt.code),
            ("Oxirgi tekshiruv natijasi", prompt.check),
            ("Savol", prompt.question),
        ],
    )
    return f"Mavzu: {prompt.topic}\n\n{block}"


def _parse(body: bytes) -> str:
    try:
        data = json.loads(body)
        parts = data["candidates"][0]["content"]["parts"]
        text = "".join(p["text"] for p in parts if isinstance(p, dict) and "text" in p)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        # Bo'sh `candidates` — xavfsizlik filtri bloklagan (`promptFeedback.blockReason`).
        raise AiUnavailable("bad_response") from exc
    if not isinstance(text, str) or not text.strip():
        raise AiUnavailable("bad_response")
    return text.strip()


class GeminiProvider:
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key.strip():
            raise ValueError("GEMINI_API_KEY sozlanmagan")
        if not _MODEL.fullmatch(model):
            raise ValueError("GEMINI_MODEL noto'g'ri")
        self._key = api_key.strip()
        self.url = GEMINI_URL.format(model=model)

    def _request(self, prompt: TutorPrompt) -> urllib.request.Request:
        payload = {
            "systemInstruction": {"parts": [{"text": prompt.system}]},
            "contents": [{"role": "user", "parts": [{"text": user_text(prompt)}]}],
            "generationConfig": {
                "maxOutputTokens": MAX_OUTPUT_TOKENS,
                "temperature": 0.4,
                "responseMimeType": "application/json",
                "responseSchema": prompts.RESPONSE_SCHEMA,
            },
        }
        return urllib.request.Request(  # noqa: S310 — URL o'zgarmas https
            self.url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json", "x-goog-api-key": self._key},
            method="POST",
        )

    def _once(self, prompt: TutorPrompt, timeout: float = REQUEST_TIMEOUT) -> bytes:
        try:
            with _OPENER.open(self._request(prompt), timeout=timeout) as response:
                body: bytes = response.read(MAX_RESPONSE + 1)
        except urllib.error.HTTPError as exc:
            exc.close()
            if exc.code == 429:
                raise AiUnavailable("rate_limited") from None
            reason = "retry" if exc.code in _TRANSIENT_HTTP else "upstream"
            raise AiUnavailable(reason) from None
        except (TimeoutError, urllib.error.URLError, OSError, http.client.HTTPException):
            # `from None`: tarmoq xatosi matni loglarga tushmasin (kalit yoki URL bo'lishi mumkin).
            raise AiUnavailable("retry") from None
        if len(body) > MAX_RESPONSE:
            raise AiUnavailable("bad_response")
        return body

    def answer(self, prompt: TutorPrompt, budget: float = TOTAL_TIMEOUT) -> str:
        deadline = time.monotonic() + budget
        for attempt in range(1, MAX_ATTEMPTS + 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AiUnavailable("timeout")
            try:
                return _parse(self._once(prompt, timeout=min(REQUEST_TIMEOUT, remaining)))
            except AiUnavailable as exc:
                if exc.reason != "retry":
                    raise
                if attempt == MAX_ATTEMPTS:
                    raise AiUnavailable("unavailable") from None
                left = deadline - time.monotonic()
                if left <= MIN_ATTEMPT_TIMEOUT:
                    raise AiUnavailable("unavailable") from None
                delay = min(
                    random.uniform(RETRY_MIN_DELAY, RETRY_MAX_DELAY),  # noqa: S311 - jitter
                    left - MIN_ATTEMPT_TIMEOUT,
                )
                if delay > 0:
                    time.sleep(delay)
        raise AssertionError("unreachable")  # pragma: no cover


class Raw(str):
    """`FakeProvider` uchun: model aynan shu matnni qaytaradi (buzuq JSON, boshqa daraja)."""


def model_reply(reply: str, level: int = 1, code: str = "", next_question: str = "") -> Raw:
    """Sxemaga mos model javobi."""
    body = {"reply": reply, "level_used": level, "code": code, "next_question": next_question}
    return Raw(json.dumps(body, ensure_ascii=False))


class FakeProvider:
    """Testlar uchun: `responses` navbatidan oladi (Exception — ko'tariladi).

    Oddiy `str` — qoidaga amal qilgan modelning `reply` matni, `Raw` — modelning to'liq javobi.
    """

    def __init__(self) -> None:
        self.responses: deque[str | Exception] = deque()
        self.calls: deque[TutorPrompt] = deque(maxlen=FAKE_HISTORY)

    def answer(self, prompt: TutorPrompt, budget: float = TOTAL_TIMEOUT) -> str:
        self.calls.append(prompt)
        if self.responses:
            item = self.responses.popleft()
            if isinstance(item, Exception):
                raise item
            return item if isinstance(item, Raw) else model_reply(item)
        return model_reply("Soxta javob: savolni qadamlarga bo'lib ko'r.")


fake = FakeProvider()


def get_provider() -> Provider:
    if settings.AI_PROVIDER == "fake":
        return fake
    return GeminiProvider(str(settings.GEMINI_API_KEY), str(settings.GEMINI_MODEL))
