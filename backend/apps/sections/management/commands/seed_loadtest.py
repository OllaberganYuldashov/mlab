"""Yuklama sinovi uchun soxta guruh (#318, NFR-01..05): bitta o'qituvchi va N talaba.

Faqat lokal/staging: prod sozlamalarida ishlamaydi. Ismlar "Yuklama Talaba N", Hemis ID'lar 98
bilan boshlanadi — haqiqiy shaxsiy ma'lumot yo'q (CLAUDE.md 5.3). Idempotent: bor yozuvlar
qayta yaratilmaydi, `--students` oshirilsa faqat yetishmaganlari qo'shiladi.
Parol xeshi bir marta hisoblanadi (argon2 100 marta ~10 s yeydi) va hammaga nusxalanadi.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction
from django.db.models.functions import Now
from django.utils import timezone

from apps.accounts.models import Consent, Direction, Role, User
from apps.courses.models import Course
from apps.sections.models import AccessWindow, Membership, MembershipStatus, Section, WindowMode
from loadtest import scenario

DIRECTION = "Yuklama yo'nalishi"
SECTION = "Yuklama guruhi"
MAX_STUDENTS = 500


class Command(BaseCommand):
    help = "Yuklama sinovi (#318): o'qituvchi, N talaba, guruh va ochiq laboratoriya oynalari."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--students", type=int, default=100)

    def handle(self, *args: Any, **options: Any) -> None:
        if settings.SETTINGS_MODULE.endswith(".prod"):
            raise CommandError(
                "seed_loadtest faqat lokal/staging muhitda ishlaydi (prod sozlamalari aniqlandi)."
            )
        count: int = options["students"]
        if not 1 <= count <= MAX_STUDENTS:
            raise CommandError(f"--students 1..{MAX_STUDENTS} oralig'ida bo'lsin")
        course = Course.objects.order_by("pk").first()
        if course is None:
            raise CommandError("Avval kontentni yuklang: manage.py import_content ../content")
        with transaction.atomic():
            section, created = self._seed(course, count)
        self.stdout.write(
            f"Yuklama guruhi tayyor: section_id={section.pk}, {count} talaba ({created} ta yangi "
            f"yozuv). O'qituvchi {scenario.INSTRUCTOR_ID}, talabalar "
            f"{scenario.student_hemis_id(1)}..{scenario.student_hemis_id(count)}."
        )

    def _seed(self, course: Course, count: int) -> tuple[Section, int]:
        password_hash = make_password(scenario.LOAD_PASSWORD)
        direction, new = Direction.objects.get_or_create(name=DIRECTION)
        created = int(new)
        instructor, new = User.objects.get_or_create(
            hemis_id=scenario.INSTRUCTOR_ID,
            defaults={
                "role": Role.INSTRUCTOR,
                "full_name": "Yuklama O'qituvchi",
                "password": password_hash,
                "student_limit": MAX_STUDENTS,
            },
        )
        created += new
        section, new = Section.objects.get_or_create(
            course=course, instructor=instructor, name=SECTION, defaults={"direction": direction}
        )
        created += new
        wanted = {scenario.student_hemis_id(i): i for i in range(1, count + 1)}
        existing = set(User.objects.filter(hemis_id__in=wanted).values_list("hemis_id", flat=True))
        students = User.objects.bulk_create(
            User(
                hemis_id=hemis_id,
                role=Role.STUDENT,
                full_name=scenario.student_full_name(i),
                direction=direction,
                password=password_hash,
            )
            for hemis_id, i in wanted.items()
            if hemis_id not in existing
        )
        Consent.objects.bulk_create(
            Consent(user=s, policy_version=settings.PRIVACY_POLICY_VERSION) for s in students
        )
        # Membership.save() dagi tekshiruvlar (bitta faol a'zolik va h.k.) uchun — bittalab.
        for student in students:
            Membership.objects.create(
                student=student,
                section=section,
                status=MembershipStatus.APPROVED,
                decided_at=Now(),  # requested_at bilan bir xil soat (bazadagi CHECK)
                decided_by=instructor,
            )
        created += 2 * len(students)
        now = timezone.now()
        for topic in course.topics.all():
            _, new = AccessWindow.objects.get_or_create(
                section=section,
                topic=topic,
                defaults={"mode": WindowMode.OPEN_NOW, "opens_at": now},
            )
            created += new
        return section, created
