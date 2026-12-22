"""GRD-05 (#306): sertifikat berish — idempotent (talaba + kurs uchun bitta faol); GRD-07 (#307).

Bekor qilish — `revoke` (audit bilan, qaytarib bo'lmaydi). Bekor qilingandan keyin ≥ 90 qayta
tasdiqlansa — yangi raqamli sertifikat (#560). Har berish auditga yoziladi (#747). Baho 90 dan
pastga tushsa sertifikat avtomatik bekor qilinmaydi: o'qituvchi `below_threshold` ogohlantirishini
ko'radi, qarorni admin qiladi.

Qayta tasdiqlashda faol sertifikat o'zgartirilmaydi (berilgan hujjat, ball muzlatilgan).
Raqam tasodifiy (Crockford base32, 8 belgi ≈ 40 bit): tartib raqami emas — berilgan sertifikatlar
sonini oshkor qilmaydi. To'qnashuv ehtimoli juda kichik, lekin noyob indeks bor — qayta urinish.
"""

from __future__ import annotations

import logging
import secrets
from collections.abc import Iterable
from typing import TYPE_CHECKING

from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef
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
BELOW_THRESHOLD = "below_threshold"  # #560: faol sertifikat bor, tasdiqlangan baho < 90


def new_number(year: int) -> str:
    return f"MLAB-{year}-" + "".join(secrets.choice(ALPHABET) for _ in range(8))


def issue_if_eligible(grade: FinalGrade) -> Certificate | None:
    """Tasdiqlangan ball ≥ 90 bo'lsa sertifikat (faoli bo'lsa — o'sha); aks holda `None`."""
    if grade.confirmed_score < MIN_SCORE:
        if below_threshold(grade.course_id, [grade.student_id]):
            logger.warning(
                "certificate.below_threshold",
                extra={"student_id": grade.student_id, "course_id": grade.course_id},
            )
        return None
    existing = Certificate.objects.filter(
        student_id=grade.student_id, course_id=grade.course_id, revoked_at__isnull=True
    )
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
                # Shu tranzaksiyada: parallel tasdiqlashda yutqazgan INSERT izsiz qaytariladi.
                reissued = (
                    Certificate.objects.filter(
                        student_id=grade.student_id, course_id=grade.course_id
                    )
                    .exclude(pk=cert.pk)
                    .exists()
                )
                record(
                    Action.CERTIFICATE_ISSUED,
                    actor=grade.confirmed_by,
                    target=cert,
                    before={"previously_revoked": reissued},
                    after={
                        "issued": True,
                        "score": str(cert.score),
                        "student_id": grade.student_id,
                        "course_id": grade.course_id,
                        "section_id": grade.section_id,
                    },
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


def below_threshold(course_id: int, student_ids: Iterable[int]) -> set[int]:
    """#560: faol sertifikati bor, lekin tasdiqlangan bahosi < 90 talabalar (bitta so'rov)."""
    low_grade = FinalGrade.objects.filter(
        student_id=OuterRef("student_id"),
        course_id=OuterRef("course_id"),
        confirmed_score__lt=MIN_SCORE,
    )
    return set(
        Certificate.objects.filter(
            course_id=course_id, student_id__in=list(student_ids), revoked_at__isnull=True
        )
        .filter(Exists(low_grade))
        .values_list("student_id", flat=True)
    )


def certificate_warning(course_id: int, student_id: int) -> str | None:
    return BELOW_THRESHOLD if below_threshold(course_id, [student_id]) else None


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
