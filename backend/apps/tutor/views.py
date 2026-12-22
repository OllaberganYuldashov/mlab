"""Ustoz-AI proksisi (AI-04, AI-07; I4-12).

Talaba: `POST /api/labs/{code}/tutor` `{question, code?, step?, check?}` → `{answer, help_level}`.
AI-10 (#728): `step` — joriy qadam, `check` — oxirgi "Tekshir" natijasi; yordam darajasini server
hisoblaydi (`ladder.py`), holat javobidagi `help` keyingisi qachon ochilishini aytadi.
Faqat tasdiqlangan guruh
a'zosi, o'z kursidagi mavzu (boshqasi — 404). Guruhda AI o'chiq — 403 `ai_disabled`.
Provayderga faqat savol, kod va mavzu (AI-04, `privacy.redact`); kalit faqat serverda.
AI javob bermasa — 503 `ai_unavailable` (ichki sabab faqat logda). Talaba bo'yicha throttle.

AI-05 (#230): kunlik limit — talabaga va platformaga (`quota.py`); tugasa 429 `ai_daily_limit`
yoki `ai_total_limit`. Javobda `remaining` — bugun qolgan savollar. Provayder javob bermasa urinish
qaytariladi. AI-12 (#725): "yuraklar" (`hearts.py`) — tugasa 429 `ai_no_hearts`, `next_heart_at` —
keyingisi qachon to'ladi. AI-06: har murojaat `TutorRequest` ga yoziladi; o'qituvchi —
`GET /api/sections/{id}/students/{student_id}/tutor-log[?topic=M01]` (faqat o'z guruhi,
begona — 404). MON-02: plitkadagi AI murojaatlari soni. Rejimlar (AI-01) — #229 (hozircha guruh
chegarasi yoziladi).
Mantiq (kvota, qulf, provayder, natija) — `service.py` (#632); bu yerda faqat HTTP qatlami.
"""

from __future__ import annotations

from functools import update_wrapper
from typing import Any

from asgiref.sync import markcoroutinefunction, sync_to_async
from django.conf import settings
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponseBase
from django.utils import timezone
from django.utils.decorators import classonlymethod
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    inline_serializer,
)
from rest_framework import generics, serializers
from rest_framework.exceptions import NotFound
from rest_framework.pagination import CursorPagination
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.courses.models import AiMode
from apps.sections.access import approved_membership_topic, visible_section_id
from apps.sections.models import Membership
from apps.tutor import hearts, quota, service
from apps.tutor.context import situation
from apps.tutor.models import TutorRequest
from apps.tutor.service import resolve_ai_mode
from config.api import inline_factory

__all__ = ["TutorAskView", "TutorLogView", "TutorStatusView", "resolve_ai_mode"]

MAX_QUESTION = 2_000
MAX_CODE = 20_000
MAX_CHECK = 2_000


class TutorThrottle(SimpleRateThrottle):
    """Talaba bo'yicha (bir sinf bitta NAT ortida — IP emas). Kunlik limit — #230."""

    scope = "ai-tutor"

    def get_rate(self) -> str:
        return str(settings.AI_TUTOR_RATE)

    def get_cache_key(self, request: Request, view: APIView) -> str:
        return self.cache_format % {"scope": self.scope, "ident": str(request.user.pk)}


class _AskIn(serializers.Serializer[dict[str, Any]]):
    question = serializers.CharField(max_length=MAX_QUESTION, trim_whitespace=True)
    code = serializers.CharField(
        max_length=MAX_CODE, required=False, allow_blank=True, trim_whitespace=False, default=""
    )
    step = serializers.RegexField(
        r"^[a-z][a-z0-9_]{0,31}\Z", required=False, allow_blank=True, default=""
    )
    check = serializers.CharField(
        max_length=MAX_CHECK,
        required=False,
        allow_blank=True,
        default="",
        help_text="Oxirgi tekshiruv natijasi: yiqilgan test nomlari va xabarlari",
    )


def _hearts_fields(**kwargs: Any) -> dict[str, serializers.Field[Any, Any, Any, Any]]:
    """AI-12: har javob uchun yangi maydon obyektlari (#414)."""
    return {
        "hearts": serializers.IntegerField(min_value=0, **kwargs),
        "hearts_max": serializers.IntegerField(min_value=1, **kwargs),
        "next_heart_at": serializers.DateTimeField(allow_null=True, **kwargs),
    }


