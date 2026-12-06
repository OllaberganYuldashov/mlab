"""NFR-08 (#414): OpenAPI shartnomasi haqiqiy javoblarga mos.

Ikki tekshiruv:
1. Statik — bitta DRF `Field` (yoki ichki serializer) obyekti ikki joyda e'lon qilinmaydi.
   drf-spectacular bunday maydonni jim tashlab yuboradi (`SystemServices.db` yo'qolgan edi).
2. Shartnoma — bir nechta endpoint'ning haqiqiy 200 javobi sxemadagi komponentga solishtiriladi
   (ortiqcha maydon ham xato: `additionalProperties: false`) — `schema.d.ts` ga ishonish mumkin.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.urls import get_resolver
from django.utils import timezone
from drf_spectacular.generators import SchemaGenerator
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
from rest_framework import serializers
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.courses.models import Topic
from apps.grading import service
from apps.grading.content import import_labs
from apps.grading.models import Assignment
from apps.grading.variants import assign
from apps.sections.models import IndependentDeadline
from tests.accounts.factories import make_user
from tests.accounts.test_auth_01_register_api import _payload as _register_payload
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

# OpenAPI 3.0 ga xos, JSON Schema validatsiyasiga ta'sir qilmaydigan kalitlar.
_DROP = {"nullable", "readOnly", "writeOnly", "format", "title", "description", "example"}


def _to_jsonschema(node: Any) -> Any:
    """OpenAPI 3.0 sxemasi → JSON Schema (2020-12): `nullable`, `$ref`, qat'iy obyektlar."""
    if isinstance(node, list):
        return [_to_jsonschema(item) for item in node]
    if not isinstance(node, dict):
        return node
    out: dict[str, Any] = {}
    for key, value in node.items():
        if key in _DROP:
            continue
        if key == "properties":  # kalitlari — maydon nomlari (masalan, "title"), filtrlanmaydi
            out[key] = {name: _to_jsonschema(sub) for name, sub in value.items()}
        elif key == "$ref":
            out[key] = value.replace("#/components/schemas/", "#/$defs/")
        else:
            out[key] = _to_jsonschema(value)
    if "properties" in out and "additionalProperties" not in out:
        out["additionalProperties"] = False  # sxemada yo'q maydon — shartnoma buzilgan
    if node.get("nullable"):
        return {"anyOf": [out, {"type": "null"}]}
    return out


@pytest.fixture(scope="module")
def openapi() -> dict[str, Any]:
    generator = SchemaGenerator()  # type: ignore[no-untyped-call]
    schema = generator.get_schema(request=None, public=True)  # type: ignore[no-untyped-call]
    return dict(json.loads(json.dumps(schema, default=str)))


def _check(
    openapi: dict[str, Any], template: str, body: Any, method: str = "get", status: int = 200
) -> None:
    operation = openapi["paths"][template][method]
    response = operation["responses"][str(status)]["content"]["application/json"]["schema"]
    root = {
        "$defs": _to_jsonschema(openapi["components"]["schemas"]),
        **_to_jsonschema(response),
    }
    errors = sorted(Draft202012Validator(root).iter_errors(body), key=str)
    assert not errors, f"{method.upper()} {template}: " + "; ".join(
        f"{list(e.absolute_path)}: {e.message}" for e in errors[:5]
    )


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _all_subclasses(cls: type) -> set[type]:
    found: set[type] = set()
    stack = [cls]
    while stack:
        for sub in stack.pop().__subclasses__():
            if sub not in found:
                found.add(sub)
                stack.append(sub)
    return found


def _own_fields(cls: type) -> dict[str, Any]:
    """Klassning o'zida e'lon qilingan maydonlar (merosdagilar emas — ular DRF'da qonuniy)."""
    declared: dict[str, Any] = getattr(cls, "_declared_fields", {})
    inherited = [getattr(base, "_declared_fields", {}) for base in cls.__mro__[1:]]
    return {
        name: field
        for name, field in declared.items()
        if not any(parent.get(name) is field for parent in inherited)
    }


