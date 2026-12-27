"""LAB-13 (#722): maslahat zinapoyasi — ochilish shartlari, API, nazorat rejimi, plitka, import."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from apps.courses.content import ContentError
from apps.grading import hints
from apps.grading.content import import_labs, load_labs
from apps.grading.models import (
    AssignmentStep,
    ExampleUnlock,
    HintUse,
    Submission,
    WorkKind,
)
from apps.monitoring import service as monitoring
from apps.sections.models import AccessWindow, Membership, WindowMode
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

HINTS = ["tushuncha-matni", "joy-matni", "psevdokod-matni"]
EXAMPLE = {"code": "namuna_kodi = 1", "explain": "namuna-izohi"}
URL = "/api/labs/M01/hints"
OPEN = "/api/labs/M01/steps/load/hints"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def lab(membership: Membership) -> Membership:
    AssignmentStep.objects.filter(key="load").update(hints=HINTS, example=EXAMPLE)
    return membership


def _open(lab: Membership, url: str = OPEN) -> Any:
    return _client(lab.student).post(url)


def _state(lab: Membership, key: str = "load", url: str = URL) -> dict[str, Any]:
    response = _client(lab.student).get(url)
    assert response.status_code == 200, response.content
    return next(s for s in response.json()["steps"] if s["key"] == key)


def _fail(lab: Membership, times: int = 1, step: str = "load") -> None:
    topic_id = AccessWindow.objects.get(section=lab.section).topic_id
    for _ in range(times):
        monitoring.record(lab.student_id, lab.section_id, topic_id, step=step, error="NameError")


def _rewind(delta: timedelta) -> None:
    for use in HintUse.objects.all():
        use.at -= delta
        use.save(update_fields=["at"])


# --- ochilish shartlari ----------------------------------------------------------------------


def test_lab_13_first_hint_opens_at_once_and_only_its_text_is_sent(lab: Membership) -> None:
    before = _state(lab)
    assert (before["total"], before["opened"], before["has_example"]) == (3, [], True)
    assert before["next"] == {
        "level": 1,
        "available": True,
        "available_at": None,
        "errors_left": 0,
    }
    response = _open(lab)
    assert response.status_code == 200
    body = response.json()
    assert body["opened"] == [{"level": 1, "text": HINTS[0]}]
    assert body["next"]["level"] == 2
    assert body["next"]["available"] is False
    for raw in (response.content.decode(), _client(lab.student).get(URL).content.decode()):
        for secret in (*HINTS[1:], *EXAMPLE.values()):
            assert secret not in raw


def test_lab_13_second_hint_waits_for_time(lab: Membership) -> None:
    _open(lab)
    locked = _open(lab)
    assert (locked.status_code, locked.json()["code"]) == (409, "hint_locked")
    assert locked.json()["next"]["errors_left"] == hints.FAILS[2]
    assert HINTS[1] not in locked.content.decode()
    _rewind(hints.WAIT[2] - timedelta(seconds=5))
    assert _open(lab).status_code == 409
    _rewind(timedelta(seconds=5))
    assert [h["text"] for h in _open(lab).json()["opened"]] == HINTS[:2]


def test_lab_13_failed_checks_open_hints_without_waiting(lab: Membership) -> None:
    _fail(lab, 5)  # maslahatdan oldingi xatolar keyingi bosqichlarni birdan ochib yubormaydi
    assert _open(lab).status_code == 200
    assert _open(lab).status_code == 409
    _fail(lab, hints.FAILS[2])
    assert _open(lab).status_code == 200
    _fail(lab, hints.FAILS[3] - 1)
    assert _open(lab).json()["next"]["errors_left"] == 1
    _fail(lab)
    final = _open(lab).json()
    assert [h["text"] for h in final["opened"]] == HINTS
    assert final["next"] is None
    exhausted = _open(lab)
    assert (exhausted.status_code, exhausted.json()["code"]) == (409, "hints_exhausted")
    assert HintUse.objects.count() == 3


def test_lab_13_errors_on_another_step_do_not_count(lab: Membership) -> None:
    _open(lab)
    _fail(lab, 5, step="clean")
    assert _open(lab).status_code == 409


def test_lab_13_example_opens_after_third_hint_or_repeated_failures(lab: Membership) -> None:
    _fail(lab, hints.EXAMPLE_FAILS - 1)
    assert _state(lab)["example"] is None
    _fail(lab)
    assert _state(lab)["example"] == EXAMPLE


def test_lab_13_example_opens_after_third_hint_without_errors(lab: Membership) -> None:
    for _ in hints.WAIT:
        _open(lab)
        _rewind(max(hints.WAIT.values()))
    assert _state(lab)["example"] is None
    assert _open(lab).json()["example"] == EXAMPLE
    assert _state(lab)["example"] == EXAMPLE
    assert not ExampleUnlock.objects.exists()  # maslahatlarning o'zi yozuv: ikkinchisi kerak emas


def test_lab_13_765_seen_example_survives_step_change(lab: Membership) -> None:
    _fail(lab, hints.EXAMPLE_FAILS)
    assert _state(lab)["example"] == EXAMPLE
    _fail(lab, step="clean")
    assert _state(lab)["example"] == EXAMPLE
    _fail(lab)  # qaytdi: sanoq yangidan, namuna joyida
    assert _state(lab)["example"] == EXAMPLE
    assert _open(lab).json()["example"] == EXAMPLE
    assert ExampleUnlock.objects.count() == 1


def test_lab_13_765_unlock_is_recorded_when_opening_a_hint(lab: Membership) -> None:
    _fail(lab, hints.EXAMPLE_FAILS)
    assert _open(lab).json()["example"] == EXAMPLE
    _fail(lab, step="clean")
    assert _state(lab)["example"] == EXAMPLE


def test_lab_13_765_unlock_is_per_step_kind_and_student(lab: Membership) -> None:
    source = AssignmentStep.objects.get(key="load")
    AssignmentStep.objects.filter(key="clean").update(hints=HINTS, example=EXAMPLE)
    AssignmentStep.objects.create(
        assignment=source.assignment,
        kind=WorkKind.INDEPENDENT,
        order=1,
        key="load",
        title="Mustaqil",
        points=100,
        hints=HINTS,
        example=EXAMPLE,
    )
    _fail(lab, hints.EXAMPLE_FAILS)
    assert _state(lab)["example"] == EXAMPLE
    _fail(lab, step="clean")
    peer = _approved(open_window=False, course=lab.section.course)
    peer.section = lab.section
    peer.save(update_fields=["section"])
    assert _state(lab, "clean")["example"] is None
    assert _state(lab, url=f"{URL}?kind=independent")["example"] is None
    raw = _client(peer.student).get(URL).content.decode()
    assert not any(secret in raw for secret in EXAMPLE.values())


def test_lab_13_765_step_without_example_or_errors_records_nothing(lab: Membership) -> None:
    AssignmentStep.objects.update(example=None)
    _fail(lab, hints.EXAMPLE_FAILS)
    _state(lab)
    AssignmentStep.objects.filter(key="load").update(example=EXAMPLE)
    _fail(lab, step="clean")
    assert _state(lab)["example"] is None
    assert not ExampleUnlock.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_lab_13_parallel_clicks_open_one_hint(lab: Membership) -> None:
    client = _client(lab.student)
    client.get("/api/labs/M01/assignment")
    codes: list[int] = []

    def click() -> None:
        try:
            codes.append(_client(lab.student).post(OPEN).status_code)
        finally:
            connection.close()

    threads = [threading.Thread(target=click) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(codes) == [200, 409, 409, 409]
    assert HintUse.objects.count() == 1


# --- ruxsatlar -------------------------------------------------------------------------------


def test_lab_13_proctored_window_denies_even_opened_hints(lab: Membership) -> None:
    _open(lab)
    AccessWindow.objects.update(proctored=True)
    client = _client(lab.student)
    for response in (client.get(URL), client.post(OPEN), client.get(f"{URL}?kind=independent")):
        assert (response.status_code, response.json()["code"]) == (403, "hints_proctored")
        assert HINTS[0] not in response.content.decode()


def test_lab_13_closed_lab_denies(lab: Membership) -> None:
    AccessWindow.objects.update(mode=WindowMode.CLOSED, opens_at=None, closes_at=None)
    client = _client(lab.student)
    assert client.get(URL).json()["code"] == "lab_closed"
    assert client.post(OPEN).json()["code"] == "lab_closed"
    assert client.get(f"{URL}?kind=independent").status_code == 200  # ACC-10: oynaga bog'liq emas


def test_lab_13_other_student_sees_only_own_hints(lab: Membership) -> None:
    _open(lab)
    peer = _approved(open_window=False, course=lab.section.course)
    peer.section = lab.section
    peer.save(update_fields=["section"])
    assert _state(peer)["opened"] == []


def test_lab_13_outsiders_are_rejected(lab: Membership) -> None:
    for user, code in ((make_user(), 403), (lab.section.instructor, 403)):
        assert _client(user).get(URL).status_code == code
        assert _client(user).post(OPEN).status_code == code
    client = _client(lab.student)
    assert client.get("/api/labs/M99/hints").status_code == 404
    assert client.post("/api/labs/M01/steps/yoq/hints").status_code == 404
    assert client.post("/api/labs/M01/steps/clean/hints").status_code == 404  # maslahatsiz qadam
    assert client.get(f"{URL}?kind=boshqa").status_code == 400


def test_lab_13_opening_is_throttled(lab: Membership, settings: Any) -> None:
    settings.LAB_ACTIVITY_RATE = "2/min"
    client = _client(lab.student)
    assert [client.post(OPEN).status_code for _ in range(3)] == [200, 409, 429]
    assert client.get(URL).status_code == 200


# --- ball, plitka, mustaqil topshiriq ----------------------------------------------------------


def test_lab_13_hints_do_not_change_score(lab: Membership) -> None:
    client = _client(lab.student)
    before = client.get("/api/me/score").json()
    _open(lab)
    assert client.get("/api/me/score").json() == before
    assert not Submission.objects.exists()


def test_lab_13_instructor_tile_shows_hints_of_current_step(lab: Membership) -> None:
    url = f"/api/sections/{lab.section_id}/monitoring?topic=M01"
    teacher = _client(lab.section.instructor)
    _open(lab)
    assert teacher.get(url).json()["tiles"][0]["hints_used"] == 0  # qadam hali tanlanmagan
    _fail(lab)
    _open(lab)
    assert teacher.get(url).json()["tiles"][0]["hints_used"] == 2
    _fail(lab, step="clean")
    assert teacher.get(url).json()["tiles"][0]["hints_used"] == 0


def test_lab_13_independent_step_with_same_key_is_separate(lab: Membership) -> None:
    source = AssignmentStep.objects.get(key="load")
    AssignmentStep.objects.create(
        assignment=source.assignment,
        kind=WorkKind.INDEPENDENT,
        order=1,
        key="load",
        title="Mustaqil",
        points=100,
        hints=["m1", "m2", "m3"],
    )
    _open(lab)
    opened = _open(lab, f"{OPEN}?kind=independent").json()["opened"]
    assert opened == [{"level": 1, "text": "m1"}]
    assert _state(lab)["opened"] == [{"level": 1, "text": HINTS[0]}]


def test_lab_13_assignment_api_does_not_reveal_hints(lab: Membership) -> None:
    raw = _client(lab.student).get("/api/labs/M01/assignment").content.decode()
    for secret in (*HINTS, *EXAMPLE.values()):
        assert secret not in raw


def test_lab_13_db_constraints(lab: Membership) -> None:
    _open(lab)
    use = HintUse.objects.get()
    for level in (1, 4):
        with pytest.raises(IntegrityError), transaction.atomic():
            HintUse.objects.create(
                student_assignment=use.student_assignment,
                kind="lab",
                step_key="load",
                level=level,
                at=timezone.now(),
            )
    unlock = {"student_assignment": use.student_assignment, "step_key": "load"}
    ExampleUnlock.objects.create(kind="lab", **unlock)
    for kind in ("lab", "boshqa"):
        with pytest.raises(IntegrityError), transaction.atomic():
            ExampleUnlock.objects.create(kind=kind, **unlock)


# --- kontent -----------------------------------------------------------------------------------


def _with_step_fields(content: Path, extra: str) -> None:
    path = content / "labs/A01-pandas/assignment.yaml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("    points: 40\n", f"    points: 40\n{extra}"), encoding="utf-8")


def test_lab_13_import_reads_and_updates_hints(content: Path, membership: Membership) -> None:
    extra = {"hints": [f"  {h}  " for h in HINTS], "example": EXAMPLE}
    _with_step_fields(content, "".join(f"    {k}: {json.dumps(v)}\n" for k, v in extra.items()))
    course = membership.section.course
    AssignmentStep.objects.get(key="load").assignment.__class__.objects.update(topic_code="M02")
    assert import_labs(content, course).updated == {"step": 1}
    step = AssignmentStep.objects.get(key="load")
    assert (step.hints, step.example) == (HINTS, EXAMPLE)
    assert not import_labs(content, course).changed


@pytest.mark.parametrize(
    "extra",
    [
        '    hints: ["bir", "ikki"]\n',
        '    hints: ["bir", "ikki", ""]\n',
        '    hints: ["bir", "ikki", 3]\n',
        "    hints: matn\n",
        f'    hints: ["bir", "ikki", "{"x" * 1001}"]\n',
        '    example: {code: "x = 1", explain: "izoh"}\n',  # hints'siz
        '    hints: ["1", "2", "3"]\n    example: {code: "x = 1"}\n',
        '    hints: ["1", "2", "3"]\n    example: {code: "x = (", explain: "izoh"}\n',
        '    boshqa: "maydon"\n',
    ],
)
def test_lab_13_invalid_hints_are_rejected(content: Path, extra: str) -> None:
    _with_step_fields(content, extra)
    with pytest.raises(ContentError, match=r"assignment\.yaml"):
        load_labs(content)


def test_lab_13_a04_has_hints_for_every_step(public_only_content: None) -> None:
    root = Path(__file__).resolve().parents[3] / "content"
    lab = next(item for item in load_labs(root) if item.code == "A04")
    assert [len(step.hints) for step in lab.steps] == [3, 3, 3]
    assert [step.key for step in lab.steps if step.example] == ["fit"]
