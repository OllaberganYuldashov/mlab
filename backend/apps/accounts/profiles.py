"""AUTH-09 (#365): profil qoidalari — kim nimani ko'radi, rasm qayta kodlash, rasm URL'i.

Ko'rish (CLAUDE.md 5.6, SRS 7):
- to'liq profil (bio, email, telefon): o'zi, admin/super admin, talabani o'qitadigan o'qituvchi;
- faqat ism va rasm (chatda): shu guruhning tasdiqlangan a'zolari va guruh o'qituvchisi.
Ruxsat bo'lmasa endpoint 404 qaytaradi (obyekt mavjudligi oshkor qilinmaydi).
Profil ma'lumotlari AI tutor kontekstiga qo'shilmaydi (AI-04).
"""

from __future__ import annotations

import secrets
from typing import Any

from apps.accounts.models import (
    PROFILE_PHOTO_MAX_BYTES,
    STAFF_ROLES,
    ProfilePhoto,
    Role,
    User,
)
from apps.accounts.policies import instructor_teaches
from config.images import ProcessedImage, reencode_image

PROFILE_PHOTO_MAX_DIM = 512  # avatar uchun yetarli; bazada joy va trafikni tejaydi
PHOTO_URL_PREFIX = "/api/profile-photos/"


def new_photo_token() -> str:
    return secrets.token_urlsafe(32)  # 43 belgi, 256 bit


def process_profile_photo(uploaded: Any) -> ProcessedImage:
    return reencode_image(uploaded, max_bytes=PROFILE_PHOTO_MAX_BYTES, fit=PROFILE_PHOTO_MAX_DIM)


def photo_url(user: User) -> str | None:
    """Rasm URL'i: `select_related("profile_photo")` bo'lsa so'rovsiz, aks holda faqat token."""
    if "profile_photo" in user._state.fields_cache:
        photo: ProfilePhoto | None = user._state.fields_cache["profile_photo"]
        token = photo.token if photo is not None else None
    else:
        token = ProfilePhoto.objects.filter(user_id=user.pk).values_list("token", flat=True).first()
    return f"{PHOTO_URL_PREFIX}{token}" if token else None


def can_view_profile(viewer: User, owner: User) -> bool:
    """To'liq profil: o'zi, admin, talabani o'qitadigan o'qituvchi."""
    if viewer.pk == owner.pk or viewer.role in STAFF_ROLES:
        return True
    if viewer.role == Role.INSTRUCTOR and owner.role == Role.STUDENT:
        return instructor_teaches(viewer, owner)
    return False


def can_view_photo(viewer: User, owner: User) -> bool:
    """Rasm (chat avatari): to'liq profilni ko'ra oladiganlar + kursdoshlar va o'z o'qituvchisi."""
    if can_view_profile(viewer, owner):
        return True
    if viewer.role != Role.STUDENT:
        return False
    from apps.sections.models import Membership, Section

    approved = Membership.objects.approved()
    my_sections = approved.filter(student=viewer).values("section_id")
    if owner.role == Role.STUDENT:
        return approved.filter(student=owner, section_id__in=my_sections).exists()
    if owner.role == Role.INSTRUCTOR:
        return Section.objects.filter(instructor=owner, pk__in=my_sections).exists()
    return False
