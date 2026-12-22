"""Laboratoriya ishi API (I2-16; LAB-05, ACC-06).

Talaba: `GET/PUT /api/labs/{code}/work` — faqat tasdiqlangan guruhi va o'z ishi. Saqlash faqat
`submission_policy` yopiq bo'lmaganda (oyna ochiq, kechikish yoki mashq rejimi);
yopiq — 403 `lab_closed`.
Optimistik qulf: mijoz o'zi ko'rgan `version` ni yuboradi; eskirgan bo'lsa 409 va serverdagi holat.
Bir xil saqlashni qayta yuborish (javob yo'qolgan) — o'sha natija (idempotent).
INT-01: `GET work` paste qoidalarini ham beradi (`paste_limit`, `proctored`);
`POST /api/labs/{code}/events` — har paste qaydi (faqat hajm va katak, matn emas). Rad etilganmi —
server o'zi hal qiladi (mijozga ishonilmaydi). COM-09 (#607): `message_id` — chatdan nusxalangan
kod; muallif xodim bo'lsa uzunlik chegarasi qo'llanmaydi (rol va matn hajmi bazadan olinadi).
INT-05: `kind: tab_hidden` — sahifa yashirildi; faqat nazorat rejimida yoziladi (`recorded`).
O'qituvchi: `GET /api/sections/{id}/labs/{code}/works/{student_id}` — faqat o'z guruhi
(begona — 404).
"""

from __future__ import annotations

from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.chat.threads import visible_messages
from apps.courses.models import Topic
from apps.labs.models import LabEvent, LabEventKind, LabWork
from apps.labs.notebook import NotebookError, notebook_validation_error, validate_notebook
from apps.labs.throttles import LabEventThrottle, LabSaveThrottle
from apps.sections.access import approved_membership_topic, visible_section_id
from apps.sections.models import AccessWindow, Section
from apps.sections.policy import SubmissionStatus, submission_policy

# Bufer hajmi juda katta bo'lsa ham son sifatida yoziladi; undan kattasi — yolg'on qiymat.
MAX_PASTE_SIZE = 10_000_000
MAX_ID = 2**63 - 1
# COM-09, INT-01: shu rollar chatda yuborgan kod namunasi uzunlik chegarasidan istisno.
SNIPPET_AUTHOR_ROLES = (Role.INSTRUCTOR, Role.ADMIN, Role.SUPER_ADMIN)


WorkOut = inline_serializer(
    "LabWorkOut",
    {
        "version": serializers.IntegerField(),
        "notebook": serializers.JSONField(allow_null=True),
        "saved_at": serializers.DateTimeField(allow_null=True),
        "policy": serializers.ChoiceField(choices=[s.value for s in SubmissionStatus]),
        "paste_limit": serializers.IntegerField(),
        "proctored": serializers.BooleanField(),
    },
)
EventOut = inline_serializer(
    "LabEventOut", {"blocked": serializers.BooleanField(), "recorded": serializers.BooleanField()}
)


