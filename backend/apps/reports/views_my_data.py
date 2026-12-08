"""RPT-05 (#313): "Mening ma'lumotlarim" API — faqat o'z ma'lumotlari (`apps.reports.my_data`).

- `GET /api/me/data` — ko'rish: har ro'yxatdan oxirgi yozuvlar va jami soni (kod, daftarsiz);
- `GET /api/me/data/export` — to'liq JSON fayl (`Content-Disposition: attachment`), kod va
  daftarlar bilan; tezlik cheklovi `MY_DATA_EXPORT_RATE` (foydalanuvchi bo'yicha, default 10/hour).
Ikkalasida ham URL'da id yo'q (IDOR yo'li yo'q) va `Cache-Control: no-store` (shaxsiy ma'lumot).
"""

from __future__ import annotations

import logging
from typing import Any

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.chat.models import MessageScope
from apps.courses.models import AiMode
from apps.grading.models import SubmissionPolicy, SubmissionStatus, Understanding, WorkKind
from apps.grading.views_score import ScoreOut
from apps.labs.models import LabEventKind
from apps.monitoring.models import ActivityKind
from apps.reports import my_data
from apps.sections.models import MembershipStatus
from apps.tutor.models import TutorOutcome
from config.api import UserSettingThrottle

logger = logging.getLogger(__name__)

S = serializers.Serializer


def _dt(**kwargs: Any) -> serializers.DateTimeField:
    return serializers.DateTimeField(**kwargs)


def _listing(name: str, item: type[S[Any]]) -> type[S[Any]]:
    """`{"total": N, "items": [...]}` — har ro'yxatga alohida komponent (yangi maydonlar)."""
    return type(
        name,
        (serializers.Serializer,),
        {"total": serializers.IntegerField(), "items": item(many=True)},
    )


class MyDataMeta(S[Any]):
    format_version = serializers.IntegerField()
    generated_at = _dt()
    complete = serializers.BooleanField(help_text="true — to'liq eksport, false — ko'rish")
    view_limit = serializers.IntegerField(allow_null=True)


class MyDataAccount(S[Any]):
    hemis_id = serializers.CharField()
    full_name = serializers.CharField()
    role = serializers.ChoiceField(choices=Role.choices)
    direction = serializers.CharField(allow_null=True)
    date_joined = _dt()
    last_login = _dt(allow_null=True)


class MyDataProfile(S[Any]):
    bio = serializers.CharField(allow_blank=True)
    email = serializers.CharField(allow_blank=True)
    phone = serializers.CharField(allow_blank=True)
    photo_url = serializers.CharField(allow_null=True)


class MyDataConsent(S[Any]):
    policy_version = serializers.CharField()
    accepted_at = _dt()


class MyDataMembership(S[Any]):
    section = serializers.CharField()
    course = serializers.CharField()
    status = serializers.ChoiceField(choices=MembershipStatus.choices)
    requested_at = _dt()
    decided_at = _dt(allow_null=True)


class MyDataFinalGrade(S[Any]):
    course = serializers.CharField()
    section = serializers.CharField()
    recommended_score = serializers.CharField(allow_null=True)
    confirmed_score = serializers.CharField(allow_null=True)
    reason = serializers.CharField(allow_blank=True)
    confirmed_at = _dt(allow_null=True)


class MyDataQuiz(S[Any]):
    topic = serializers.CharField()
    number = serializers.IntegerField()
    started_at = _dt()
    submitted_at = _dt(allow_null=True)
    score = serializers.IntegerField(allow_null=True)
    max_score = serializers.IntegerField()


class MyDataSubmission(S[Any]):
    assignment = serializers.CharField()
    title = serializers.CharField()
    kind = serializers.ChoiceField(choices=WorkKind.values)
    status = serializers.ChoiceField(choices=SubmissionStatus.values)
    score = serializers.IntegerField(allow_null=True)
    final_score = serializers.CharField(allow_null=True)
    penalty_percent = serializers.IntegerField(allow_null=True)
    policy = serializers.ChoiceField(choices=SubmissionPolicy.values)
    understanding = serializers.ChoiceField(choices=Understanding.values)
    created_at = _dt()
    finished_at = _dt(allow_null=True)
    code = serializers.CharField(required=False, help_text="Faqat eksportda")


class MyDataSession(S[Any]):
    id = serializers.IntegerField()
    started_at = _dt()
    last_seen_at = _dt()
    ended_at = _dt(allow_null=True)
    online_seconds = serializers.IntegerField()
    ip = serializers.CharField(allow_null=True)
    device = serializers.CharField(allow_blank=True)
    browser = serializers.CharField(allow_blank=True)
    os = serializers.CharField(allow_blank=True)


