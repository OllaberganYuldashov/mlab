"""LAB-04, LAB-05 (#354): dataset bo'yicha erkin laboratoriya API va optimistik saqlash."""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from rest_framework.test import APIClient

from apps.courses.models import Course, Dataset
from apps.labs.models import DatasetLabWork
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client, _notebook, _put
from tests.sections.factories import make_course, make_instructor

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _dataset(course: Course, name: str = "iris") -> Dataset:
    raw = b"a,b\n1,2\n3,4\n"
    return Dataset.objects.create(
        course=course,
        name=name,
        title="Iris gullari",
        description="3 tur zambaq gulining 150 ta o'lchovi.",
        source_url="https://archive.ics.uci.edu/dataset/53/iris",
        license="CC-BY-4.0",
        sha256=hashlib.sha256(raw).hexdigest(),
        size=len(raw),
        rows=150,
        columns=["a", "b"],
        data=raw,
    )


def _url(name: str = "iris") -> str:
    return f"/api/datasets/{name}/work"


def test_lab_04_dataset_work_crud_conflict_and_idempotency() -> None:
    lab = _approved(open_window=False)  # kirish oynasiz ham doim ochiq!
    _dataset(lab.section.course)
    client = _client(lab.student)

    initial = client.get(_url())
    assert initial.status_code == 200
    body = initial.json()
    assert body["version"] == 0
    assert body["notebook"] is None
    assert body["saved_at"] is None
    assert body["dataset"] == {
        "name": "iris",
        "title": "Iris gullari",
        "description": "3 tur zambaq gulining 150 ta o'lchovi.",
        "rows": 150,
        "columns": ["a", "b"],
    }

    first = _put(client, 0, _notebook('df = mlab.load("iris")\ndf.head()'), url=_url())
    assert first.status_code == 200
    assert first.json()["version"] == 1
    assert first.json()["saved_at"]

    # Idempotent replay
    replay = _put(client, 0, _notebook('df = mlab.load("iris")\ndf.head()'), url=_url())
    assert replay.status_code == 200
    assert replay.json() == first.json()

    # Normal update
    second = _put(client, 1, _notebook("df.describe()"), url=_url())
    assert second.status_code == 200
    assert second.json()["version"] == 2

    # Stale conflict
    stale = _put(client, 1, _notebook("eski"), url=_url())
    assert stale.status_code == 409
    assert stale.json()["code"] == "version_conflict"
    assert stale.json()["current_version"] == 2
    assert stale.json()["notebook"] == _notebook("df.describe()")


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"version": -1, "notebook": _notebook("x")},
        {"version": "0", "notebook": _notebook("x")},
        {"version": 0, "notebook": {"format": 2, "cells": []}},
    ],
)
def test_lab_04_dataset_work_validation(payload: dict[str, Any]) -> None:
    lab = _approved()
    _dataset(lab.section.course)
    assert _client(lab.student).put(_url(), payload, format="json").status_code == 400


def test_lab_04_dataset_work_idor_isolation_and_permissions() -> None:
    lab1 = _approved()
    lab2 = _approved()
    _dataset(lab1.section.course, "iris")
    other_ds = _dataset(make_course(), "wine")

    _put(_client(lab1.student), 0, _notebook("talaba 1 ishi"), url=_url("iris"))
    # Boshqa talaba shu kursda o'zining bo'sh ishini ko'radi
    r2 = _client(lab2.student).get(_url("iris"))
    assert r2.status_code == 200
    assert r2.json()["notebook"] is None
    assert r2.json()["version"] == 0

    # Boshqa kurs dataseti -> 404
    assert _client(lab1.student).get(_url(other_ds.name)).status_code == 404
    assert (
        _put(_client(lab1.student), 0, _notebook("x"), url=_url(other_ds.name)).status_code == 404
    )

    # Tasdiqlanmagan talaba -> 403
    assert _client(make_user()).get(_url("iris")).status_code == 403

    # O'qituvchi / admin -> 403 (faqat talaba muhiti)
    assert _client(make_instructor()).get(_url("iris")).status_code == 403

    # Anonim -> 401/403
    assert APIClient().get(_url("iris")).status_code in (401, 403)
    assert DatasetLabWork.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_lab_04_migration_0004_reversible() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate([("labs", "0003_integrity")])
    executor.loader.build_graph()
    executor.migrate([("labs", "0004_dataset_lab_work")])
