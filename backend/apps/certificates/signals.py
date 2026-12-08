"""GRD-05 (#306): `FinalGrade` saqlanganda (API, admin, shell) — 90+ bo'lsa sertifikat beriladi."""

from __future__ import annotations

from typing import Any

from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.certificates.service import issue_if_eligible
from apps.grading.models import FinalGrade


@receiver(post_save, sender=FinalGrade, dispatch_uid="certificates_issue_on_final_grade")
def issue_on_final_grade(sender: type[FinalGrade], instance: FinalGrade, **kwargs: Any) -> None:
    if kwargs.get("raw"):  # fixture yuklash
        return
    issue_if_eligible(instance)
