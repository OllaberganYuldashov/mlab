"""RPT-05 (#313): "Mening ma'lumotlarim" — foydalanuvchining o'zi haqidagi ma'lumotlar to'plami.

Faqat `user` ning o'z yozuvlari: har so'rov `user` bo'yicha filtrlanadi, URL'da id yo'q — boshqa
odamning ma'lumotiga yo'l yo'q (IDOR). SRS 7-bo'lim "Talaba huquqlari": ko'rish va yuklab olish.

Ikki rejim, bitta shakl — har ro'yxat `{"total": N, "items": [...]}`:
- ko'rish (`full=False`): har ro'yxatdan oxirgi `VIEW_LIMIT` yozuv, og'ir matnsiz (kod, daftar);
- eksport (`full=True`): hammasi, kod va daftarlar bilan (`iterator` — xotira yozuvlar soniga
  bog'liq emas, so'rovlar soni ham o'zgarmaydi).

Ataylab kiritilmaydi:
- parol xeshi va akkauntning ichki bayroqlari; sessiya kaliti xeshi (RPT-03 da ham faqat xesh);
- runner'ning xom natijasi — yashirin test nomi va xabari (AGR-05), variant seed'i, tushunish
  savollari snapshot'i va test savollari (to'g'ri javoblar boshqa talabalarga sizmasin);
- o'qituvchining halollik izohlari (`IntegrityNote` — o'qituvchining ichki ish yozuvi) va audit
  jurnali (xavfsizlik yozuvi, boshqa xodimlar harakati ham bor);
- AI kunlik kvota sanagichi va monitoringning vaqtinchalik holati (`LiveStatus`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import datetime
from typing import Any

from django.db.models import Model, QuerySet
from django.utils import timezone

from apps.accounts.models import Consent, Profile, Role, User
from apps.accounts.profiles import photo_url
from apps.chat.models import ChatMessage
from apps.courses.models import QuizAttempt
from apps.grading import final
from apps.grading.models import FinalGrade, Submission
from apps.grading.views_score import score_payload
from apps.labs.models import DatasetLabWork, LabEvent, LabWork
from apps.monitoring.models import ActivityEvent, InstructorMessage, UserSession
from apps.sections.models import Membership
from apps.tutor.models import TutorRequest
from config.api import api_datetime

VIEW_LIMIT = 100
EXPORT_CHUNK = 500
FORMAT_VERSION = 1


def _iso(value: datetime | None) -> str | None:
    return api_datetime(value)


def _money(value: Any) -> str | None:
    return None if value is None else f"{value:.2f}"


def _listing[M: Model](
    qs: QuerySet[M], row: Callable[[M], dict[str, Any]], full: bool
) -> dict[str, Any]:
    """Jami soni + yozuvlar (eng yangisi birinchi — `qs` tartiblangan bo'lishi shart)."""
    items: Iterable[M] = qs.iterator(chunk_size=EXPORT_CHUNK) if full else qs[:VIEW_LIMIT]
    return {"total": qs.count(), "items": [row(obj) for obj in items]}


def _account(user: User) -> dict[str, Any]:
    return {
        "hemis_id": user.hemis_id,
        "full_name": user.full_name,
        "role": user.role,
        "direction": user.direction.name if user.direction else None,
        "date_joined": _iso(user.date_joined),
        "last_login": _iso(user.last_login),
    }


def _profile(user: User) -> dict[str, Any]:
    profile = Profile.objects.filter(user=user).first()
    return {
        "bio": profile.bio if profile else "",
        "email": profile.email if profile else "",
        "phone": profile.phone if profile else "",
        "photo_url": photo_url(user),
    }


def _score(user: User) -> dict[str, Any] | None:
    """Joriy yakuniy (tavsiya) ball — `/api/me/score` bilan bir manba; faqat tasdiqlangan a'zo."""
    if user.role != Role.STUDENT:
        return None
    membership = (
        Membership.objects.approved().filter(student=user).select_related("section__course").first()
    )
    if membership is None:
        return None
    return score_payload(final.compute(user, membership.section.course))


def _submission(full: bool) -> Callable[[Submission], dict[str, Any]]:
    def row(s: Submission) -> dict[str, Any]:
        out = {
            "assignment": s.student_assignment.assignment.code,
            "title": s.student_assignment.assignment.title,
            "kind": s.kind,
            "status": s.status,
            "score": s.score,
            "final_score": _money(s.final_score),
            "penalty_percent": s.penalty_percent,
            "policy": s.policy,
            "understanding": s.understanding,
            "created_at": _iso(s.created_at),
            "finished_at": _iso(s.finished_at),
        }
        if full:
            out["code"] = s.code
        return out

    return row


def _lab_work(full: bool) -> Callable[[LabWork], dict[str, Any]]:
    def row(w: LabWork) -> dict[str, Any]:
        out: dict[str, Any] = {
            "section": w.section.name,
            "topic": w.topic.code,
            "version": w.version,
            "saved_at": _iso(w.saved_at),
        }
        if full:
            out["notebook"] = w.notebook
        return out

    return row


def _dataset_work(full: bool) -> Callable[[DatasetLabWork], dict[str, Any]]:
    def row(w: DatasetLabWork) -> dict[str, Any]:
        out: dict[str, Any] = {
            "dataset": w.dataset.name,
            "version": w.version,
            "saved_at": _iso(w.saved_at),
        }
        if full:
            out["notebook"] = w.notebook
        return out

    return row


def _session(s: UserSession) -> dict[str, Any]:
    return {
        "id": s.pk,
        "started_at": _iso(s.started_at),
        "last_seen_at": _iso(s.last_seen_at),
        "ended_at": _iso(s.ended_at),
        "online_seconds": int((s.last_seen_at - s.started_at).total_seconds()),
        "ip": s.ip,
        "device": s.device,
        "browser": s.browser,
        "os": s.os,
    }


def build(user: User, *, full: bool) -> dict[str, Any]:
    """`user` ning o'z ma'lumotlari. So'rovlar soni yozuvlar soniga bog'liq emas (N+1 yo'q)."""
    uid = user.pk
    return {
        "export": {
            "format_version": FORMAT_VERSION,
            "generated_at": timezone.now().isoformat(),
            "complete": full,
            "view_limit": None if full else VIEW_LIMIT,
        },
        "account": _account(user),
        "profile": _profile(user),
        "consents": _listing(
            Consent.objects.filter(user_id=uid).order_by("-accepted_at", "-id"),
            lambda c: {"policy_version": c.policy_version, "accepted_at": _iso(c.accepted_at)},
            full,
        ),
        "memberships": _listing(
            Membership.objects.filter(student_id=uid)
            .select_related("section__course")
            .order_by("-requested_at", "-id"),
            lambda m: {
                "section": m.section.name,
                "course": m.section.course.title,
                "status": m.status,
                "requested_at": _iso(m.requested_at),
                "decided_at": _iso(m.decided_at),
            },
            full,
        ),
        "results": {
            "score": _score(user),
            "final_grades": _listing(
                FinalGrade.objects.filter(student_id=uid)
                .select_related("course", "section")
                .order_by("-confirmed_at", "-id"),
                lambda g: {
                    "course": g.course.title,
                    "section": g.section.name,
                    "recommended_score": _money(g.recommended_score),
                    "confirmed_score": _money(g.confirmed_score),
                    "reason": g.reason,
                    "confirmed_at": _iso(g.confirmed_at),
                },
                full,
            ),
            "quizzes": _listing(
                QuizAttempt.objects.filter(student_id=uid)
                .select_related("topic")
                .order_by("-started_at", "-id"),
                lambda q: {
                    "topic": q.topic.code,
                    "number": q.number,
                    "started_at": _iso(q.started_at),
                    "submitted_at": _iso(q.submitted_at),
                    "score": q.score,
                    "max_score": q.max_score,
                },
                full,
            ),
            "submissions": _listing(
                Submission.objects.filter(student_assignment__student_id=uid)
                .select_related("student_assignment__assignment")
                .order_by("-created_at", "-id"),
                _submission(full),
                full,
            ),
        },
        "activity": {
            "sessions": _listing(
                UserSession.objects.filter(user_id=uid).order_by("-started_at", "-id"),
                _session,
                full,
            ),
            "events": _listing(
                ActivityEvent.objects.filter(user_id=uid).order_by("-at", "-id"),
                lambda e: {
                    "kind": e.kind,
                    "path": e.path,
                    "session_id": e.session_id,
                    "at": _iso(e.at),
                },
                full,
            ),
            "lab_events": _listing(
                LabEvent.objects.filter(student_id=uid)
                .select_related("topic")
                .order_by("-at", "-id"),
                lambda e: {
                    "topic": e.topic.code,
                    "kind": e.kind,
                    "size": e.size,
                    "cell": e.cell,
                    "at": _iso(e.at),
                },
                full,
            ),
        },
        "lab_works": _listing(
            LabWork.objects.filter(student_id=uid)
            .select_related("section", "topic")
            .order_by("-saved_at", "-id"),
            _lab_work(full),
            full,
        ),
        "dataset_works": _listing(
            DatasetLabWork.objects.filter(student_id=uid)
            .select_related("dataset")
            .order_by("-saved_at", "-id"),
            _dataset_work(full),
            full,
        ),
        "chat_messages": _listing(
            ChatMessage.objects.filter(author_id=uid)
            .select_related("section", "topic")
            .order_by("-created_at", "-id"),
            lambda m: {
                "section": m.section.name,
                "scope": m.scope,
                "topic": m.topic.code if m.topic else None,
                "text": m.text,
                "has_image": m.has_image,
                "created_at": _iso(m.created_at),
                "deleted_at": _iso(m.deleted_at),
            },
            full,
        ),
        "instructor_messages": _listing(
            InstructorMessage.objects.filter(student_id=uid)
            .select_related("section", "topic")
            .order_by("-created_at", "-id"),
            lambda m: {
                "section": m.section.name,
                "topic": m.topic.code if m.topic else None,
                "text": m.text,
                "created_at": _iso(m.created_at),
            },
            full,
        ),
        "tutor_requests": _listing(
            TutorRequest.objects.filter(student_id=uid)
            .select_related("topic")
            .order_by("-created_at", "-id"),
            lambda r: {
                "topic": r.topic.code if r.topic else None,
                "mode": r.mode,
                "question": r.question,
                "answer": r.answer,
                "outcome": r.outcome,
                "created_at": _iso(r.created_at),
            },
            full,
        ),
    }
