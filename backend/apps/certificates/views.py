"""GRD-05 (#306): talabaning o'z sertifikatlari — ro'yxat va PDF; GRD-06 (#307) — tekshirish.

- `GET /api/me/certificates` — o'z sertifikatlari (bekor qilinganlari ham, belgi bilan);
- `GET /api/me/certificates/{number}.pdf` — PDF (bekor qilingan yoki begona raqam — bir xil 404).
Faqat talaba roli; URL'dagi raqam doim `student=request.user` bilan birga qidiriladi (IDOR).
PDF yaratish CPU talab qiladi — `CERTIFICATE_DOWNLOAD_RATE` (talaba bo'yicha, default 30/hour).
- `GET /api/certificates/verify/{token}` — QR havolasi (`/verify/<token>` sahifasi) uchun
  ochiq javob.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from django.conf import settings
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.net import client_ip
from apps.accounts.permissions import IsStudent
from apps.certificates import pdf
from apps.certificates.models import Certificate
from config.api import UserSettingThrottle

logger = logging.getLogger(__name__)


class CertificateOut(serializers.Serializer[Any]):
    number = serializers.CharField()
    course = serializers.CharField(source="course_title")
    score = serializers.DecimalField(max_digits=5, decimal_places=2)
    issued_at = serializers.DateTimeField()
    revoked = serializers.SerializerMethodField()
    pdf_url = serializers.SerializerMethodField()
    verify_url = serializers.SerializerMethodField()

    def get_revoked(self, obj: Certificate) -> bool:
        return obj.revoked_at is not None

    def get_pdf_url(self, obj: Certificate) -> str:
        return f"/api/me/certificates/{obj.number}.pdf"

    def get_verify_url(self, obj: Certificate) -> str:
        request: Request = self.context["request"]
        return request.build_absolute_uri(pdf.verify_path(obj))


class CertificateDownloadThrottle(UserSettingThrottle):
    scope = "certificate-download"
    setting_name = "CERTIFICATE_DOWNLOAD_RATE"


def _student(request: Request) -> User:
    user = request.user
    assert isinstance(user, User)  # IsStudent kafolatlaydi  # noqa: S101
    return user


class MyCertificatesView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(responses={200: CertificateOut(many=True)}, summary="Mening sertifikatlarim")
    def get(self, request: Request) -> Response:
        certs = Certificate.objects.filter(student=_student(request)).order_by("-issued_at", "-id")
        data: Any = CertificateOut(certs, many=True, context={"request": request}).data
        return Response(data)


class MyCertificatePdfView(APIView):
    permission_classes = (IsStudent,)
    throttle_classes = (CertificateDownloadThrottle,)

    @extend_schema(
        responses={
            (200, "application/pdf"): OpenApiResponse(OpenApiTypes.BINARY, description="PDF fayl")
        },
        summary="Sertifikat PDF (GRD-05)",
    )
    def get(self, request: Request, number: str) -> HttpResponse:
        cert = Certificate.objects.filter(
            student=_student(request), number=number, revoked_at__isnull=True
        ).first()
        if cert is None:
            raise NotFound
        data = pdf.render(cert, request.build_absolute_uri(pdf.verify_path(cert)))
        response = HttpResponse(data, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="sertifikat-{cert.number}.pdf"'
        response["Cache-Control"] = "no-store"
        return response


# `secrets.token_urlsafe(24)` = 32 belgi; boshqa shakl bazaga so'rovsiz 404.
_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{32,64}")


class CertificateVerifyOut(serializers.Serializer[Any]):
    """Ochiq javob: Hemis ID, ball va bekor qilish sababi ataylab yo'q (GRD-06, minimal oshkor)."""

    status = serializers.ChoiceField(choices=["valid", "revoked"])
    number = serializers.CharField()
    full_name = serializers.CharField()
    course = serializers.CharField(source="course_title")
    instructor = serializers.CharField(source="instructor_name")
    issued_at = serializers.DateTimeField()
    revoked_at = serializers.DateTimeField(allow_null=True)


class CertificateVerifyThrottle(SimpleRateThrottle):
    """IP bo'yicha (kalit 192 bit — taxmin qilib bo'lmaydi; cheklov — ortiqcha yukdan himoya)."""

    scope = "certificate-verify"

    def get_rate(self) -> str:
        return str(settings.CERTIFICATE_VERIFY_RATE)

    def get_cache_key(self, request: Request, view: APIView) -> str:
        return self.cache_format % {"scope": self.scope, "ident": client_ip(request)}


class CertificateVerifyView(APIView):
    """Autentifikatsiyasiz (GRD-06): sessiya o'qilmaydi — kirgan foydalanuvchiga ham shu javob."""

    authentication_classes = ()
    permission_classes = (AllowAny,)
    throttle_classes = (CertificateVerifyThrottle,)

    @extend_schema(
        responses={200: CertificateVerifyOut, 404: OpenApiResponse(description="Topilmadi")},
        summary="Sertifikatni tekshirish (GRD-06, ochiq)",
    )
    def get(self, request: Request, token: str) -> Response:
        cert = (
            Certificate.objects.filter(token=token).first() if _TOKEN_RE.fullmatch(token) else None
        )
        # Kalit logga yozilmaydi (yo'l ham `safe_path` bilan yashiriladi).
        logger.info(
            "certificate.verify",
            extra={
                "certificate_id": cert.pk if cert else None,
                "result": "not_found" if cert is None else "found",
            },
        )
        if cert is None:
            raise NotFound
        data: Any = CertificateVerifyOut(
            {
                "status": "valid" if cert.revoked_at is None else "revoked",
                "number": cert.number,
                "full_name": cert.full_name,
                "course_title": cert.course_title,
                "instructor_name": cert.instructor_name,
                "issued_at": cert.issued_at,
                "revoked_at": cert.revoked_at,
            }
        ).data
        response = Response(data)
        response["Cache-Control"] = "no-store"  # bekor qilish darhol ko'rinsin
        response["X-Robots-Tag"] = "noindex"
        return response
