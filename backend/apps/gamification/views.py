"""Mening XP'im (GAM-01, #576; GAM-02/03, #577): `GET /api/me/xp` — jami, bugungi, kunlik chegaradan
qolgani, daraja va ML unvoni, nishonlar (hammasi; olinmaganida `awarded_at` = null).

Faqat talaba va faqat o'zi (URL'da ID yo'q — IDOR yo'q). XP yozadigan endpoint yo'q (ADR-0013).
"""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent
from apps.gamification import service
from apps.gamification.schema import XpOut


class MyXpView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(
        responses={200: XpOut}, summary="Mening XP'im, darajam va nishonlarim (GAM-01..03)"
    )
    def get(self, request: Request) -> Response:
        assert request.user.pk is not None  # IsStudent kafolatlaydi  # noqa: S101
        return Response(service.profile(request.user.pk).as_dict())
