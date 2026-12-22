"""RPT-06 (#568): o'qituvchi uchun "Talaba kartasi" va faollik lentasi.

Faqat o'z guruhi: view `visible_section` (o'qituvchi — o'z guruhi, admin — hammasi) va talaba shu
guruhning tasdiqlangan a'zosi ekanini tekshiradi, aks holda 404 (IDOR).

Karta (`build`) — so'rovlar soni yozuvlar va guruh hajmiga bog'liq emas; har ro'yxat
`{"total", "items"}` (oxirgi `CARD_LIMIT`). Ma'lumot minimalligi — ataylab kiritilmaydi:
- kod, runner'ning xom natijasi (yashirin test nomi va xabari — AGR-05), variant seed'i;
- sessiya kaliti xeshi, bio, parol va akkaunt bayroqlari;
- AI javobi (to'liq jurnal — `tutor-log`, AI-06), boshqa kursdagi yozuvlar. Shu kursning oldingi
  guruhidagi a'zolik, topshirish va testlar esa bor: ko'chirilgan talabaning tarixi uzilmaydi.

Lenta (`feed_page`) — uch manba bitta vaqt o'qida: sahifa/kirish hodisalari (`ActivityEvent`), shu
guruhdagi lab hodisalari (`LabEvent`) va shu kurs topshirishlari (`Submission`). Keyset
paginatsiya: tartib `(at, manba, id)` kamayish bo'yicha; kursor — oxirgi elementning shu kaliti.
Har sahifa — manba boshiga bitta so'rov. Ishga tushirish/saqlash tarixi saqlanmaydi (`LabWork` —
faqat oxirgi holat), shuning uchun lentada yo'q; kartadagi mavzu progressi uni ko'rsatadi.
"""

from __future__ import annotations

import base64
import binascii
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from django.db.models import Model, Q, QuerySet
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.accounts.models import User
from apps.accounts.profiles import photo_url
from apps.courses.models import QuizAttempt
from apps.gamification import service as xp
from apps.grading import final
from apps.grading.models import Submission
from apps.grading.score_schema import score_payload
from apps.labs.models import LabEvent
from apps.monitoring.models import ActivityEvent, ActivityKind, UserSession
from apps.reports.progress import topic_progress
from apps.sections.models import Membership, Section
from apps.tutor.models import TutorRequest
from config.api import api_datetime

CARD_LIMIT = 50
FEED_LIMIT = 50
FEED_MAX_LIMIT = 100

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_MICRO = timedelta(microseconds=1)

# Manba tartibi (bir xil vaqtda): kattasi birinchi — kursor solishtiruvi shu raqamlar bilan.
SOURCES = {"submission": 2, "lab": 1, "page": 0}

_TOPIC = r"(?P<topic>[A-Z][0-9]{2})"
_LABELS: tuple[tuple[re.Pattern[str], Any], ...] = (
    (re.compile(rf"^/topics/{_TOPIC}/quiz$"), gettext_lazy("Test {topic}")),
    (
        re.compile(rf"^/topics/{_TOPIC}\?step=(?P<step>[0-9]{{1,3}})$"),
        gettext_lazy("Ma'ruza {topic}, {step}-qadam"),
    ),
    (re.compile(rf"^/topics/{_TOPIC}$"), gettext_lazy("Ma'ruza {topic}")),
    (re.compile(rf"^/labs/{_TOPIC}$"), gettext_lazy("Laboratoriya {topic}")),
    (re.compile(r"^/topics$"), gettext_lazy("Ma'ruzalar")),
    (re.compile(r"^/$"), gettext_lazy("Bosh sahifa")),
)


class BadCursor(ValueError):
    """Kursor o'qilmadi (buzilgan yoki soxta) — view 400 qaytaradi."""


def path_label(path: str) -> str:
    """`ActivityEvent.path` → odam o'qiydigan yorliq; tanilmagan yo'l o'zicha qaytadi."""
    for pattern, template in _LABELS:
        match = pattern.match(path)
        if match:
            return str(template).format(**match.groupdict())
    return path


def _listing[M: Model](qs: QuerySet[M], row: Any, limit: int = CARD_LIMIT) -> dict[str, Any]:
    return {"total": qs.count(), "items": [row(obj) for obj in qs[:limit]]}


