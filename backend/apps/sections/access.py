"""Kirish qoidalari servisi (SEC-05, ARX-08): view'lar va WS consumer'lar uchun umumiy yordamchilar.

- `can_access_course` — tasdiqlangan a'zo kursga avtomatik yozilgan, alohida obuna yo'q.
- `visible_sections` — foydalanuvchi ko'ra oladigan guruhlar (obyekt darajasidagi qoida, #416).
- `visible_section` — ko'rinadigan guruh (kursi bilan) yoki 404 (#635: avval
  `grading.views_gradebook._section`).
- `visible_section_id` — guruh ko'rinmasa 404 (begona guruh borligi oshkor bo'lmaydi; #635: avval
  `member_views._visible_section_id` edi, 13 ta boshqa modul uni import qilardi).
- `approved_membership_topic` — talabaning tasdiqlangan guruhi va o'z kursidagi mavzu (#556: avval
  `labs.views._student_context` edi, 4 ta boshqa ilova view'i uni import qilardi). Qat'iy
  ketma-ketlik (ACC-13, #571) qulfi ham shu yerda: `labs/{code}/*` talaba endpoint'lari
  bitta joydan.
- `approved_section` — talabaning tasdiqlangan guruhi yoki 403.
"""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from rest_framework.exceptions import NotAuthenticated, NotFound, PermissionDenied

from apps.accounts.models import Role, User
from apps.courses.models import Course, Topic
from apps.sections.models import Membership, Section
from apps.sections.sequence import Stage, ensure_unlocked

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


def visible_section(user: Any, section_id: int) -> Section:
    """Ko'rinadigan guruh (`course` bilan, bitta so'rov) yoki 404 (IDOR)."""
    section = visible_sections(user).select_related("course").filter(pk=section_id).first()
    if section is None:
        raise NotFound
    return section


def visible_section_id(user: Any, section_id: int) -> int:
    """`section_id` foydalanuvchiga ko'rinsa — o'zini qaytaradi, aks holda 404 (IDOR)."""
    if not visible_sections(user).filter(pk=section_id).exists():
        raise NotFound
    return section_id


def approved_section(user: User) -> Section:
    """Talabaning tasdiqlangan guruhi (`course` bilan) yoki 403 (`PermissionDenied`)."""
    membership = (
        Membership.objects.approved().filter(student=user).select_related("section__course").first()
    )
    if membership is None:
        raise PermissionDenied(NOT_MEMBER)
    return membership.section


def approved_membership_topic(
    user: Any, code: str, *, stage: Stage = Stage.LAB
) -> tuple[User, Section, Topic]:
    """Talaba, uning tasdiqlangan guruhi va shu guruh kursidagi `code` mavzusi.

    A'zo emas — 403 (`PermissionDenied`); begona kursning yoki mavjud bo'lmagan mavzu — 404 (IDOR:
    boshqa kurs mavzusi borligi oshkor bo'lmaydi). Guruhda qat'iy ketma-ketlik yoqilgan va `stage`
    yopiq — 403 `sequence_locked` (ACC-13). Chaqiruvchi view `IsStudent` bilan himoyalangan.
    """
    if not (isinstance(user, User) and user.is_authenticated and user.is_active):
        raise NotAuthenticated
    section = approved_section(user)
    topic = Topic.objects.filter(course_id=section.course_id, code=code).first()
    if topic is None:
        raise NotFound
    ensure_unlocked(user, section, topic, stage)
    return user, section, topic


def ensure_topic_unlocked(user: User, topic: Topic, stage: Stage) -> None:
    """ACC-13: kurs orqali keladigan endpoint'lar (ma'ruza, test) uchun qulf — faqat talabaga.

    Qat'iy ketma-ketlik yoqilmagan guruhda qo'shimcha ish yo'q (bitta indeksli so'rov). Xodim
    (o'qituvchi, admin) ma'ruzani doim ko'radi; ko'rib chiqish rejimi (AGR-10) — alohida
    endpoint'lar.
    """
    if user.role != Role.STUDENT:
        return
    membership = (
        Membership.objects.approved()
        .filter(student=user, section__strict_sequence=True, section__course_id=topic.course_id)
        .select_related("section")
        .first()
    )
    if membership is not None:
        ensure_unlocked(user, membership.section, topic, stage)
