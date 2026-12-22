"""AI-04, AI-07 (I4-12, #228): AI faqat server proksisi orqali.

`POST /api/labs/{code}/tutor` — talaba o'z guruhi kursidagi mavzu bo'yicha savol beradi. Provayderga
faqat savol, kod va mavzu konteksti boradi: FIO, Hemis ID va email yuborilmaydi (hatto talaba ularni
o'zi yozsa ham — tozalanadi). Kalit javobga tushmaydi. Testlarda provayder doim `fake`.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

import pytest
from django.core.cache import cache

from apps.tutor.providers import AiUnavailable, TutorPrompt, fake
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/tutor"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


def _prompt() -> TutorPrompt:
    assert len(fake.calls) == 1
    return fake.calls[0]


def _sent(prompt: TutorPrompt) -> str:
    return "\n".join((prompt.system, prompt.question, prompt.code, prompt.topic))


def test_ai_04_student_gets_answer_with_only_question_code_and_topic() -> None:
    lab = _approved()
    fake.responses.append("Gradientni o'zing hisoblab ko'r.")
    response = _client(lab.student).post(
        URL, {"question": "Gradient nima?", "code": "w = w - lr * g"}, format="json"
    )
    assert response.status_code == 200
    body = response.json()
    assert body.pop("next_heart_at") is not None
    assert body == {
        "answer": "Gradientni o'zing hisoblab ko'r.",
        "help_level": 3,  # mavzuda laboratoriya yo'q — rejim chegarasi (AI-10)
        "remaining": 29,
        "hearts": 9,
        "hearts_max": 10,
    }
    prompt = _prompt()
    assert prompt.question == "Gradient nima?"
    assert prompt.code == "w = w - lr * g"
    assert prompt.topic == "M01. T"
    sent = _sent(prompt)
    assert lab.student.full_name not in sent
    assert lab.student.hemis_id not in sent
    assert "o'zbek" in prompt.system.lower()


def test_ai_04_personal_data_typed_by_student_is_redacted() -> None:
    lab = _approved()
    student = lab.student
    student.full_name = "Qodirov Bekzod Anvar o'g'li"
    student.save(update_fields=["full_name"])
    surname = "Qodirov"
    question = (
        f"Men {student.full_name}, Hemis {student.hemis_id}, pochta ali.vali@mail.uz. "
        f"{surname.upper()} sifatida so'rayman: loss nima?"
    )
    code = f"# muallif: {student.full_name} ({student.hemis_id})\nloss = 0"
    response = _client(student).post(URL, {"question": question, "code": code}, format="json")
    assert response.status_code == 200
    sent = _sent(_prompt())
    words = set(re.findall(r"[\w']+", sent.lower()))
    assert not {"qodirov", "bekzod", "anvar"} & words
    assert student.hemis_id not in sent
    assert "ali.vali@mail.uz" not in sent
    assert "loss nima?" in sent
    assert "loss = 0" in sent


@pytest.mark.parametrize(
    "text",
    [
        "fayl: qodirov_bekzod.ipynb",  # pastki chiziq so'z chegarasi
        "Hemis: 1234 5678 9012",  # bo'sh joy bilan
        "Hemis: 1234-5678-9012",  # chiziqcha bilan
        "QODIROV",
    ],
)
def test_ai_04_redaction_variants(text: str) -> None:
    lab = _approved()
    student = lab.student
    student.full_name = "Qodirov Bekzod"
    student.hemis_id = "123456789012"
    student.save(update_fields=["full_name", "hemis_id"])
    response = _client(student).post(URL, {"question": text}, format="json")
    assert response.status_code == 200
    sent = _prompt().question.lower()
    assert "qodirov" not in sent
    assert "bekzod" not in sent
    assert "5678" not in sent


def test_ai_04_one_request_at_a_time_per_student() -> None:
    # security-reviewer (#228): bitta talaba parallel so'rovlar bilan worker'larni band qilmasin.
    lab = _approved()
    cache.add(f"ai-tutor-inflight:{lab.student_id}", 1, 60)
    response = _client(lab.student).post(URL, {"question": "Salom"}, format="json")
    assert response.status_code == 429
    assert response.json()["code"] == "ai_busy"
    assert not fake.calls


def test_ai_04_inflight_lock_released_after_error() -> None:
    lab = _approved()
    client = _client(lab.student)
    fake.responses.append(AiUnavailable("timeout"))
    assert client.post(URL, {"question": "a"}, format="json").status_code == 503
    assert client.post(URL, {"question": "b"}, format="json").status_code == 200


def test_ai_04_code_is_optional() -> None:
    lab = _approved()
    response = _client(lab.student).post(URL, {"question": "KNN nima?"}, format="json")
    assert response.status_code == 200
    assert _prompt().code == ""


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": "x" * 2001},
        {"question": "ok", "code": "x" * 20_001},
        {"question": None},
    ],
)
def test_ai_04_validation(payload: dict[str, object]) -> None:
    lab = _approved()
    response = _client(lab.student).post(URL, payload, format="json")
    assert response.status_code == 400
    assert not fake.calls


def test_ai_04_ai_disabled_for_section_is_403() -> None:
    lab = _approved()
    lab.section.ai_enabled = False
    lab.section.save(update_fields=["ai_enabled"])
    response = _client(lab.student).post(URL, {"question": "Salom"}, format="json")
    assert response.status_code == 403
    assert response.json()["code"] == "ai_disabled"
    assert not fake.calls


@pytest.mark.parametrize("reason", ["timeout", "rate_limited", "upstream", "bad_response"])
def test_ai_07_provider_failure_is_503_with_clear_message(reason: str) -> None:
    lab = _approved()
    fake.responses.append(AiUnavailable(reason))
    response = _client(lab.student).post(URL, {"question": "Salom"}, format="json")
    assert response.status_code == 503
    body = response.json()
    assert body["code"] == "ai_unavailable"
    assert body["detail"]  # o'zbekcha tushunarli xabar
    assert reason not in body["detail"]  # ichki sabab talabaga chiqmaydi


def test_ai_04_throttled_per_student(settings: object) -> None:
    lab = _approved()
    client = _client(lab.student)
    statuses = [
        client.post(URL, {"question": f"savol {i}"}, format="json").status_code for i in range(12)
    ]
    assert statuses.count(200) == 10
    assert statuses[-1] == 429


# --- Ruxsat va IDOR -------------------------------------------------------------------------


def test_ai_04_only_approved_student_of_course() -> None:
    lab = _approved()
    assert (
        _client(lab.section.instructor).post(URL, {"question": "x"}, format="json").status_code
        == 403
    )
    assert _client(make_instructor()).post(URL, {"question": "x"}, format="json").status_code == 403
    # Guruhga a'zo bo'lmagan talaba
    assert _client(make_user()).post(URL, {"question": "x"}, format="json").status_code == 403
    # Anonim
    from rest_framework.test import APIClient

    assert APIClient().post(URL, {"question": "x"}, format="json").status_code in (401, 403)
    # Noma'lum mavzu (yoki boshqa kurs mavzusi) — 404
    response = _client(lab.student).post("/api/labs/M99/tutor", {"question": "x"}, format="json")
    assert response.status_code == 404
    assert not fake.calls


def test_ai_04_get_not_allowed() -> None:
    lab = _approved()
    assert _client(lab.student).get(URL).status_code == 405