_next_help = inline_factory(
    "TutorNextHelp",
    {
        "level": serializers.IntegerField(min_value=2, max_value=4),
        "available_at": serializers.DateTimeField(
            allow_null=True, help_text="null — vaqt sanog'i hali boshlanmagan"
        ),
        "errors_left": serializers.IntegerField(
            help_text="Shuncha xatodan keyin vaqtni kutmasdan ochiladi"
        ),
    },
)
_help = inline_factory(
    "TutorHelp",
    {
        "level": serializers.IntegerField(min_value=1, max_value=4),
        "next": _next_help(allow_null=True, help_text="null — rejim chegarasiga yetgan"),
    },
)
StatusOut = inline_serializer(
    "TutorStatusOut",
    {
        "mode": serializers.ChoiceField(choices=AiMode.values),
        "remaining": serializers.IntegerField(min_value=0),
        "limit": serializers.IntegerField(min_value=1),
        **_hearts_fields(),
        "help": _help(allow_null=True, help_text="Yordam darajasi (AI-10); AI o'chiq — null"),
        "reason": serializers.CharField(allow_null=True),
    },
)
AnswerOut = inline_serializer(
    "TutorAnswerOut",
    {
        "answer": serializers.CharField(),
        "help_level": serializers.IntegerField(min_value=1, max_value=4),
        "remaining": serializers.IntegerField(min_value=0),
        **_hearts_fields(),
    },
)
ErrorOut = inline_serializer(
    "TutorErrorOut", {"code": serializers.CharField(), "detail": serializers.CharField()}
)
LimitOut = inline_serializer(
    "TutorLimitOut",
    {
        "code": serializers.ChoiceField(
            choices=["ai_busy", "ai_no_hearts", "ai_daily_limit", "ai_total_limit"]
        ),
        "detail": serializers.CharField(),
        **_hearts_fields(required=False),  # faqat `ai_no_hearts`
    },
)


