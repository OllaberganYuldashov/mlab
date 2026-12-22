"""LAB-14 (#723): ma'ruzadagi tezkor savol va "avval taxmin qil" bloki — birinchi javob serverda.

Savol kaliti (`question_key`) matn va variantlardan olinadi, to'g'ri javob unga **kirmaydi**: kalit
brauzerga boradi, variantlar esa ko'pi bilan 6 ta — javob xeshdan oson topilardi.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Any

from apps.accounts.models import Role, User
from apps.courses.models import LectureCheck, LectureStep, Topic


def question_key(block: dict[str, Any]) -> str:
    raw = json.dumps([block["question"], block["options"]], ensure_ascii=False)
    return hashlib.sha256(unicodedata.normalize("NFC", raw).encode()).hexdigest()[:32]


def step_block(step: LectureStep) -> dict[str, Any] | None:
    block: dict[str, Any] | None = step.question or step.predict
    return block


def find_block(steps: list[LectureStep], key: str) -> dict[str, Any] | None:
    for step in steps:
        block = step_block(step)
        if block is not None and question_key(block) == key:
            return block
    return None


def answers(user: User, topic: Topic) -> dict[str, LectureCheck]:
    """Foydalanuvchining shu mavzudagi javoblari: kalit -> yozuv."""
    return {c.question_key: c for c in LectureCheck.objects.filter(student=user, topic=topic)}


def answer(student: User, topic: Topic, block: dict[str, Any], chosen: int) -> LectureCheck:
    """Birinchi javob saqlanadi; keyingilari (parallel so'rov ham) uni o'zgartirmaydi."""
    check, _ = LectureCheck.objects.get_or_create(
        student=student,
        topic=topic,
        question_key=question_key(block),
        defaults={"chosen": chosen, "correct": chosen == block["answer"]},
    )
    return check


def result(block: dict[str, Any], check: LectureCheck | None) -> dict[str, Any]:
    """To'g'ri javob va izoh — faqat javob berilgandan keyin (yoki o'qituvchiga) chaqiriladi."""
    return {
        "chosen": check.chosen if check else None,
        "correct": check.correct if check else None,
        "answer": block["answer"],
        "explain": block["explain"],
    }


def public_step(step: LectureStep, user: User, answered: dict[str, LectureCheck]) -> dict[str, Any]:
    """Ma'ruza API'sidagi savol maydonlari."""
    block = step_block(step)
    if block is None:
        return {"question": None, "predict": None, "check_key": None, "check": None}
    key = question_key(block)
    check = answered.get(key)
    visible = check is not None or user.role != Role.STUDENT
    return {
        # Tezkor savol javobi hozircha brauzerda tekshiriladi; `answer` ni bu yerdan olib tashlash
        # interfeys serverga ulangach (#731) — aks holda mavjud 103 ta savol ishlamay qoladi.
        "question": step.question,
        "predict": None
        if step.predict is None
        else {name: step.predict[name] for name in ("question", "options", "run")},
        "check_key": key,
        "check": result(block, check) if visible else None,
    }