class _EventIn(serializers.Serializer[dict[str, Any]]):
    kind = serializers.ChoiceField(choices=["paste", "tab_hidden"])
    size = serializers.IntegerField(min_value=0, max_value=MAX_PASTE_SIZE, required=False)
    cell = serializers.RegexField(r"^[A-Za-z0-9_-]{1,64}\Z", required=False)
    message_id = serializers.IntegerField(min_value=1, max_value=MAX_ID, required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if attrs["kind"] == "paste":
            missing = {f: "Paste uchun majburiy." for f in ("size", "cell") if f not in attrs}
            if missing:
                raise ValidationError(missing)
        return attrs


def paste_rules(section: Section, topic: Topic) -> tuple[int, bool]:
    """INT-01, ACC-09: (chegara, nazorat rejimi). Nazorat rejimida paste umuman taqiq."""
    window = AccessWindow.objects.filter(section=section, topic=topic).only("proctored").first()
    return section.course.paste_limit, bool(window and window.proctored)


def _is_staff_snippet(student: User, section: Section, message_id: int | None, size: int) -> bool:
    """COM-09: talabaga ko'rinadigan, xodim yozgan xabardan nusxa (xabarning o'zidan uzun emas)."""
    if message_id is None:
        return False
    text = (
        visible_messages(section, student)
        .filter(pk=message_id, deleted_at__isnull=True, author__role__in=SNIPPET_AUTHOR_ROLES)
        .values_list("text", flat=True)
        .first()
    )
    return text is not None and size <= len(text)


SaveOut = inline_serializer(
    "LabSaveOut",
    {
        "version": serializers.IntegerField(),
        "saved_at": serializers.DateTimeField(),
        "policy": serializers.ChoiceField(choices=[s.value for s in SubmissionStatus]),
    },
)
SaveIn = inline_serializer(
    "LabSaveIn",
    {"version": serializers.IntegerField(min_value=0), "notebook": serializers.JSONField()},
)


def _work_payload(
    work: LabWork | None, policy: SubmissionStatus, section: Section, topic: Topic
) -> dict[str, Any]:
    limit, proctored = paste_rules(section, topic)
    return {
        "version": work.version if work else 0,
        "notebook": work.notebook if work else None,
        "saved_at": work.saved_at if work else None,
        "policy": policy.value,
        "paste_limit": limit,
        "proctored": proctored,
    }


def _conflict(work: Any) -> Response:
    return Response(
        {
            "code": "version_conflict",
            "detail": "Ish boshqa oynada yangilangan.",
            "current_version": work.version if work else 0,
            "notebook": work.notebook if work else None,
        },
        status=status.HTTP_409_CONFLICT,
    )


class MyLabWorkView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (LabSaveThrottle,)

    @extend_schema(responses={200: WorkOut}, summary="Mening laboratoriya ishim")
    def get(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        work = LabWork.objects.filter(student=student, section=section, topic=topic).first()
        policy = submission_policy(section, topic, timezone.now())
        return Response(_work_payload(work, policy, section, topic))

    @extend_schema(
        request=SaveIn,
        responses={200: SaveOut},
        summary="Avtosaqlash (optimistik versiya bilan)",
    )
    def put(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        data = request.data if isinstance(request.data, dict) else {}
        version = data.get("version")
        if type(version) is not int or version < 0:
            raise ValidationError({"version": ["0 yoki musbat butun son"]})
        try:
            notebook = validate_notebook(data.get("notebook"))
        except NotebookError as exc:
            raise notebook_validation_error(exc) from exc
        policy = submission_policy(section, topic, timezone.now())
        if policy == SubmissionStatus.CLOSED:
            return Response(
                {"code": "lab_closed", "detail": "Laboratoriya yopiq — saqlab bo'lmaydi."},
                status=status.HTTP_403_FORBIDDEN,
            )
        try:
            with transaction.atomic():
                work = (
                    LabWork.objects.select_for_update()
                    .filter(student=student, section=section, topic=topic)
                    .first()
                )
                if work is None:
                    if version != 0:
                        return _conflict(None)
                    work = LabWork.objects.create(
                        student=student, section=section, topic=topic, notebook=notebook
                    )
                elif version == work.version:
                    work.notebook = notebook
                    work.version += 1
                    work.save(update_fields=["notebook", "version", "saved_at"])
                elif not (version == work.version - 1 and notebook == work.notebook):
                    return _conflict(work)
                # aks holda: o'sha saqlashning takrori — o'zgarishsiz o'sha javob
        except IntegrityError:  # ikki tab bir vaqtda birinchi marta saqladi
            return _conflict(
                LabWork.objects.filter(student=student, section=section, topic=topic).first()
            )
        return Response(
            {"version": work.version, "saved_at": work.saved_at, "policy": policy.value}
        )


class StudentLabWorkView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(responses={200: WorkOut}, summary="Talabaning laboratoriya ishi (o'qituvchiga)")
    def get(self, request: Request, section_id: int, code: str, student_id: int) -> Response:
        visible_section_id(request.user, section_id)
        work = (
            LabWork.objects.filter(section_id=section_id, topic__code=code, student_id=student_id)
            .select_related("section__course", "topic")
            .first()
        )
        if work is None:
            raise NotFound
        policy = submission_policy(work.section, work.topic, timezone.now())
        return Response(_work_payload(work, policy, work.section, work.topic))


class MyLabEventView(APIView):
    """INT-01: paste qaydi. Rad etish chegarasi serverda qayta hisoblanadi."""

    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (LabEventThrottle,)

    @extend_schema(request=_EventIn, responses={201: EventOut}, summary="Laboratoriya hodisasi")
    def post(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        data = _EventIn(data=request.data)
        data.is_valid(raise_exception=True)
        # #413: oyna yopiq — hodisa yozilmaydi (autosave bilan bir xil javob).
        if submission_policy(section, topic, timezone.now()) == SubmissionStatus.CLOSED:
            return Response(
                {"code": "lab_closed", "detail": "Laboratoriya yopiq."},
                status=status.HTTP_403_FORBIDDEN,
            )
        limit, proctored = paste_rules(section, topic)
        if data.validated_data["kind"] == "tab_hidden":
            # INT-05: faqat nazorat rejimida; oddiy rejimda tab almashtirish talabaning ishi.
            if proctored:
                LabEvent.objects.create(
                    student=student,
                    section=section,
                    topic=topic,
                    kind=LabEventKind.TAB_HIDDEN,
                    size=0,
                    cell="",
                )
            return Response(
                {"blocked": False, "recorded": proctored}, status=status.HTTP_201_CREATED
            )
        size = data.validated_data["size"]
        blocked = proctored or (
            size > limit
            and not _is_staff_snippet(student, section, data.validated_data.get("message_id"), size)
        )
        LabEvent.objects.create(
            student=student,
            section=section,
            topic=topic,
            kind=LabEventKind.PASTE_BLOCKED if blocked else LabEventKind.PASTE,
            size=size,
            cell=data.validated_data["cell"],
        )
        return Response({"blocked": blocked, "recorded": True}, status=status.HTTP_201_CREATED)
