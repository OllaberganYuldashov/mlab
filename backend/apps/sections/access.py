"""Kirish qoidalari servisi (SEC-05, ARX-08): view'lar va WS consumer'lar uchun umumiy yordamchilar.

- `can_access_course` — tasdiqlangan a'zo kursga avtomatik yozilgan, alohida obuna yo'q.
- `visible_sections` — foydalanuvchi ko'ra oladigan guruhlar (obyekt darajasidagi qoida, #416).
- `approved_membership_topic` — talabaning tasdiqlangan guruhi va o'z kursidagi mavzu (#556: avval
  `labs.views._student_context` edi, 4 ta boshqa ilova view'i uni import qilardi).
"""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.accounts.models import Role, User
from apps.courses.models import Course, Topic
from apps.sections.models import Membership, Section

NOT_MEMBER = "Siz hali tasdiqlangan guruh a'zosi emassiz."


def can_access_course(user: User, course: Course) -> bool:
    if not user.is_active:
        return False
    if user.role in (Role.ADMIN, Role.SUPER_ADMIN):
        return True
    if user.role == Role.INSTRUCTOR:
        return Section.objects.filter(instructor=user, course=course).exists()
    return Membership.objects.approved().filter(student=user, section__course=course).exists()


def visible_sections(user: User) -> QuerySet[Section]:
    """Foydalanuvchi ko'ra oladigan guruhlar — yengil ko'rinish tekshiruvi (JOIN va COUNT yo'q).

    Obyekt darajasidagi qoida bitta joyda: har endpoint va WS ulanish shu yerdan (#416).
    """
    qs = Section.objects.all()
    if user.role == Role.INSTRUCTOR:
        return qs.filter(instructor=user)
    if user.role in (Role.ADMIN, Role.SUPER_ADMIN):
        return qs
    return qs.none()


def approved_membership_topic(user: Any, code: str) -> tuple[User, Section, Topic]:
    """Talaba, uning tasdiqlangan guruhi va shu guruh kursidagi `code` mavzusi.

    A'zo emas — 403 (`PermissionDenied`); begona kursning yoki mavjud bo'lmagan mavzu — 404 (IDOR:
    boshqa kurs mavzusi borligi oshkor bo'lmaydi). Chaqiruvchi view `IsStudent` bilan himoyalangan.
    """
    assert isinstance(user, User)  # IsStudent kafolatlaydi  # noqa: S101
    membership = (
        Membership.objects.approved().filter(student=user).select_related("section__course").first()
    )
    if membership is None:
        raise PermissionDenied(NOT_MEMBER)
    topic = Topic.objects.filter(course_id=membership.section.course_id, code=code).first()
    if topic is None:
        raise NotFound
    return user, membership.section, topic
