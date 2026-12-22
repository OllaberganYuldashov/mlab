"""RPT-05 (#313, #567): "Mening ma'lumotlarim" — foydalanuvchining o'z ma'lumotlari, 5 bo'lim.

Faqat `user` ning o'z yozuvlari: har so'rov `user` bo'yicha filtrlanadi, URL'da id yo'q — boshqa
odamning ma'lumotiga yo'l yo'q (IDOR). SRS 7-bo'lim "Talaba huquqlari": ko'rish (sahifa orqali).

Bo'limlar (egasining 2026-12-10 qarori, SRS v2.2): `profile` (profil va akkaunt), `membership`
(guruh va a'zolik), `scores` (ballar), `activity` (faollik va sessiyalar), `certificates`.
Har ro'yxat — `{"total": N, "items": [...]}`, oxirgi `VIEW_LIMIT` yozuv. JSON eksport yo'q.

Ataylab kiritilmaydi:
- parol xeshi va akkauntning ichki bayroqlari; sessiya kaliti xeshi (RPT-03 da ham faqat xesh);
- kod va daftar mazmuni, chat matni, o'qituvchi xabarlari va AI murojaatlari (5 bo'limdan tashqari);
- runner'ning xom natijasi — yashirin test nomi va xabari (AGR-05), variant seed'i, tushunish
  savollari snapshot'i va test savollari (to'g'ri javoblar boshqa talabalarga sizmasin);
- o'qituvchining halollik izohlari (`IntegrityNote` — o'qituvchining ichki ish yozuvi) va audit
  jurnali (xavfsizlik yozuvi, boshqa xodimlar harakati ham bor);
- sertifikat tekshirish kaliti (`token`) — sertifikat sahifasi uni alohida, egasiga beradi;
- AI kunlik kvota sanagichi va monitoringning vaqtinchalik holati (`LiveStatus`).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from django.db.models import Model, QuerySet

from apps.accounts.models import Consent, Profile, Role, User
from apps.accounts.profiles import photo_url
from apps.certificates.models import Certificate
from apps.courses.models import QuizAttempt
from apps.grading import final
from apps.grading.models import FinalGrade, Submission
from apps.grading.score_schema import score_payload
from apps.labs.models import LabEvent
from apps.monitoring.models import ActiveTime, ActivityEvent, UserSession
from apps.sections.models import Membership
from config.api import api_datetime

VIEW_LIMIT = 100


def _iso(value: datetime | None) -> str | None:
    return api_datetime(value)


def _money(value: Any) -> str | None:
    return None if value is None else f"{value:.2f}"


def _listing[M: Model](qs: QuerySet[M], row: Callable[[M], dict[str, Any]]) -> dict[str, Any]:
    """Jami soni + oxirgi `VIEW_LIMIT` yozuv (eng yangisi birinchi — `qs` tartiblangan)."""
    return {"total": qs.count(), "items": [row(obj) for obj in qs[:VIEW_LIMIT]]}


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


def _submission(s: Submission) -> dict[str, Any]:
    return {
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


def _certificate(c: Certificate) -> dict[str, Any]:
    return {
        "number": c.number,
        "course": c.course_title,
        "score": _money(c.score),
        "issued_at": _iso(c.issued_at),
        "revoked_at": _iso(c.revoked_at),
    }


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


def build(user: User) -> dict[str, Any]:
    """`user` ning o'z ma'lumotlari, 5 bo'lim. So'rovlar soni yozuvlar soniga bog'liq emas."""
    uid = user.pk
    return {
        "profile": {
            "account": _account(user),
            "contacts": _profile(user),
            "consents": _listing(
                Consent.objects.filter(user_id=uid).order_by("-accepted_at", "-id"),
                lambda c: {"policy_version": c.policy_version, "accepted_at": _iso(c.accepted_at)},
            ),
        },
        "membership": _listing(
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
        ),
        "scores": {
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
            ),
            "submissions": _listing(
                Submission.objects.filter(student_assignment__student_id=uid)
                .select_related("student_assignment__assignment")
                .order_by("-created_at", "-id"),
                _submission,
            ),
        },
        "activity": {
            "sessions": _listing(
                UserSession.objects.filter(user_id=uid).order_by("-started_at", "-id"),
                _session,
            ),
            "events": _listing(
                ActivityEvent.objects.filter(user_id=uid).order_by("-at", "-id"),
                lambda e: {
                    "kind": e.kind,
                    "path": e.path,
                    "session_id": e.session_id,
                    "at": _iso(e.at),
                },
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
            ),
            "active_time": _listing(
                ActiveTime.objects.filter(student_id=uid)
                .select_related("topic")
                .order_by("-day", "-seconds", "-id"),
                lambda a: {
                    "day": a.day,
                    "topic": a.topic.code if a.topic else None,
                    "kind": a.kind,
                    "seconds": a.seconds,
                },
            ),
        },
        "certificates": _listing(
            Certificate.objects.filter(student_id=uid).order_by("-issued_at", "-id"),
            _certificate,
        ),
    }
