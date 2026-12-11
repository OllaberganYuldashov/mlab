"""LAB-05, GRD-03, COM-01, NFR-07 (#561): 500 xatolar — parallel tasdiqlash, NUL va surrogatlar.

- Bir talabaga birinchi ball tasdiqlash parallel kelsa ham bitta `FinalGrade` va 500 yo'q.
- Notebook (`LabWork`, `DatasetLabWork`) va chat matnida NUL (`\\x00`) yoki juftsiz surrogat →
  400 `invalid_text` (PostgreSQL saqlay olmaydi — avval `DataError`/`UnicodeEncodeError` → 500).
"""

from __future__ import annotations

import contextlib
import json
import threading
from collections.abc import Iterator
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection
from rest_framework.test import APIClient

from apps.grading import final
from apps.grading.models import FinalGrade
from apps.labs.models import DatasetLabWork, LabWork
from config.text import INVALID_TEXT_CODE, has_invalid_chars
from tests.grading.test_grd_01_final_score import _assignment, _done
from tests.labs.test_lab_04_dataset_lab import _dataset
from tests.labs.test_lab_04_dataset_lab import _url as _dataset_url
from tests.labs.test_lab_05_autosave import URL, _approved, _client, _notebook, _put

BAD_TEXTS = ("print(1)\x00", "x = '\ud800'", "\udfff")


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def test_lab_05_561_invalid_chars_detector() -> None:
    for bad in BAD_TEXTS:
        assert has_invalid_chars(bad)
    # Juftlangan surrogat (emoji), o'zbekcha harflar va \t, \n — ruxsat.
    assert not has_invalid_chars("Salom 😀 oʻzbek\tmatn\n")
    assert not has_invalid_chars("")


def _send(client: APIClient, method: str, url: str, payload: dict[str, Any]) -> Any:
    """Brauzer kabi: `JSON.stringify` juftsiz surrogatni `\\ud800` escape qilib yuboradi."""
    body = json.dumps(payload)  # ensure_ascii=True — har qanday belgi ASCII escape
    return getattr(client, method)(url, body, content_type="application/json")


def _assert_invalid_text(res: Any, field: str) -> None:
    assert res.status_code == 400, res.content
    body = res.json()
    assert body["code"] == INVALID_TEXT_CODE
    assert body[field]


@pytest.mark.django_db
@pytest.mark.parametrize("bad", BAD_TEXTS)
def test_lab_05_561_lab_work_rejects_nul_and_lone_surrogate(bad: str) -> None:
    lab = _approved()
    client = _client(lab.student)
    _assert_invalid_text(
        _send(client, "put", URL, {"version": 0, "notebook": _notebook("a = 1", bad)}), "notebook"
    )
    assert not LabWork.objects.exists()
    # Toza matn bilan keyingi saqlash odatdagidek o'tadi (versiya o'zgarmagan).
    assert _put(client, 0, _notebook("a = 1")).status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("bad", BAD_TEXTS)
def test_lab_05_561_dataset_work_rejects_nul_and_lone_surrogate(bad: str) -> None:
    lab = _approved(open_window=False)
    _dataset(lab.section.course)
    client = _client(lab.student)
    payload = {"version": 0, "notebook": _notebook(bad)}
    _assert_invalid_text(_send(client, "put", _dataset_url(), payload), "notebook")
    assert not DatasetLabWork.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("bad", BAD_TEXTS)
def test_com_01_561_chat_rejects_nul_and_lone_surrogate(bad: str) -> None:
    lab = _approved()
    student = _client(lab.student)
    instructor = _client(lab.section.instructor)
    _assert_invalid_text(_send(student, "post", "/api/me/chat", {"text": bad}), "text")
    staff_url = f"/api/sections/{lab.section_id}/chat"
    _assert_invalid_text(_send(instructor, "post", staff_url, {"text": bad}), "text")
    _assert_invalid_text(_send(student, "post", "/api/labs/M01/comments", {"text": bad}), "text")
    assert student.post("/api/me/chat", {"text": "Salom 😀"}, format="json").status_code == 201


@pytest.mark.django_db
def test_com_03_561_announcement_rejects_nul() -> None:
    lab = _approved()
    url = f"/api/sections/{lab.section_id}/announcements"
    res = _client(lab.section.instructor).post(url, {"text": "E'lon\x00"}, format="json")
    assert res.status_code == 400  # DRF CharField'ning o'z validatori


@pytest.mark.django_db(transaction=True)
def test_grd_03_561_parallel_first_confirmation_has_no_500(monkeypatch: pytest.MonkeyPatch) -> None:
    lab = _approved()
    a1 = _assignment(lab.section.course, "A01")
    _done(lab.student, a1, "80.00")
    instructor = lab.section.instructor
    url = f"/api/sections/{lab.section_id}/students/{lab.student_id}/score"
    workers = 3

    # Poyga oynasini kengaytiramiz: hamma so'rov hisobni tugatib, FinalGrade'ni bir vaqtda qidiradi.
    # Qulf bo'lsa, birinchi so'rov to'siqda 1 s kutadi va to'siq buziladi — keyin navbat bilan.
    barrier = threading.Barrier(workers)
    real_compute = final.compute

    def compute(*args: Any, **kwargs: Any) -> final.FinalScore:
        result = real_compute(*args, **kwargs)
        if threading.current_thread() is not threading.main_thread():
            with contextlib.suppress(threading.BrokenBarrierError):
                barrier.wait(timeout=1)
        return result

    monkeypatch.setattr(final, "compute", compute)
    statuses: list[int] = []

    def confirm() -> None:
        try:
            statuses.append(_client(instructor).put(url, {}, format="json").status_code)
        finally:
            connection.close()

    threads = [threading.Thread(target=confirm) for _ in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert statuses == [200] * workers
    assert FinalGrade.objects.filter(student=lab.student).count() == 1