def _student(student: User) -> dict[str, Any]:
    # `load_student` dagi `select_related("profile")`: profil yo'q bo'lsa keshda `None`.
    profile = student._state.fields_cache.get("profile")
    return {
        "id": student.pk,
        "full_name": student.full_name,
        "hemis_id": student.hemis_id,
        "direction": student.direction.name if student.direction else None,
        "photo_url": photo_url(student),
        "email": profile.email if profile else "",
        "phone": profile.phone if profile else "",
        "date_joined": api_datetime(student.date_joined),
        "last_login": api_datetime(student.last_login),
    }


def _submission(s: Submission) -> dict[str, Any]:
    assignment = s.student_assignment.assignment
    return {
        "id": s.pk,
        "assignment": assignment.code,
        "topic": assignment.topic_code,
        "title": assignment.title,
        "kind": s.kind,
        "status": s.status,
        "score": s.score,
        "final_score": None if s.final_score is None else f"{s.final_score:.2f}",
        "penalty_percent": s.penalty_percent,
        "policy": s.policy,
        "created_at": api_datetime(s.created_at),
        "finished_at": api_datetime(s.finished_at),
    }


def _session(s: UserSession) -> dict[str, Any]:
    return {
        "id": s.pk,
        "started_at": api_datetime(s.started_at),
        "last_seen_at": api_datetime(s.last_seen_at),
        "ended_at": api_datetime(s.ended_at),
        "online_seconds": int((s.last_seen_at - s.started_at).total_seconds()),
        "ip": s.ip,
        "device": s.device,
        "browser": s.browser,
        "os": s.os,
    }


def load_student(section: Section, student_id: int) -> User | None:
    """Guruhning tasdiqlangan a'zosi (profil va rasm bilan) yoki None (view — 404)."""
    if not Membership.objects.approved().filter(section=section, student_id=student_id).exists():
        return None
    return (
        User.objects.filter(pk=student_id)
        .select_related("direction", "profile", "profile_photo")
        .first()
    )


def build(section: Section, student: User) -> dict[str, Any]:
    """Talaba kartasi: shu guruh va kurs doirasida (`load_student` dan keyin)."""
    sid, course_id = student.pk, section.course_id
    return {
        "student": _student(student),
        "memberships": [
            {
                "section": m.section.name,
                "status": m.status,
                "requested_at": api_datetime(m.requested_at),
                "decided_at": api_datetime(m.decided_at),
            }
            for m in Membership.objects.filter(student_id=sid, section__course_id=course_id)
            .select_related("section")
            .order_by("-requested_at", "-id")
        ],
        "score": score_payload(final.compute(student, section.course)),
        # GAM-02/03: XP, daraja va nishonlar — akkaunt bo'yicha (rasmiy bahoga ta'sirsiz).
        "xp": xp.profile(sid).as_dict(),
        "topics": topic_progress(student, section),
        "submissions": _listing(
            Submission.objects.filter(
                student_assignment__student_id=sid,
                student_assignment__assignment__course_id=course_id,
                student_assignment__preview=False,  # AGR-10: o'qituvchining ko'rib chiqishi
            )
            .select_related("student_assignment__assignment")
            .order_by("-created_at", "-id"),
            _submission,
        ),
        "quizzes": _listing(
            QuizAttempt.objects.filter(student_id=sid, topic__course_id=course_id, preview=False)
            .select_related("topic")
            .order_by("-started_at", "-id"),
            lambda q: {
                "topic": q.topic.code,
                "number": q.number,
                "started_at": api_datetime(q.started_at),
                "submitted_at": api_datetime(q.submitted_at),
                "score": q.score,
                "max_score": q.max_score,
            },
        ),
        # Sessiya/IP/qurilma — akkaunt bo'yicha (RPT-03, RPT-04: faol qurilma, IP ro'yxati).
        "sessions": _listing(
            UserSession.objects.filter(user_id=sid).order_by("-started_at", "-id"), _session
        ),
        "tutor": _listing(
            TutorRequest.objects.filter(student_id=sid, section=section)
            .select_related("topic")
            .order_by("-created_at", "-id"),
            lambda r: {
                "id": r.pk,
                "topic": r.topic.code,
                "mode": r.mode,
                "outcome": r.outcome,
                "question": r.question,
                "leak_blocked": r.leak_blocked,  # AI-11
                "created_at": api_datetime(r.created_at),
            },
        ),
    }


