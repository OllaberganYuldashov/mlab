"""AI-07, AI-04 (I4-12, #228): almashtiriladigan provayder qatlami.

Haqiqiy Gemini hech qachon chaqirilmaydi: `urllib.request.urlopen` soxta javob bilan almashtiriladi.
Tekshiriladi: kalit URL'da emas, sarlavhada; timeout; retry faqat vaqtinchalik xatoda va ko'pi bilan
bir marta; 429 qayta urinilmaydi (retry-amplification); xato xabarida kalit yo'q.
"""

from __future__ import annotations

import io
import json
import secrets
import urllib.error
from typing import Any

import pytest

from apps.tutor import providers
from apps.tutor.providers import (
    AiUnavailable,
    FakeProvider,
    GeminiProvider,
    TutorPrompt,
    get_provider,
)

# Har safar yangi soxta kalit: repoda kalitga o'xshash literal yo'q.
KEY = secrets.token_urlsafe(24)
PROMPT = TutorPrompt(
    system="Sen ustozsan.", question="Gradient nima?", code="x = 1", topic="M05. GD"
)


def _ok(text: str = "Javob") -> dict[str, Any]:
    return {"candidates": [{"content": {"parts": [{"text": text}], "role": "model"}}]}


class _Response(io.BytesIO):
    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class _Urlopen:
    """Navbatdagi natijalar: dict — JSON javob, bytes — xom javob, Exception — ko'tariladi."""

    def __init__(self, *results: Any) -> None:
        self.results = list(results)
        self.requests: list[Any] = []
        self.timeouts: list[float] = []

    def __call__(self, request: Any, timeout: float) -> _Response:
        self.requests.append(request)
        self.timeouts.append(timeout)
        item = self.results.pop(0)
        if isinstance(item, Exception):
            raise item
        body = item if isinstance(item, bytes) else json.dumps(item).encode()
        return _Response(body)


def _http(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://x", code, "err", {}, io.BytesIO(b"{}"))  # type: ignore[arg-type]


@pytest.fixture
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    slept: list[float] = []
    monkeypatch.setattr("apps.tutor.providers.time.sleep", slept.append)
    return slept


def _gemini(monkeypatch: pytest.MonkeyPatch, *results: Any) -> tuple[GeminiProvider, _Urlopen]:
    fake = _Urlopen(*results)
    monkeypatch.setattr(providers._OPENER, "open", fake)
    return GeminiProvider(api_key=KEY, model="gemini-2.5-flash"), fake


def test_ai_07_tests_use_fake_provider() -> None:
    assert isinstance(get_provider(), FakeProvider)


def test_ai_07_fake_provider_records_prompt_and_never_calls_network() -> None:
    fake = FakeProvider()
    assert fake.answer(PROMPT)
    assert list(fake.calls) == [PROMPT]
    fake.responses.append(AiUnavailable("timeout"))
    with pytest.raises(AiUnavailable):
        fake.answer(PROMPT)


def test_ai_04_gemini_request_shape_key_in_header_not_url(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]
) -> None:
    provider, fake = _gemini(monkeypatch, _ok("Gradient — qiyalik."))
    assert provider.answer(PROMPT) == "Gradient — qiyalik."
    request = fake.requests[0]
    assert request.full_url.endswith("/models/gemini-2.5-flash:generateContent")
    assert KEY not in request.full_url
    assert request.get_header("X-goog-api-key") == KEY
    body = json.loads(request.data)
    assert body["systemInstruction"]["parts"][0]["text"] == "Sen ustozsan."
    text = body["contents"][0]["parts"][0]["text"]
    assert "Gradient nima?" in text
    assert "x = 1" in text
    assert "M05. GD" in text
    assert 0 < fake.timeouts[0] <= providers.REQUEST_TIMEOUT
    assert no_sleep == []


@pytest.mark.parametrize("transient", [_http(503), _http(500), TimeoutError()])
def test_ai_07_transient_error_retried_once(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float], transient: Exception
) -> None:
    provider, fake = _gemini(monkeypatch, transient, _ok())
    assert provider.answer(PROMPT) == "Javob"
    assert len(fake.requests) == 2
    assert len(no_sleep) == 1
    assert 0 < no_sleep[0] <= providers.RETRY_MAX_DELAY


