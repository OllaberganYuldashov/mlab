"""Tushunish savollariga javob (INT-02; #675): bir marta, noto'g'ri bo'lsa ball yarmiga kamayadi.

Savollar `worker.grade()` da urinishga biriktiriladi; bu yerda faqat talabaning javobi.
"""

from __future__ import annotations

import logging
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.gamification import service as xp
from apps.grading.models import Submission, SubmissionStatus, Understanding
from apps.grading.queue import notify

logger = logging.getLogger("mlab.grading")


class NotAwaitingAnswers(Exception):
    """Urinish baholanmagan yoki savollarga allaqachon javob berilgan."""


def halve_score(score: Decimal) -> Decimal:
    """INT-02: noto'g'ri javobda yakuniy ball yarmiga kamayadi (2 xona, 0.005 yuqoriga)."""
    return (score / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def answer(submission_id: int, student_id: int, answers: list[int]) -> Submission:
    """INT-02: tushunish savollariga javob (bir marta). Biri noto'g'ri — ball yarmiga kamayadi.

    Javobsiz urinish rasmiy hisoblanmaydi (eng yuqori ball, challenge, daraja qoidasi) — `results`.
    `ValueError` — javoblar shakli noto'g'ri; `Submission.DoesNotExist` — begona yoki yo'q.
    """
    with transaction.atomic():
        submission = (
            Submission.objects.select_for_update(of=("self",))
            .select_related("student_assignment__variant")
            .get(pk=submission_id, student_assignment__student_id=student_id)
        )
        if (
            submission.status != SubmissionStatus.DONE
            or submission.understanding != Understanding.PENDING
        ):
            raise NotAwaitingAnswers
        chosen = submission.asked_questions()
        if chosen is None:  # #409 dan oldingi yozuv, variant almashgan — savol tiklanmaydi
            raise NotAwaitingAnswers
        if len(answers) != len(chosen) or not all(
            type(a) is int and 0 <= a < len(q["options"])
            for a, q in zip(answers, chosen, strict=True)
        ):
            raise ValueError("javoblar")
        correct = all(a == q["answer"] for a, q in zip(answers, chosen, strict=True))
        submission.understanding = Understanding.PASSED if correct else Understanding.FAILED
        submission.answers = answers
        submission.answered_at = timezone.now()
        fields = ["understanding", "answers", "answered_at"]
        if not correct and submission.final_score is not None:
            submission.final_score = halve_score(submission.final_score)
            fields.append("final_score")
        submission.save(update_fields=fields)
        xp.award_submission(submission.pk, submission.answered_at)  # GAM-01: endi rasmiy
    notify(submission, student_id)
    logger.info(
        "grading.understanding",
        extra={
            "event": "grading.understanding",
            "submission_id": submission.pk,
            "passed": correct,
        },
    )
    return submission