# --- Faollik lentasi ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Cursor:
    at: datetime
    source: str
    id: int

    def encode(self) -> str:
        micros = (self.at - _EPOCH) // _MICRO  # aniq butun son — float yaxlitlashisiz
        raw = f"{micros}|{self.source}|{self.id}"
        return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")

    @classmethod
    def decode(cls, token: str) -> Cursor:
        try:
            raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)).decode()
            at_raw, source, id_raw = raw.split("|")
            at = _EPOCH + int(at_raw) * _MICRO
            pk = int(id_raw)
        except (binascii.Error, UnicodeDecodeError, ValueError, OverflowError) as exc:
            raise BadCursor from exc
        if source not in SOURCES or pk < 1:
            raise BadCursor
        return cls(at, source, pk)


def _after(cursor: Cursor | None, source: str, at_field: str) -> Q:
    """Tartib `(at, manba, id)` kamayishida kursordan keyingi yozuvlar (shu manba uchun)."""
    if cursor is None:
        return Q()
    rank, c_rank = SOURCES[source], SOURCES[cursor.source]
    before = Q(**{f"{at_field}__lt": cursor.at})
    if rank < c_rank:
        return before | Q(**{at_field: cursor.at})
    if rank == c_rank:
        return before | Q(**{at_field: cursor.at, "id__lt": cursor.id})
    return before


def _item(
    at: datetime,
    source: str,
    pk: int,
    kind: str,
    label: str,
    topic: str | None,
    detail: dict[str, Any],
) -> dict[str, Any]:
    return {
        "at": at,
        "source": source,
        "id": pk,
        "kind": kind,
        "label": label,
        "topic": topic,
        "detail": detail,
    }


def _page_item(e: ActivityEvent) -> dict[str, Any]:
    label = path_label(e.path) if e.kind == ActivityKind.PAGE_VIEW else e.get_kind_display()
    detail = {"path": e.path} if e.path else {}
    return _item(e.at, "page", e.pk, e.kind, label, None, detail)


def _lab_item(e: LabEvent) -> dict[str, Any]:
    label = _("Laboratoriya {topic}: {action}").format(
        topic=e.topic.code, action=e.get_kind_display().lower()
    )
    return _item(e.at, "lab", e.pk, e.kind, label, e.topic.code, {"size": e.size})


def _submission_item(s: Submission) -> dict[str, Any]:
    a = s.student_assignment.assignment
    label = _("Topshirish {code} ({topic})").format(code=a.code, topic=a.topic_code)
    detail = {
        "status": s.status,
        "final_score": None if s.final_score is None else f"{s.final_score:.2f}",
        "policy": s.policy,
    }
    return _item(s.created_at, "submission", s.pk, s.kind, label, a.topic_code, detail)


def feed_page(
    section: Section, student_id: int, cursor: Cursor | None, limit: int
) -> tuple[list[dict[str, Any]], Cursor | None]:
    """Bitta sahifa (eng yangisi birinchi) va keyingi sahifa kursori (oxiri bo'lsa — None)."""
    take = limit + 1
    pages = ActivityEvent.objects.filter(_after(cursor, "page", "at"), user_id=student_id)
    labs = LabEvent.objects.filter(
        _after(cursor, "lab", "at"), student_id=student_id, section=section
    ).select_related("topic")
    submissions = Submission.objects.filter(
        _after(cursor, "submission", "created_at"),
        student_assignment__student_id=student_id,
        student_assignment__assignment__course_id=section.course_id,
        student_assignment__preview=False,
    ).select_related("student_assignment__assignment")
    items = [
        *(_page_item(e) for e in pages.order_by("-at", "-id")[:take]),
        *(_lab_item(e) for e in labs.order_by("-at", "-id")[:take]),
        *(_submission_item(s) for s in submissions.order_by("-created_at", "-id")[:take]),
    ]
    items.sort(key=lambda i: (i["at"], SOURCES[i["source"]], i["id"]), reverse=True)
    page, more = items[:limit], len(items) > limit
    nxt = Cursor(page[-1]["at"], page[-1]["source"], page[-1]["id"]) if more else None
    for item in page:
        item["at"] = api_datetime(item["at"])
    return page, nxt