def test_ai_07_retry_is_bounded(monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]) -> None:
    provider, fake = _gemini(monkeypatch, _http(503), _http(503), _ok())
    with pytest.raises(AiUnavailable) as exc:
        provider.answer(PROMPT)
    assert exc.value.reason == "unavailable"  # #552: vaqtinchalik — kvota qaytadi
    assert exc.value.refundable
    assert len(fake.requests) == 2  # ko'pi bilan 1 qayta urinish


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (_http(429), "rate_limited"),  # kvota — qayta urinish yukni oshiradi
        (_http(400), "upstream"),
        (_http(403), "upstream"),  # kalit noto'g'ri — qayta urinish foydasiz
    ],
)
def test_ai_07_non_transient_error_not_retried(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float], error: Exception, reason: str
) -> None:
    provider, fake = _gemini(monkeypatch, error, _ok())
    with pytest.raises(AiUnavailable) as exc:
        provider.answer(PROMPT)
    assert exc.value.reason == reason
    assert len(fake.requests) == 1
    assert no_sleep == []
    assert KEY not in str(exc.value)


@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        json.dumps([1, 2]).encode(),
        json.dumps({"candidates": []}).encode(),
        json.dumps({"promptFeedback": {"blockReason": "SAFETY"}}).encode(),
        json.dumps({"candidates": [{"content": {"parts": [{"text": "   "}]}}]}).encode(),
        json.dumps({"candidates": [{"content": {"parts": "x"}}]}).encode(),
    ],
)
def test_ai_07_bad_or_empty_response_is_unavailable(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float], body: bytes
) -> None:
    provider, _ = _gemini(monkeypatch, body)
    with pytest.raises(AiUnavailable) as exc:
        provider.answer(PROMPT)
    assert exc.value.reason == "bad_response"


def test_ai_07_oversized_response_rejected(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]
) -> None:
    provider, _ = _gemini(monkeypatch, b"x" * (providers.MAX_RESPONSE + 10))
    with pytest.raises(AiUnavailable):
        provider.answer(PROMPT)


def test_ai_07_network_error_is_unavailable_without_key(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]
) -> None:
    provider, fake = _gemini(
        monkeypatch, urllib.error.URLError(f"boom {KEY}"), urllib.error.URLError("boom")
    )
    with pytest.raises(AiUnavailable) as exc:
        provider.answer(PROMPT)
    assert KEY not in str(exc.value)
    assert len(fake.requests) == 2


def test_ai_07_multiple_parts_are_joined(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]
) -> None:
    body = {"candidates": [{"content": {"parts": [{"text": "Bir. "}, {"text": "Ikki."}]}}]}
    provider, _ = _gemini(monkeypatch, body)
    assert provider.answer(PROMPT) == "Bir. Ikki."


def test_ai_07_gemini_requires_key() -> None:
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        GeminiProvider(api_key=" ", model="gemini-2.5-flash")


def test_ai_04_redirect_is_not_followed_key_not_forwarded(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]
) -> None:
    # security-reviewer (#228): urllib 3xx da sarlavhalarni (kalit bilan) yangi manzilga yuboradi.
    provider, fake = _gemini(monkeypatch, _http(302))
    with pytest.raises(AiUnavailable) as exc:
        provider.answer(PROMPT)
    assert exc.value.reason == "upstream"
    assert len(fake.requests) == 1


def test_ai_04_opener_has_no_redirect_handler() -> None:
    handlers = {type(h).__name__ for h in getattr(providers._OPENER, "handlers")}  # noqa: B009
    assert "HTTPRedirectHandler" not in handlers
    assert "_NoRedirect" in handlers


def test_ai_07_incomplete_read_is_transient(
    monkeypatch: pytest.MonkeyPatch, no_sleep: list[float]
) -> None:
    import http.client

    provider, fake = _gemini(monkeypatch, http.client.IncompleteRead(b""), _ok())
    assert provider.answer(PROMPT) == "Javob"
    assert len(fake.requests) == 2


@pytest.mark.parametrize("model", ["../x", "a/b", "m?key=1", "", "gemini 2"])
def test_ai_07_model_name_validated(model: str) -> None:
    with pytest.raises(ValueError, match="GEMINI_MODEL"):
        GeminiProvider(api_key=KEY, model=model)


def test_ai_07_fake_provider_keeps_bounded_history() -> None:
    fake = FakeProvider()
    for _ in range(providers.FAKE_HISTORY + 5):
        fake.answer(PROMPT)
    assert len(fake.calls) == providers.FAKE_HISTORY
