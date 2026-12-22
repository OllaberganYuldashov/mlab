"""RPT-05 (#313): "Mening ma'lumotlarim" API — faqat o'z ma'lumotlari (`apps.reports.my_data`).

`GET /api/me/data` — 5 bo'lim (profil, a'zolik, ballar, faollik, sertifikat); har ro'yxatdan oxirgi
yozuvlar va jami soni. JSON eksport yo'q (egasining 2026-12-10 qarori). URL'da id yo'q (IDOR yo'li
yo'q) va `Cache-Control: no-store` (shaxsiy ma'lumot).
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.accounts.permissions import authed_user
from apps.grading.models import SubmissionPolicy, SubmissionStatus, Understanding, WorkKind
from apps.grading.score_schema import ScoreOut
from apps.labs.models import LabEventKind
from apps.monitoring.models import ActivityKind, PresenceKind
from apps.reports import my_data
from apps.sections.models import MembershipStatus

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


class MyDataAccount(S[Any]):
    hemis_id = serializers.CharField()
    full_name = serializers.CharField()
    role = serializers.ChoiceField(choices=Role.choices)
    direction = serializers.CharField(allow_null=True)
    date_joined = _dt()
    last_login = _dt(allow_null=True)


class MyDataContacts(S[Any]):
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


class MyDataScores(S[Any]):
    score = type(ScoreOut)(allow_null=True)  # `/api/me/score` bilan bir komponent
    final_grades = _listing("MyDataFinalGrades", MyDataFinalGrade)()
    quizzes = _listing("MyDataQuizzes", MyDataQuiz)()
    submissions = _listing("MyDataSubmissions", MyDataSubmission)()


class MyDataActiveTime(S[Any]):
    day = serializers.DateField()
    topic = serializers.CharField(allow_null=True)
    kind = serializers.ChoiceField(choices=PresenceKind.values)
    seconds = serializers.IntegerField()


class MyDataActivity(S[Any]):
    sessions = _listing("MyDataSessions", MyDataSession)()
    events = _listing("MyDataEvents", MyDataEvent)()
    lab_events = _listing("MyDataLabEvents", MyDataLabEvent)()
    active_time = _listing("MyDataActiveTimes", MyDataActiveTime)()


class MyDataCertificate(S[Any]):
    number = serializers.CharField()
    course = serializers.CharField()
    score = serializers.CharField()
    issued_at = _dt()
    revoked_at = _dt(allow_null=True)


class MyDataProfile(S[Any]):
    account = MyDataAccount()
    contacts = MyDataContacts()
    consents = _listing("MyDataConsents", MyDataConsent)()


class MyDataSerializer(S[Any]):
    """Aynan 5 bo'lim (SRS RPT-05 v2.2)."""

    profile = MyDataProfile()
    membership = _listing("MyDataMemberships", MyDataMembership)()
    scores = MyDataScores()
    activity = MyDataActivity()
    certificates = _listing("MyDataCertificates", MyDataCertificate)()


class MyDataView(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(responses={200: MyDataSerializer}, summary="Mening ma'lumotlarim (RPT-05)")
    def get(self, request: Request) -> Response:
        response = Response(my_data.build(authed_user(request)))
        response["Cache-Control"] = "no-store"
        return response