class TutorStatusView(APIView):
    """AI-01, AI-03, AI-05 (#231): talabaga joriy AI rejimi va kunlik qolgan limit."""

    permission_classes = (IsStudent,)

    @extend_schema(
        parameters=[
            OpenApiParameter("step", str, required=False, description="Joriy qadam kaliti")
        ],
        responses={200: StatusOut},
        summary="Ustoz-AI holati (rejim, yordam darajasi va qolgan kunlik limit)",
    )
    def get(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        mode, deny_code = resolve_ai_mode(section, topic)
        step = request.query_params.get("step")
        help_payload = (
            None
            if mode == AiMode.OFF
            else situation(student, section, topic, mode, timezone.now(), step).help.payload()
        )
        return Response(
            {
                "mode": mode.value,
                "remaining": quota.remaining(student.pk),
                "limit": int(settings.AI_DAILY_LIMIT_PER_STUDENT),
                **hearts.current(student.pk).payload(),
                "help": help_payload,
                "reason": deny_code,
            }
        )


def _response(outcome: service.Outcome) -> Response:
    return Response(outcome.body, status=outcome.status)


class TutorAskView(APIView):
    """AI-01, AI-02, AI-04, ACC-09: talaba savoli server orqali AI provayderiga."""

    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (TutorThrottle,)

    @classonlymethod
    def as_view(cls, **initkwargs: Any) -> Any:
        sync_view = super().as_view(**initkwargs)

        async def view(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
            instance = cls(**initkwargs)
            instance.setup(request, *args, **kwargs)
            if not hasattr(instance, "request"):
                raise AttributeError(
                    f"{cls.__name__} instance has no 'request' attribute. Did you override "
                    "setup() and forget to call super()?"
                )
            return await instance._dispatch_async(request, *args, **kwargs)

        view_any: Any = view
        view_any.view_class = cls
        view_any.view_initkwargs = initkwargs
        view_any.cls = getattr(sync_view, "cls", cls)
        view_any.initkwargs = getattr(sync_view, "initkwargs", initkwargs)
        view_any.csrf_exempt = getattr(sync_view, "csrf_exempt", True)
        update_wrapper(view, cls, updated=())
        update_wrapper(view, cls.dispatch, assigned=())
        markcoroutinefunction(view)
        return view

    async def _dispatch_async(
        self, request: HttpRequest, *args: Any, **kwargs: Any
    ) -> HttpResponseBase:
        if (request.method or "").upper() != "POST":
            return await sync_to_async(self.dispatch, thread_sensitive=True)(
                request, *args, **kwargs
            )
        prepared = await sync_to_async(self._prepare, thread_sensitive=True)(
            request, *args, **kwargs
        )
        if isinstance(prepared, HttpResponseBase):
            return prepared
        drf_req, ask = prepared
        outcome = await service.answer_async(ask)
        return await sync_to_async(self._render, thread_sensitive=True)(
            drf_req, _response(outcome), *args, **kwargs
        )

    def _prepare(
        self, request: HttpRequest, *args: Any, **kwargs: Any
    ) -> HttpResponseBase | tuple[Request, service.Prepared]:
        """DRF bosqichlari (auth, ruxsat, throttle, validatsiya) va `service.prepare`."""
        self.args = args
        self.kwargs = kwargs
        drf_req = self.initialize_request(request, *args, **kwargs)
        self.request = drf_req
        self.headers = self.default_response_headers
        try:
            self.initial(drf_req, *args, **kwargs)
            prepared = self._prepare_ask(drf_req.user, str(kwargs["code"]), drf_req.data)
        except Exception as exc:
            return self._render(drf_req, self.handle_exception(exc), *args, **kwargs)
        if isinstance(prepared, service.Outcome):
            return self._render(drf_req, _response(prepared), *args, **kwargs)
        return drf_req, prepared

    @staticmethod
    def _prepare_ask(user: Any, code: str, payload: Any) -> service.Prepared | service.Outcome:
        student, section, topic = approved_membership_topic(user, code)
        data = _AskIn(data=payload)
        data.is_valid(raise_exception=True)
        ask = data.validated_data
        return service.prepare(
            student,
            section,
            topic,
            ask["question"],
            ask["code"],
            step=ask["step"],
            check=ask["check"],
        )

    def _render(
        self, drf_request: Request, response: Response, *args: Any, **kwargs: Any
    ) -> HttpResponseBase:
        finalized = self.finalize_response(drf_request, response, *args, **kwargs)
        if hasattr(finalized, "render"):
            finalized.render()
        self.response = finalized
        return finalized

    @extend_schema(
        request=_AskIn,
        responses={
            200: AnswerOut,
            403: OpenApiResponse(
                ErrorOut,
                description="AI o'chiq (`ai_disabled`), nazorat rejimi (`ai_proctored`) "
                "yoki guruh a'zosi emas",
            ),
            429: OpenApiResponse(
                LimitOut,
                description="Oldingi savol javobi kutilmoqda (`ai_busy`), yurak tugadi "
                "(`ai_no_hearts`) yoki kunlik limit tugadi (`ai_daily_limit`, `ai_total_limit`)",
            ),
            503: OpenApiResponse(ErrorOut, description="AI javob bermadi"),
        },
        summary="Ustoz-AI savoli",
    )
    def post(self, request: Request, code: str) -> Response:
        # Sinxron DRF / OpenAPI sxemasi uchun; HTTP so'rovlar `as_view` async yo'lidan o'tadi.
        prepared = self._prepare_ask(request.user, code, request.data)
        if isinstance(prepared, service.Outcome):
            return _response(prepared)
        return _response(service.answer_sync(prepared))


# --- O'qituvchi: murojaatlar logi (AI-06) ----------------------------------------------------


class _LogItem(serializers.ModelSerializer[TutorRequest]):
    topic = serializers.CharField(source="topic.code")

    class Meta:
        model = TutorRequest
        fields = (
            "id",
            "topic",
            "mode",
            "question",
            "answer",
            "outcome",
            "leak_score",
            "leak_blocked",
            "step_key",
            "help_level",
            "created_at",
        )
        read_only_fields = fields


class _LogPagination(CursorPagination):
    ordering = ("-created_at", "-id")
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 200


@extend_schema(
    parameters=[OpenApiParameter("topic", str, required=False, description="Mavzu kodi, M01")],
    summary="Talabaning AI murojaatlari logi (o'qituvchi)",
)
class TutorLogView(generics.ListAPIView[TutorRequest]):
    """AI-06: o'z guruhi (yoki admin) — tasdiqlangan a'zoning shu guruhdagi murojaatlari."""

    serializer_class = _LogItem
    permission_classes = STAFF_OR_INSTRUCTOR
    pagination_class = _LogPagination

    def get_queryset(self) -> QuerySet[TutorRequest]:
        section_id = visible_section_id(self.request.user, self.kwargs["section_id"])
        student_id = self.kwargs["student_id"]
        if (
            not Membership.objects.approved()
            .filter(section_id=section_id, student_id=student_id)
            .exists()
        ):
            raise NotFound
        rows = TutorRequest.objects.filter(
            section_id=section_id, student_id=student_id
        ).select_related("topic")
        topic = self.request.query_params.get("topic")
        if topic:
            rows = rows.filter(topic__code=topic)
        return rows
