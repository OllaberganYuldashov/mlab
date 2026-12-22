"""RPT-06 (#568): "Talaba kartasi" va faollik lentasi API.

- `GET /api/sections/{id}/students/{student_id}/card` — `card.build`.
- `GET /api/sections/{id}/students/{student_id}/feed?cursor=&limit=` — `card.feed_page`.
Faqat guruh o'qituvchisi (o'z guruhi) va admin; talaba guruhning tasdiqlangan a'zosi bo'lmasa — 404.
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR
from apps.gamification.schema import XpOut
from apps.grading.score_schema import ScoreOut
from apps.reports import card
from apps.reports.views_progress import MyProgressOut
from apps.sections.access import visible_section
from apps.sections.models import Section

BAD_CURSOR = "Kursor noto'g'ri."


def _listing(name: str, fields: dict[str, serializers.Field[Any, Any, Any, Any]]) -> Any:
    return inline_serializer(
        name,
        {
            "total": serializers.IntegerField(),
            "items": inline_serializer(f"{name}Item", fields, many=True),
        },
    )


def _dt(**kwargs: Any) -> serializers.DateTimeField:
    return serializers.DateTimeField(**kwargs)


CardOut = inline_serializer(
    "StudentCard",
    {
        "student": inline_serializer(
            "StudentCardProfile",
            {
                "id": serializers.IntegerField(),
                "full_name": serializers.CharField(),
                "hemis_id": serializers.CharField(),
                "direction": serializers.CharField(allow_null=True),
                "photo_url": serializers.CharField(allow_null=True),
                "email": serializers.CharField(allow_blank=True),
                "phone": serializers.CharField(allow_blank=True),
                "date_joined": _dt(),
                "last_login": _dt(allow_null=True),
            },
        ),
        "memberships": inline_serializer(
            "StudentCardMembership",
            {
                "section": serializers.CharField(),
                "status": serializers.CharField(),
                "requested_at": _dt(),
                "decided_at": _dt(allow_null=True),
            },
            many=True,
        ),
        "score": ScoreOut,
        "xp": XpOut,
        "topics": MyProgressOut.fields["topics"],
        "submissions": _listing(
            "StudentCardSubmissions",
            {
                "id": serializers.IntegerField(),
                "assignment": serializers.CharField(),
                "topic": serializers.CharField(),
                "title": serializers.CharField(),
                "kind": serializers.CharField(),
                "status": serializers.CharField(),
                "score": serializers.IntegerField(allow_null=True),
                "final_score": serializers.CharField(allow_null=True),
                "penalty_percent": serializers.IntegerField(),
                "policy": serializers.CharField(),
                "created_at": _dt(),
                "finished_at": _dt(allow_null=True),
            },
        ),
        "quizzes": _listing(
            "StudentCardQuizzes",
            {
                "topic": serializers.CharField(),
                "number": serializers.IntegerField(),
                "started_at": _dt(),
                "submitted_at": _dt(allow_null=True),
                "score": serializers.IntegerField(allow_null=True),
                "max_score": serializers.IntegerField(),
            },
        ),
        "sessions": _listing(
            "StudentCardSessions",
            {
                "id": serializers.IntegerField(),
                "started_at": _dt(),
                "last_seen_at": _dt(),
                "ended_at": _dt(allow_null=True),
                "online_seconds": serializers.IntegerField(),
                "ip": serializers.CharField(allow_null=True),
                "device": serializers.CharField(),
                "browser": serializers.CharField(),
                "os": serializers.CharField(),
            },
        ),
        "tutor": _listing(
            "StudentCardTutor",
            {
                "id": serializers.IntegerField(),
                "topic": serializers.CharField(),
                "mode": serializers.CharField(),
                "outcome": serializers.CharField(),
                "question": serializers.CharField(),
                "leak_blocked": serializers.BooleanField(),
                "created_at": _dt(),
            },
        ),
    },
)

FeedOut = inline_serializer(
    "StudentFeedPage",
    {
        "next": serializers.CharField(allow_null=True, help_text="Keyingi sahifa URL'i"),
        "results": inline_serializer(
            "StudentFeedItem",
            {
                "at": _dt(),
                "source": serializers.ChoiceField(choices=list(card.SOURCES)),
                "id": serializers.IntegerField(),
                "kind": serializers.CharField(),
                "label": serializers.CharField(help_text="Odam o'qiydigan yorliq"),
                "topic": serializers.CharField(allow_null=True),
                "detail": serializers.DictField(),
            },
            many=True,
        ),
    },
)


class _FeedQuery(serializers.Serializer[dict[str, Any]]):
    cursor = serializers.CharField(required=False, max_length=200)
    limit = serializers.IntegerField(
        required=False, min_value=1, max_value=card.FEED_MAX_LIMIT, default=card.FEED_LIMIT
    )


def _member(request: Request, section_id: int, student_id: int) -> tuple[Section, User]:
    section = visible_section(request.user, section_id)
    student = card.load_student(section, student_id)
    if student is None:
        raise NotFound
    return section, student


class StudentCardView(APIView):
    """RPT-06: guruh o'qituvchisi (o'z guruhi) va admin."""

    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(responses={200: CardOut}, summary="Talaba kartasi (RPT-06)")
    def get(self, request: Request, section_id: int, student_id: int) -> Response:
        section, student = _member(request, section_id, student_id)
        return Response(card.build(section, student))


class StudentFeedView(APIView):
    """RPT-06: faollik lentasi, keyset paginatsiya (eng yangisi birinchi)."""

    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        parameters=[
            OpenApiParameter("cursor", OpenApiTypes.STR, required=False),
            OpenApiParameter("limit", OpenApiTypes.INT, required=False),
        ],
        responses={200: FeedOut},
        summary="Talaba faollik lentasi (RPT-06)",
    )
    def get(self, request: Request, section_id: int, student_id: int) -> Response:
        section, student = _member(request, section_id, student_id)  # avval ruxsat (404), keyin 400
        query = _FeedQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        token = query.validated_data.get("cursor")
        try:
            cursor = card.Cursor.decode(token) if token else None
        except card.BadCursor as exc:
            raise ValidationError({"cursor": [BAD_CURSOR]}) from exc
        limit = query.validated_data["limit"]
        items, nxt = card.feed_page(section, student.pk, cursor, limit)
        next_url = None
        if nxt is not None:
            next_url = request.build_absolute_uri(
                f"{request.path}?cursor={nxt.encode()}&limit={limit}"
            )
        return Response({"next": next_url, "results": items})
