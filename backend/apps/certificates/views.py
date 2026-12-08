"""GRD-05 (#306): talabaning o'z sertifikatlari — ro'yxat va PDF.

- `GET /api/me/certificates` — o'z sertifikatlari (bekor qilinganlari ham, belgi bilan);
- `GET /api/me/certificates/{number}.pdf` — PDF (bekor qilingan yoki begona raqam — bir xil 404).
Faqat talaba roli; URL'dagi raqam doim `student=request.user` bilan birga qidiriladi (IDOR).
PDF yaratish CPU talab qiladi — `CERTIFICATE_DOWNLOAD_RATE` (talaba bo'yicha, default 30/hour).
"""

from __future__ import annotations

from typing import Any

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.certificates import pdf
from apps.certificates.models import Certificate
from config.api import UserSettingThrottle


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
