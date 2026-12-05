"""Kurs Celery vazifalari (CNT-06; #421): muddati o'tgan test urinishlarini yopish."""

from __future__ import annotations

from celery import shared_task

from apps.courses import quiz


@shared_task
def finalize_expired_quizzes() -> int:
    return quiz.finalize_expired()