class MyDataEvent(S[Any]):
    kind = serializers.ChoiceField(choices=ActivityKind.values)
    path = serializers.CharField(allow_blank=True)
    session_id = serializers.IntegerField(allow_null=True)
    at = _dt()


class MyDataLabEvent(S[Any]):
    topic = serializers.CharField()
    kind = serializers.ChoiceField(choices=LabEventKind.values)
    size = serializers.IntegerField()
    cell = serializers.CharField(allow_blank=True)
    at = _dt()


class MyDataLabWork(S[Any]):
    section = serializers.CharField()
    topic = serializers.CharField()
    version = serializers.IntegerField()
    saved_at = _dt()
    notebook = serializers.JSONField(required=False, help_text="Faqat eksportda")


class MyDataDatasetWork(S[Any]):
    dataset = serializers.CharField()
    version = serializers.IntegerField()
    saved_at = _dt()
    notebook = serializers.JSONField(required=False, help_text="Faqat eksportda")


class MyDataChatMessage(S[Any]):
    section = serializers.CharField()
    scope = serializers.ChoiceField(choices=MessageScope.values)
    topic = serializers.CharField(allow_null=True)
    text = serializers.CharField(allow_blank=True)
    has_image = serializers.BooleanField()
    created_at = _dt()
    deleted_at = _dt(allow_null=True)


class MyDataInstructorMessage(S[Any]):
    section = serializers.CharField()
    topic = serializers.CharField(allow_null=True)
    text = serializers.CharField()
    created_at = _dt()


class MyDataTutorRequest(S[Any]):
    topic = serializers.CharField(allow_null=True)
    mode = serializers.ChoiceField(choices=AiMode.values)
    question = serializers.CharField(allow_blank=True)
    answer = serializers.CharField(allow_blank=True)
    outcome = serializers.ChoiceField(choices=TutorOutcome.choices)
    created_at = _dt()


class MyDataResults(S[Any]):
    score = type(ScoreOut)(allow_null=True)  # `/api/me/score` bilan bir komponent
    final_grades = _listing("MyDataFinalGrades", MyDataFinalGrade)()
    quizzes = _listing("MyDataQuizzes", MyDataQuiz)()
    submissions = _listing("MyDataSubmissions", MyDataSubmission)()


class MyDataActivity(S[Any]):
    sessions = _listing("MyDataSessions", MyDataSession)()
    events = _listing("MyDataEvents", MyDataEvent)()
    lab_events = _listing("MyDataLabEvents", MyDataLabEvent)()


class MyDataSerializer(S[Any]):
    export = MyDataMeta()
    account = MyDataAccount()
    profile = MyDataProfile()
    consents = _listing("MyDataConsents", MyDataConsent)()
    memberships = _listing("MyDataMemberships", MyDataMembership)()
    results = MyDataResults()
    activity = MyDataActivity()
    lab_works = _listing("MyDataLabWorks", MyDataLabWork)()
    dataset_works = _listing("MyDataDatasetWorks", MyDataDatasetWork)()
    chat_messages = _listing("MyDataChatMessages", MyDataChatMessage)()
    instructor_messages = _listing("MyDataInstructorMessages", MyDataInstructorMessage)()
    tutor_requests = _listing("MyDataTutorRequests", MyDataTutorRequest)()


class MyDataExportThrottle(UserSettingThrottle):
    scope = "my-data-export"
    setting_name = "MY_DATA_EXPORT_RATE"


def _user(request: Request) -> User:
    user = request.user
    assert isinstance(user, User)  # IsAuthenticated kafolatlaydi  # noqa: S101
    return user


class MyDataView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(responses={200: MyDataSerializer}, summary="Mening ma'lumotlarim (RPT-05)")
    def get(self, request: Request) -> Response:
        response = Response(my_data.build(_user(request), full=False))
        response["Cache-Control"] = "no-store"
        return response


class MyDataExportView(APIView):
    permission_classes = (IsAuthenticated,)
    throttle_classes = (MyDataExportThrottle,)

    @extend_schema(
        responses={200: MyDataSerializer},
        summary="Mening ma'lumotlarim — to'liq JSON fayl (RPT-05)",
    )
    def get(self, request: Request) -> Response:
        user = _user(request)
        data = my_data.build(user, full=True)
        logger.info("my_data.exported", extra={"user_id": user.pk})
        response = Response(data)
        stamp = timezone.localdate().isoformat()
        response["Content-Disposition"] = f'attachment; filename="mlab-malumotlarim-{stamp}.json"'
        response["Cache-Control"] = "no-store"
        return response
