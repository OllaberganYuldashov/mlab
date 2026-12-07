"""#95: akkaunt nofaol qilinganda yoki paroli o'zgarganda (tiklash) ochiq WebSocket darhol yopiladi.

#492 (MON-06, COM-01): rol o'zgarsa yoki guruh boshqa o'qituvchiga berilsa ham — eski
o'qituvchining monitoring va chat ulanishlari (`user-<id>` kanali) yopiladi; qayta ulanishda ruxsat
qayta tekshiriladi.

Aks holda ulanish 15 daqiqagacha (`MAX_LIFETIME_SECONDS`) ochiq qolardi.
Har qanday yo'l (API, admin) — signal orqali.
"""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from apps.accounts.models import User
from apps.sections.models import Section
from apps.sections.realtime import close_user_sockets


@receiver(pre_save, sender=User, dispatch_uid="sections.user_access_before")
def _remember(sender: type[User], instance: User, **kwargs: Any) -> None:
    instance._access_before = (  # type: ignore[attr-defined]
        User.objects.filter(pk=instance.pk).values_list("is_active", "password", "role").first()
        if instance.pk
        else None
    )


@receiver(post_save, sender=User, dispatch_uid="sections.user_access_after")
def _close_if_access_changed(
    sender: type[User], instance: User, created: bool, **kwargs: Any
) -> None:
    before = getattr(instance, "_access_before", None)
    if created or before is None:
        return
    was_active, old_password, old_role = before
    if (
        (was_active and not instance.is_active)
        or old_password != instance.password
        or old_role != instance.role
    ):
        close_user_sockets(instance.pk)


@receiver(pre_save, sender=Section, dispatch_uid="sections.section_instructor_before")
def _remember_instructor(sender: type[Section], instance: Section, **kwargs: Any) -> None:
    instance._instructor_before = (  # type: ignore[attr-defined]
        Section.objects.filter(pk=instance.pk).values_list("instructor_id", flat=True).first()
        if instance.pk
        else None
    )


@receiver(post_save, sender=Section, dispatch_uid="sections.section_instructor_after")
def _close_if_instructor_changed(
    sender: type[Section], instance: Section, created: bool, **kwargs: Any
) -> None:
    before = getattr(instance, "_instructor_before", None)
    if created or before is None or before == instance.instructor_id:
        return
    close_user_sockets(before)
