"""#318 (NFR-01..04): yuklama ssenariysi haqiqiy API bilan mos — yo'llar, tanalar, holatlar.

Ssenariy (`loadtest/scenario.py`) API o'zgarganda jim eskirmasligi uchun: har yo'l Django
URL'iga, har tana haqiqiy validator/serializer'ga qarshi tekshiriladi.
"""

from __future__ import annotations

import pytest
from django.urls import Resolver404, resolve

from apps.grading.models import SubmissionStatus
from apps.grading.views_student import _SubmitIn
from apps.labs.notebook import validate_notebook
from apps.monitoring.views import ActivityIn
from loadtest import scenario

TOPIC = scenario.DEFAULT_TOPIC


@pytest.mark.parametrize(
    ("path", "name"),
    [
        (scenario.CSRF, "auth-csrf"),
        (scenario.LOGIN, "auth-login"),
        (scenario.ME, "auth-me"),
        (scenario.TOPICS, "course-topics"),
        (scenario.LAB_PROGRESS, "my-lab-progress"),
        (scenario.SCORE, "my-score"),
        (scenario.lecture(TOPIC), "course-lecture"),
        (scenario.lab_work(TOPIC), "lab-work"),
        (scenario.lab_assignment(TOPIC), "lab-assignment"),
        (scenario.lab_activity(TOPIC), "lab-activity"),
        (scenario.lab_submissions(TOPIC), "lab-submissions"),
        (scenario.submission(7), "submission"),
        (scenario.section_monitoring(3), "section-monitoring"),
    ],
)
def test_nfr_01_scenario_paths_resolve_to_named_routes(path: str, name: str) -> None:
    assert resolve(path).url_name == name


def test_nfr_01_unknown_path_does_not_resolve() -> None:
    # Yuqoridagi tekshiruv ma'noli: noto'g'ri yo'l haqiqatan ham topilmaydi.
    with pytest.raises(Resolver404):
        resolve("/api/labs/M01/workz")


def test_nfr_04_monitoring_ws_path_is_routed() -> None:
    from apps.monitoring.routing import websocket_urlpatterns

    path = scenario.monitoring_ws(5).lstrip("/")
    assert any(p.resolve(path) for p in websocket_urlpatterns)


@pytest.mark.parametrize("edit", [0, 1, 99])
def test_nfr_01_notebook_body_passes_real_validator(edit: int) -> None:
    body = scenario.notebook_body(3, edit)
    assert body["version"] == 3
    assert validate_notebook(body["notebook"]) == body["notebook"]


def test_nfr_01_notebook_body_changes_between_saves() -> None:
    assert scenario.notebook_body(0, 1)["notebook"] != scenario.notebook_body(0, 2)["notebook"]


@pytest.mark.parametrize(("step", "ok"), [(None, False), ("load", True)])
def test_nfr_04_activity_body_passes_real_serializer(step: str | None, *, ok: bool) -> None:
    data = ActivityIn(data=scenario.activity_body(step, ok=ok))
    assert data.is_valid(), data.errors
    assert data.validated_data.get("step") == step


def test_nfr_03_submit_body_passes_real_serializer() -> None:
    data = _SubmitIn(data=scenario.submit_body())
    assert data.is_valid(), data.errors


def test_nfr_03_final_statuses_match_model() -> None:
    pending = {SubmissionStatus.QUEUED, SubmissionStatus.RUNNING}
    assert {s.value for s in SubmissionStatus} - pending == scenario.FINAL_STATUSES


def test_nfr_01_student_hemis_ids_are_fake_and_unique() -> None:
    ids = [scenario.student_hemis_id(i) for i in range(1, 101)]
    assert len(set(ids)) == 100
    assert all(len(i) == 12 and i.startswith("98") for i in ids)
    assert scenario.INSTRUCTOR_ID not in ids
    with pytest.raises(ValueError, match="1 dan"):
        scenario.student_hemis_id(0)


def test_nfr_01_login_body_uses_load_password() -> None:
    assert scenario.login_body("980000000001") == {
        "hemis_id": "980000000001",
        "password": scenario.LOAD_PASSWORD,
    }


@pytest.mark.parametrize(
    ("values", "pct", "expected"),
    [
        ([5.0], 95, 5.0),
        ([float(i) for i in range(1, 101)], 95, 95.0),
        ([float(i) for i in range(1, 101)], 100, 100.0),
        ([3.0, 1.0, 2.0], 50, 2.0),
        ([float(i) for i in range(1, 21)], 95, 19.0),
    ],
)
def test_nfr_01_percentile_nearest_rank(values: list[float], pct: float, expected: float) -> None:
    assert scenario.percentile(values, pct) == expected


@pytest.mark.parametrize(("values", "pct"), [([], 95), ([1.0], 0), ([1.0], 101)])
def test_nfr_01_percentile_rejects_bad_input(values: list[float], pct: float) -> None:
    with pytest.raises(ValueError, match=r"ro.yxat|oralig"):
        scenario.percentile(values, pct)


def test_nfr_04_is_tile_for_matches_only_own_student_and_topic() -> None:
    name = scenario.student_full_name(101)
    msg = {
        "type": "monitor.tile",
        "topic": "M01",
        "tile": {"student": {"id": 5, "full_name": name}},
    }
    assert scenario.is_tile_for(msg, "M01", name)
    assert not scenario.is_tile_for(msg, "M02", name)
    assert not scenario.is_tile_for(msg, "M01", scenario.student_full_name(1))
    assert not scenario.is_tile_for({**msg, "type": "monitor.help"}, "M01", name)
    assert not scenario.is_tile_for({"type": "monitor.tile"}, "M01", name)


def test_nfr_04_publish_tile_message_shape_matches_probe() -> None:
    # Zond haqiqiy xabar shakliga tayanadi: realtime.publish_tile nima yuborsa, shuni taniydi.
    from unittest.mock import patch

    from apps.monitoring import realtime

    name = scenario.student_full_name(3)
    with (
        patch.object(realtime, "_safe_send") as send,
        patch("django.db.transaction.on_commit", side_effect=lambda fn: fn()),
    ):
        realtime.publish_tile(9, "M01", {"student": {"id": 1, "full_name": name}})
    group, message = send.call_args.args
    assert group == realtime.monitor_group(9)
    assert scenario.is_tile_for(message, "M01", name)
