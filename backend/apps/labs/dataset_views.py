"""Dataset bo'yicha erkin laboratoriya API (LAB-04, LAB-05; #354)."""

from __future__ import annotations

from typing import Any

from django.db import IntegrityError, transaction
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.courses.models import Dataset
from apps.labs.models import DatasetLabWork
from apps.labs.notebook import NotebookError, notebook_validation_error, validate_notebook
from apps.labs.throttles import LabSaveThrottle
from apps.labs.views import SaveIn, _conflict
from apps.sections.models import Membership

DatasetBriefOut = inline_serializer(
    "DatasetLabBrief",
    {
        "name": serializers.CharField(),
        "title": serializers.CharField(),
        "description": serializers.CharField(),
        "rows": serializers.IntegerField(),
        "columns": serializers.ListField(child=serializers.CharField()),
    },
)
DatasetWorkOut = inline_serializer(
    "DatasetLabWorkOut",
    {
        "dataset": DatasetBriefOut,
        "version": serializers.IntegerField(),
        "notebook": serializers.JSONField(allow_null=True),
        "saved_at": serializers.DateTimeField(allow_null=True),
    },
)
DatasetSaveOut = inline_serializer(
    "DatasetLabSaveOut",
    {
        "version": serializers.IntegerField(),
        "saved_at": serializers.DateTimeField(),
    },
)


def _student_dataset(user: Any, name: str) -> tuple[User, Dataset]:
    assert isinstance(user, User)  # IsStudent kafolatlaydi  # noqa: S101
    membership = (
        Membership.objects.approved().filter(student=user).select_related("section").first()
    )
    if membership is None:
        raise PermissionDenied("Siz hali tasdiqlangan guruh a'zosi emassiz.")
    dataset = (
        Dataset.objects.filter(course_id=membership.section.course_id, name=name)
        .defer("data")
        .first()
    )
    if dataset is None:
        raise NotFound
    return user, dataset


class DatasetLabWorkView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (LabSaveThrottle,)

    @extend_schema(responses={200: DatasetWorkOut}, summary="Dataset erkin laboratoriyasi")
    def get(self, request: Request, name: str) -> Response:
        student, dataset = _student_dataset(request.user, name)
        work = DatasetLabWork.objects.filter(student=student, dataset=dataset).first()
        return Response(
            {
                "dataset": {
                    "name": dataset.name,
                    "title": dataset.title,
                    "description": dataset.description,
                    "rows": dataset.rows,
                    "columns": dataset.columns,
                },
                "version": work.version if work else 0,
                "notebook": work.notebook if work else None,
                "saved_at": work.saved_at if work else None,
            }
        )

    @extend_schema(
        request=SaveIn,
        responses={200: DatasetSaveOut},
        summary="Dataset erkin laboratoriyasi avtosaqlashi",
    )
    def put(self, request: Request, name: str) -> Response:
        student, dataset = _student_dataset(request.user, name)
        data = request.data if isinstance(request.data, dict) else {}
        version = data.get("version")
        if type(version) is not int or version < 0:
            raise ValidationError({"version": ["0 yoki musbat butun son"]})
        try:
            notebook = validate_notebook(data.get("notebook"))
        except NotebookError as exc:
            raise notebook_validation_error(exc) from exc
        try:
            with transaction.atomic():
                work = (
                    DatasetLabWork.objects.select_for_update()
                    .filter(student=student, dataset=dataset)
                    .first()
                )
                if work is None:
                    if version != 0:
                        return _conflict(None)
                    work = DatasetLabWork.objects.create(
                        student=student, dataset=dataset, notebook=notebook
                    )
                elif version == work.version:
                    work.notebook = notebook
                    work.version += 1
                    work.save(update_fields=["notebook", "version", "saved_at"])
                elif not (version == work.version - 1 and notebook == work.notebook):
                    return _conflict(work)
        except IntegrityError:
            return _conflict(
                DatasetLabWork.objects.filter(student=student, dataset=dataset).first()
            )
        return Response({"version": work.version, "saved_at": work.saved_at})
