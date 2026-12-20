"""#675 (ARX): `grading/service.py` bo'lingan — ommaviy kirish saqlanadi, modullar kichik.

Chaqiruvchilar (`views_*`, `tasks`, `regrade_submissions`, monitoring) `service.<nom>` orqali
ishlaydi; test almashtirish nuqtalari — `queue._dispatch` va `queue.user_event`.
"""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import pytest

from apps.grading import queue, recovery, service, submit, understanding, worker

MODULES = [queue, submit, worker, recovery, understanding]


def test_arx_675_service_reexports_every_public_name() -> None:
    for name in service.__all__:
        assert hasattr(service, name), name
    # Bir xil obyekt — `except service.RetryLater` va `worker` ichidagi `raise` mos keladi.
    assert service.RetryLater is worker.RetryLater
    assert service.SubmissionPending is submit.SubmissionPending
    assert service.grade is worker.grade
    assert service.requeue_stale is recovery.requeue_stale
    assert service.answer is understanding.answer


@pytest.mark.parametrize("module", MODULES, ids=lambda m: m.__name__.rsplit(".", 1)[-1])
def test_arx_675_modules_stay_small(module: ModuleType) -> None:
    lines = Path(str(module.__file__)).read_text(encoding="utf-8").count("\n")
    assert lines <= 400, f"{module} — {lines} qator; yana bo'ling"


def test_arx_675_patch_points_live_in_queue() -> None:
    # `service` ularni eksport qilmaydi: eski `setattr(service, "_dispatch", ...)` jim o'tib
    # ketmasin — AttributeError bilan yiqilsin.
    assert not hasattr(service, "_dispatch")
    assert not hasattr(service, "user_event")
    assert callable(queue._dispatch)
    assert callable(getattr(queue, "user_event"))  # noqa: B009 — mypy: qayta eksport emas