def test_nfr_08_no_field_object_is_declared_twice() -> None:
    get_resolver().url_patterns  # noqa: B018 — barcha view (va inline serializer) modullari yuklansin
    seen: dict[int, str] = {}
    shared: list[str] = []
    builtin = {v for v in vars(serializers).values() if isinstance(v, type)}
    for cls in _all_subclasses(serializers.BaseSerializer):
        # `inline_serializer` klasslari `rest_framework.serializers` modulida yaratiladi.
        if cls in builtin or not cls.__module__.startswith(("apps.", "rest_framework.")):
            continue
        for name, field in _own_fields(cls).items():
            nested = [field]
            while nested:
                obj = nested.pop()
                where = f"{cls.__name__}.{name}"
                if id(obj) in seen and seen[id(obj)] != where:
                    shared.append(f"{seen[id(obj)]} = {where}")
                seen.setdefault(id(obj), where)
                child = getattr(obj, "child", None)
                if child is not None:
                    nested.append(child)
    assert not shared, (
        "Bitta Field obyekti bir necha joyda (fabrika funksiya ishlating): "
        + ", ".join(sorted(shared))
    )


def test_nfr_08_contract_system_status(openapi: dict[str, Any]) -> None:
    admin = _client(make_user(role=Role.SUPER_ADMIN, direction=None, is_superuser=True))
    response = admin.get("/api/admin/system-status")
    assert response.status_code == 200
    assert set(response.json()["services"]) == {"db", "redis"}
    _check(openapi, "/api/admin/system-status", response.json())


def test_nfr_08_contract_register(openapi: dict[str, Any]) -> None:
    response = APIClient().post("/api/auth/register", _register_payload(), format="json")
    assert response.status_code == 201
    assert response.json()["role"] == Role.STUDENT
    _check(openapi, "/api/auth/register", response.json(), method="post", status=201)


def test_nfr_08_contract_student_endpoints(openapi: dict[str, Any]) -> None:
    membership = _approved()
    section = membership.section
    IndependentDeadline.objects.create(
        section=section, assignment="A01", due_at=timezone.now() + timedelta(days=3)
    )
    student = _client(membership.student)
    for template, url in (
        ("/api/auth/me", "/api/auth/me"),
        ("/api/me/membership", "/api/me/membership"),
        ("/api/me/deadlines", "/api/me/deadlines"),
        ("/api/me/next-window", "/api/me/next-window"),
        ("/api/me/score", "/api/me/score"),
    ):
        response = student.get(url)
        assert response.status_code == 200, url
        _check(openapi, template, response.json())

    teacher = _client(section.instructor)
    for template, url in (
        ("/api/sections/{section_id}/deadlines", f"/api/sections/{section.pk}/deadlines"),
        ("/api/sections/{section_id}/windows", f"/api/sections/{section.pk}/windows"),
        (
            "/api/sections/{section_id}/students/{student_id}/score",
            f"/api/sections/{section.pk}/students/{membership.student_id}/score",
        ),
    ):
        response = teacher.get(url)
        assert response.status_code == 200, url
        _check(openapi, template, response.json())


def test_nfr_08_contract_grading_endpoints(
    openapi: dict[str, Any],
    content: Path,  # noqa: F811
) -> None:
    membership = _approved()
    Topic.objects.create(course=membership.section.course, code="M02", title="T2", order=2)
    import_labs(content, membership.section.course)
    Assignment.objects.update(topic_code="M01")  # `_approved()` M01 oynasini ochadi
    assignment = Assignment.objects.get()
    record = assign(membership.student, assignment)
    submission = service.enqueue(record, "df = 1", dispatch=lambda _pk: None)
    assert service.grade(submission.pk) == "done"
    code = assignment.topic_code  # URL'dagi `code` — mavzu kodi
    student = _client(membership.student)
    for template, url in (
        ("/api/labs/{code}/assignment", f"/api/labs/{code}/assignment"),
        ("/api/labs/{code}/submissions", f"/api/labs/{code}/submissions"),
        ("/api/submissions/{submission_id}", f"/api/submissions/{submission.pk}"),
    ):
        response = student.get(url)
        assert response.status_code == 200, url
        _check(openapi, template, response.json())

    teacher = _client(membership.section.instructor)
    base = f"/api/sections/{membership.section_id}/labs/{code}/students/{membership.student_id}"
    response = teacher.get(f"{base}/submissions")
    assert response.status_code == 200
    _check(
        openapi,
        "/api/sections/{section_id}/labs/{code}/students/{student_id}/submissions",
        response.json(),
    )
