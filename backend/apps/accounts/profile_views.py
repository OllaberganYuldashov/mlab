"""AUTH-09 (#365): profil API — o'z profili, rasm yuklash, boshqa foydalanuvchi profili, rasm.

Ruxsatlar obyekt darajasida (`apps/accounts/profiles.py`); ruxsat yo'q — 404 (IDOR).
"""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Profile, ProfilePhoto, User
from apps.accounts.profiles import (
    can_view_photo,
    can_view_profile,
    new_photo_token,
    photo_url,
    process_profile_photo,
)
from apps.accounts.serializers import ProfileSerializer, UserProfileSerializer
from apps.audit import record
from apps.audit.models import Action
from config.api import UserSettingThrottle
from config.images import InvalidImage

CONTACT_FIELDS = ("email", "phone")
_TOKEN_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")


class ProfileWriteThrottle(UserSettingThrottle):
    scope = "profile-update"
    setting_name = "PROFILE_UPDATE_RATE"
    methods = ("PATCH", "PUT", "DELETE")


def _user(request: Request) -> User:
    user = request.user
    assert isinstance(user, User)  # IsAuthenticated kafolatlaydi  # noqa: S101
    return user


def _profile_out(user: User, profile: Profile | None) -> dict[str, Any]:
    return {
        "bio": profile.bio if profile else "",
        "email": profile.email if profile else "",
        "phone": profile.phone if profile else "",
        "photo_url": photo_url(user),
    }


class MyProfileView(APIView):
    """O'z profilini ko'rish va tahrirlash (maydonlar ixtiyoriy)."""

    permission_classes = (IsAuthenticated,)
    parser_classes = (JSONParser,)
    throttle_classes = (ProfileWriteThrottle,)

    @extend_schema(responses={200: ProfileSerializer}, summary="O'z profilim")
    def get(self, request: Request) -> Response:
        user = _user(request)
        profile = Profile.objects.filter(user=user).first()
        return Response(_profile_out(user, profile))

    @extend_schema(
        request=ProfileSerializer, responses={200: ProfileSerializer}, summary="Profilni tahrirlash"
    )
    def patch(self, request: Request) -> Response:
        user = _user(request)
        serializer = ProfileSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        with transaction.atomic():
            profile, _ = Profile.objects.select_for_update().get_or_create(user=user)
            changed = [
                f for f in ("bio", *CONTACT_FIELDS) if f in data and data[f] != getattr(profile, f)
            ]
            for field in changed:
                setattr(profile, field, data[field])
            if changed:
                profile.save(update_fields=[*changed, "updated_at"])
            contacts = [f for f in changed if f in CONTACT_FIELDS]
            if contacts:
                # Qiymatlar emas, faqat maydon nomlari: shaxsiy ma'lumot audit'da ko'paymasin.
                record(
                    Action.PROFILE_CONTACT_CHANGED,
                    actor=user,
                    target=user,
                    after={"fields": contacts},
                )
        return Response(_profile_out(user, profile))


class MyProfilePhotoView(APIView):
    """Profil rasmini yuklash (PNG/JPEG/WebP ≤ 1 MB, qayta kodlanadi, EXIF'siz) yoki o'chirish."""

    permission_classes = (IsAuthenticated,)
    parser_classes = (MultiPartParser,)
    throttle_classes = (ProfileWriteThrottle,)

    @extend_schema(
        request=inline_serializer("ProfilePhotoUpload", {"photo": serializers.ImageField()}),
        responses={200: ProfileSerializer},
        summary="Profil rasmini yuklash",
    )
    def put(self, request: Request) -> Response:
        user = _user(request)
        uploaded = request.FILES.get("photo")
        if uploaded is None:
            raise ValidationError({"photo": ["Rasm fayli tanlanmagan."]})
        try:
            processed = process_profile_photo(uploaded)
        except InvalidImage as exc:
            raise ValidationError({"photo": [str(exc)]}) from exc
        with transaction.atomic():
            # Parallel yuklashlar navbat bilan (PK to'qnashuvi -> 500 bo'lmasin).
            User.objects.select_for_update().filter(pk=user.pk).values_list("pk").first()
            ProfilePhoto.objects.filter(user=user).delete()
            ProfilePhoto.objects.create(
                user=user,
                token=new_photo_token(),  # yangi rasm — yangi URL, eski URL ishlamay qoladi
                content_type=processed.content_type,
                sha256=processed.sha256,
                size=processed.size,
                width=processed.width,
                height=processed.height,
                data=processed.data,
            )
        user._state.fields_cache.pop("profile_photo", None)  # URL bazadagi yangi tokendan
        profile = Profile.objects.filter(user=user).first()
        return Response(_profile_out(user, profile))

    @extend_schema(request=None, responses={204: None}, summary="Profil rasmini o'chirish")
    def delete(self, request: Request) -> Response:
        user = _user(request)
        ProfilePhoto.objects.filter(user=user).delete()
        user._state.fields_cache.pop("profile_photo", None)  # eskirgan bog'liq obyekt keshi
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserProfileView(APIView):
    """Boshqa foydalanuvchining to'liq profili: o'zi, admin yoki uni o'qitadigan o'qituvchi."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(responses={200: UserProfileSerializer}, summary="Foydalanuvchi profili")
    def get(self, request: Request, user_id: int) -> Response:
        viewer = _user(request)
        owner = (
            User.objects.filter(pk=user_id)
            .select_related("profile_photo")
            .defer("profile_photo__data")
            .first()
        )
        if owner is None or not can_view_profile(viewer, owner):
            raise NotFound
        profile = Profile.objects.filter(user=owner).first()
        return Response(
            {"id": owner.pk, "full_name": owner.full_name, "role": owner.role}
            | _profile_out(owner, profile)
        )


class ProfilePhotoView(APIView):
    """Rasm baytlari: URL tasodifiy token, ko'rish huquqi baribir tekshiriladi."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(
        responses={(200, "image/*"): OpenApiTypes.BINARY}, summary="Profil rasmi (ruxsat bilan)"
    )
    def get(self, request: Request, token: str) -> HttpResponse:
        viewer = _user(request)
        if not (32 <= len(token) <= 64 and set(token) <= _TOKEN_CHARS):
            raise NotFound
        photo = ProfilePhoto.objects.select_related("user").filter(token=token).first()
        if photo is None or not can_view_photo(viewer, photo.user):
            raise NotFound
        response = HttpResponse(bytes(photo.data), content_type=photo.content_type)
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Disposition"] = "inline"
        return response
