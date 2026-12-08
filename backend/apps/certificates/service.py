"""GRD-05 (#306): sertifikat berish — idempotent (talaba + kurs uchun bitta yozuv); GRD-07 (#307).

Bekor qilish — `revoke` (audit bilan, qaytarib bo'lmaydi).

Qayta tasdiqlashda yangi sertifikat yaratilmaydi va mavjudi o'zgartirilmaydi (berilgan hujjat).
Raqam tasodifiy (Crockford base32, 8 belgi ≈ 40 bit): tartib raqami emas — berilgan sertifikatlar
sonini oshkor qilmaydi. To'qnashuv ehtimoli juda kichik, lekin noyob indeks bor — qayta urinish.
"""

from __future__ import annotations

import logging
import secrets
from typing import TYPE_CHECKING

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.audit import record, text_digest
from apps.audit.models import Action
from apps.certificates.models import MIN_SCORE, Certificate
from apps.grading.models import FinalGrade

if TYPE_CHECKING:
    from apps.accounts.models import User

logger = logging.getLogger(__name__)

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford: I, L, O, U yo'q
NUMBER_ATTEMPTS = 3
REVOKE_REASON_MAX = 500  # `Certificate.revoke_reason` max_length


def new_number(year: int) -> str:
    return f"MLAB-{year}-" + "".join(secrets.choice(ALPHABET) for _ in range(8))


def issue_if_eligible(grade: FinalGrade) -> Certificate | None:
    """Tasdiqlangan ball ≥ 90 bo'lsa sertifikat (mavjud bo'lsa — o'sha); aks holda `None`."""
    if grade.confirmed_score < MIN_SCORE:
        return None
    existing = Certificate.objects.filter(student_id=grade.student_id, course_id=grade.course_id)
    found = existing.first()
    if found is not None:
        return found
    now = timezone.now()
    for attempt in range(NUMBER_ATTEMPTS):
        try:
            with transaction.atomic():
                cert = Certificate.objects.create(
                    student_id=grade.student_id,
                    course_id=grade.course_id,
                    section_id=grade.section_id,
                    number=new_number(now.year),
                    token=secrets.token_urlsafe(24),
                    score=grade.confirmed_score,
                    full_name=grade.student.full_name,
                    course_title=grade.course.title,
                    instructor_name=grade.section.instructor.full_name,
                    issued_at=now,
                )
        except IntegrityError:
            found = existing.first()  # parallel tasdiqlash allaqachon yaratgan
            if found is not None:
                return found
            if attempt == NUMBER_ATTEMPTS - 1:
                raise
            continue
        logger.info(
            "certificate.issued",
            extra={"certificate_id": cert.pk, "student_id": grade.student_id},
        )
        return cert
    return None  # pragma: no cover — sikl yuqorida qaytadi yoki xato ko'taradi


class AlreadyRevokedError(Exception):
    """Sertifikat allaqachon bekor qilingan (sana va sabab o'zgarmaydi)."""


def revoke(certificate_id: int, *, actor: User, reason: str) -> Certificate:
    """GRD-07 (#307): sertifikatni bekor qiladi — qaytarib bo'lmaydi, audit bilan.

    Qator bloklanadi (`select_for_update`): ikki admin bir vaqtda bossa, ikkinchisi
    `AlreadyRevokedError` oladi va audit yozuvi takrorlanmaydi. Sabab matni audit'ga tushmaydi
    (shaxsiy tafsilot bo'lishi mumkin) — faqat uzunlik va xesh; matnning o'zi sertifikat qatorida.
    Ruxsat (admin va super admin) chaqiruvchida — Django Admin `CertificateAdmin`.
    """
    reason = reason.strip()
    if not reason:
        raise ValueError("Bekor qilish sababi majburiy.")
    if len(reason) > REVOKE_REASON_MAX:
        raise ValueError(f"Bekor qilish sababi {REVOKE_REASON_MAX} belgidan oshmasin.")
    with transaction.atomic():
        cert = Certificate.objects.select_for_update().get(pk=certificate_id)
        if cert.revoked_at is not None:
            raise AlreadyRevokedError(cert.number)
        cert.revoked_at = timezone.now()
        cert.revoke_reason = reason
        cert.save(update_fields=["revoked_at", "revoke_reason"])
        record(
            Action.CERTIFICATE_REVOKED,
            actor=actor,
            target=cert,
            before={"revoked": False},
            after={"revoked": True, **text_digest(reason)},
        )
    logger.info("certificate.revoked", extra={"certificate_id": cert.pk, "actor_id": actor.pk})
    return cert
