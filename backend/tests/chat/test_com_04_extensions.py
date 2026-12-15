"""COM-01, COM-02, COM-04 (#367): shaxsiy xabarlar, rasm biriktirish, laboratoriya izohlari."""

from __future__ import annotations

import io
from collections.abc import Iterator
from typing import Any

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from PIL import Image, PngImagePlugin
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import Action, AuditLog
from apps.chat.models import ChatImage, ChatMessage, LabCommentChannel
from apps.courses.models import Topic
from apps.sections.models import Membership, MembershipStatus, Section
from tests.accounts.factories import make_user
from tests.chat.test_com_01_realtime import StaffWs
from tests.sections.factories import (
    decide_membership,
    make_instructor,
    make_membership,
    make_section,
)
from tests.sections.test_acc_05_realtime import WsClient

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _member(section: Section | None = None, status: str = MembershipStatus.APPROVED) -> Membership:
    m = make_membership(section=section or make_section(), student=make_user())
    if status != MembershipStatus.PENDING:
        decide_membership(m, status)
    return m


def _client(user: User | None) -> APIClient:
    client = APIClient()
    if user is not None:
        client.force_authenticate(user)
    return client


def _png_bytes(*, with_metadata: bool = True, size: tuple[int, int] = (24, 24)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(30, 120, 210))
    if with_metadata:
        info = PngImagePlugin.PngInfo()
        info.add_text("Comment", "secret-exif-comment")
        img.save(buf, format="PNG", pnginfo=info)
    else:
        img.save(buf, format="PNG")
    return buf.getvalue()


def test_com_04_direct_messages_recipients_and_visibility() -> None:
    m1 = _member()
    section = m1.section
    m2 = _member(section)
    m3 = _member(section)
    _member(section, status=MembershipStatus.PENDING)
    stranger = _member()

    # Qabul qiluvchilar ro'yxatida faqat o'z guruhi o'qituvchisi va tasdiqlangan kursdoshlar
    rec_res = _client(m1.student).get("/api/me/chat/recipients")
    assert rec_res.status_code == 200
    rec_ids = {r["id"] for r in rec_res.json()["recipients"]}
    assert rec_ids == {section.instructor_id, m2.student_id, m3.student_id}

    # Talaba -> bitta kursdoshga shaxsiy xabar
    dm1 = _client(m1.student).post(
        "/api/me/chat",
        {"text": "Salom m2", "recipient_ids": [m2.student_id]},
        format="json",
    )
    assert dm1.status_code == 201
    assert dm1.json()["scope"] == "direct"
    assert dm1.json()["recipient_ids"] == [m2.student_id]

    # Talaba -> bir nechta (kursdosh + o'qituvchi)
    dm2 = _client(m1.student).post(
        "/api/me/chat",
        {"text": "Savol bor", "recipient_ids": [m2.student_id, section.instructor_id]},
        format="json",
    )
    assert dm2.status_code == 201

    # O'qituvchi -> bir nechta talaba
    dm3 = _client(section.instructor).post(
        f"/api/sections/{section.pk}/chat",
        {"text": "Vazifa", "recipient_ids": [m2.student_id, m3.student_id]},
        format="json",
    )
    assert dm3.status_code == 201

    # Ko'rish izolatsiyasi (IDOR)
    m1_texts = [m["text"] for m in _client(m1.student).get("/api/me/chat").json()["messages"]]
    m2_texts = [m["text"] for m in _client(m2.student).get("/api/me/chat").json()["messages"]]
    m3_texts = [m["text"] for m in _client(m3.student).get("/api/me/chat").json()["messages"]]
    inst_texts = [
        m["text"]
        for m in _client(section.instructor)
        .get(f"/api/sections/{section.pk}/chat")
        .json()["messages"]
    ]
    assert set(m1_texts) == {"Salom m2", "Savol bor"}
    assert set(m2_texts) == {"Salom m2", "Savol bor", "Vazifa"}
    assert m3_texts == ["Vazifa"]
    assert set(inst_texts) == {"Savol bor", "Vazifa"}
    assert _client(stranger.student).get("/api/me/chat").json()["messages"] == []

    # scope filtri
    _client(m1.student).post("/api/me/chat", {"text": "Umumiy"}, format="json")
    sec_only = _client(m1.student).get("/api/me/chat?scope=section").json()["messages"]
    assert [m["text"] for m in sec_only] == ["Umumiy"]


def test_com_04_direct_message_validation_and_idor() -> None:
    m1 = _member()
    section = m1.section
    pending = _member(section, status=MembershipStatus.PENDING)
    stranger = _member()
    stranger_instructor = make_instructor()
    admin = make_user(role=Role.ADMIN, direction=None)

    client = _client(m1.student)
    bad_payloads = [
        {"text": "x", "recipient_ids": []},
        {"text": "x", "recipient_ids": [m1.student_id]},  # faqat o'ziga
        {"text": "x", "recipient_ids": [pending.student_id]},  # kutilayotgan
        {"text": "x", "recipient_ids": [stranger.student_id]},  # begona guruh
        {"text": "x", "recipient_ids": [stranger_instructor.pk]},  # begona o'qituvchi
        {"text": "x", "recipient_ids": [admin.pk]},  # guruhdan tashqari admin
        {"text": "x", "recipient_ids": "not-a-list"},
    ]
    for payload in bad_payloads:
        assert client.post("/api/me/chat", payload, format="json").status_code == 400


def test_com_04_image_upload_reencodes_and_enforces_idor() -> None:
    m1 = _member()
    section = m1.section
    m2 = _member(section)
    m3 = _member(section)
    stranger = _member()

    # Shaxsiy rasm (matnsiz ham ruxsat, metadata olib tashlanadi)
    raw = _png_bytes(with_metadata=True)
    assert b"secret-exif-comment" in raw
    upload = SimpleUploadedFile("plot.png", raw, content_type="image/png")
    res = _client(m1.student).post(
        "/api/me/chat",
        {"text": "", "recipient_ids": [m2.student_id], "image": upload},
        format="multipart",
    )
    assert res.status_code == 201
    msg_id = res.json()["id"]
    img_url = res.json()["image_url"]
    assert img_url == f"/api/chat/images/{msg_id}"

    # Qayta kodlangan baytlarda metadata yo'q va Pillow ochadi
    saved = ChatImage.objects.get(message_id=msg_id)
    assert b"secret-exif-comment" not in bytes(saved.data)
    with Image.open(io.BytesIO(bytes(saved.data))) as decoded:
        assert decoded.format == "PNG"
        assert decoded.size == (24, 24)

    # Faqat yuboruvchi va qabul qiluvchi ko'radi (m3, inst, stranger -> 404)
    img_ok = _client(m2.student).get(img_url)
    assert img_ok.status_code == 200
    assert img_ok["X-Content-Type-Options"] == "nosniff"
    # #494: chuqur himoya — brauzer rasmni hujjat sifatida ochsa ham skript/ulanish yo'q
    assert img_ok["Content-Security-Policy"] == "sandbox; default-src 'none'"
    assert "no-store" in img_ok["Cache-Control"]
    assert _client(m1.student).get(img_url).status_code == 200
    assert _client(m3.student).get(img_url).status_code == 404
    assert _client(section.instructor).get(img_url).status_code == 404
    assert _client(stranger.student).get(img_url).status_code == 404
    assert _client(None).get(img_url).status_code in (401, 403)

    # O'chirilganda rasm ham yopiladi
    del_res = _client(section.instructor).delete(f"/api/sections/{section.pk}/chat/{msg_id}")
    assert del_res.status_code == 204
    assert _client(m2.student).get(img_url).status_code == 404
    hist = _client(m2.student).get("/api/me/chat").json()["messages"][0]
    assert hist["image_url"] is None

    # Yaroqsiz fayllar: > 2 MB, SVG, buzilgan bayt, bo'sh matn + rasmsiz
    big = SimpleUploadedFile(
        "big.png", b"\x89PNG\r\n\x1a\n" + b"0" * (2 * 1024 * 1024 + 1), content_type="image/png"
    )
    svg = SimpleUploadedFile(
        "xss.svg",
        b"<svg xmlns='http://www.w3.org/2000/svg'><script>1</script></svg>",
        content_type="image/svg+xml",
    )
    bad_png = SimpleUploadedFile("bad.png", b"not-a-png", content_type="image/png")
    for file in (big, svg, bad_png):
        assert (
            _client(m1.student)
            .post("/api/me/chat", {"text": "x", "image": file}, format="multipart")
            .status_code
            == 400
        )
    assert _client(m1.student).post("/api/me/chat", {"text": ""}, format="json").status_code == 400


def test_com_04_lab_comments_open_close_audit_and_moderation() -> None:
    m1 = _member()
    section = m1.section
    t1 = Topic.objects.create(course=section.course, code="M01", title="M1", order=1)
    Topic.objects.create(course=section.course, code="M02", title="M2", order=2)

    student = _client(m1.student)
    inst = _client(section.instructor)
    lab_url = f"/api/labs/{t1.code}/comments"
    staff_url = f"/api/sections/{section.pk}/labs/{t1.code}/comments"
    state_url = f"/api/sections/{section.pk}/labs/{t1.code}/comments/state"

    r1 = student.post(lab_url, {"text": "Savol M01"}, format="json")
    assert r1.status_code == 201
    assert r1.json()["scope"] == "lab"
    assert r1.json()["topic"] == "M01"
    msg_id = r1.json()["id"]

    # Guruh chatiga aralashmaydi
    assert student.get("/api/me/chat").json()["messages"] == []
    assert [m["text"] for m in student.get(lab_url).json()["messages"]] == ["Savol M01"]
    assert student.get(lab_url).json()["is_open"] is True

    # O'qituvchi kanalni yopadi (audit yoziladi)
    assert student.patch(state_url, {"is_open": False}, format="json").status_code == 403
    close_res = inst.patch(state_url, {"is_open": False}, format="json")
    assert close_res.status_code == 200
    assert close_res.json()["is_open"] is False
    assert LabCommentChannel.objects.get(section=section, topic=t1).is_open is False
    assert AuditLog.objects.filter(action=Action.SECTION_SETTINGS_CHANGED).exists()

    # Yopiq kanalga talaba yoza olmaydi (403), o'qituvchi yozadi
    blocked = student.post(lab_url, {"text": "Yopiqda"}, format="json")
    assert (blocked.status_code, blocked.json()["code"]) == (403, "lab_comments_closed")
    assert inst.post(staff_url, {"text": "Eslatma"}, format="json").status_code == 201

    # Moderatsiya va IDOR
    assert student.delete(f"{staff_url}/{msg_id}").status_code == 403
    assert inst.delete(f"/api/sections/{section.pk}/labs/M02/comments/{msg_id}").status_code == 404
    assert inst.delete(f"{staff_url}/{msg_id}").status_code == 204
    assert AuditLog.objects.filter(action=Action.CHAT_MESSAGE_DELETED).exists()
    assert ChatMessage.objects.get(pk=msg_id).deleted_at is not None


@pytest.mark.django_db(transaction=True)
def test_com_04_realtime_websocket_isolation() -> None:
    m1 = _member()
    section = m1.section
    m2 = _member(section)
    m3 = _member(section)
    t1 = Topic.objects.create(course=section.course, code="M01", title="M1", order=1)

    async def scenario() -> tuple[dict[str, Any], dict[str, Any], bool, bool, dict[str, Any]]:
        ws1 = WsClient(m1.student)
        ws2 = WsClient(m2.student)
        ws3 = WsClient(m3.student)
        staff_ws = StaffWs(section.instructor, section.pk)
        for ws in (ws1, ws2, ws3, staff_ws):
            assert await ws.connect()

        # 1. Shaxsiy xabar: faqat m1 va m2 oladi; m3 va o'qituvchi olmaydi
        def send_dm() -> None:
            _client(m1.student).post(
                "/api/me/chat",
                {"text": "Maxfiy", "recipient_ids": [m2.student_id]},
                format="json",
            )

        await sync_to_async(send_dm)()
        ev1 = await ws1.receive_json_from()
        ev2 = await ws2.receive_json_from()
        no3 = await ws3.receive_nothing(timeout=0.4)
        no_staff = await staff_ws.receive_nothing(timeout=0.4)

        # 2. Lab komment kanali holati: guruh a'zolari oladi
        def close_lab() -> None:
            _client(section.instructor).patch(
                f"/api/sections/{section.pk}/labs/{t1.code}/comments/state",
                {"is_open": False},
                format="json",
            )

        await sync_to_async(close_lab)()
        lab_state = await ws1.receive_json_from()
        for ws in (ws1, ws2, ws3, staff_ws):
            await ws.disconnect()
        return ev1, ev2, no3, no_staff, lab_state

    ev1, ev2, no3, no_staff, lab_state = async_to_sync(scenario)()
    assert ev1["type"] == "chat.message"
    assert ev1["message"]["text"] == "Maxfiy"
    # COM-08 (#573): xabar bir xil, suhbat kaliti — har ishtirokchiga nisbatan (o'zidan boshqalar).
    assert ev2["message"] == ev1["message"]
    assert (ev1["thread"], ev2["thread"]) == (
        f"direct:{m2.student_id}",
        f"direct:{m1.student_id}",
    )
    assert ev1["muted"] is ev2["muted"] is False
    assert no3 is True
    assert no_staff is True
    assert lab_state == {"type": "chat.lab_state", "topic": "M01", "is_open": False}


@pytest.mark.django_db(transaction=True)
def test_com_04_migration_is_reversible() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate([("chat", "0002_announcement")])
    executor.loader.build_graph()
    executor.migrate([("chat", "0003_chat_extensions")])
    executor.loader.build_graph()
    executor.migrate([("chat", "0002_announcement")])
    executor.loader.build_graph()
    executor.migrate([("chat", "0003_chat_extensions")])


def test_com_04_oversized_image_rejected_before_pixels_are_decoded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Review (#470): 2 MB ichidagi katta o'lchamli rasm piksellari xotiraga yuklanmaydi.
    from apps.chat.images import InvalidChatImage, process_chat_image

    buf = io.BytesIO()
    Image.new("L", (5000, 1)).save(buf, format="PNG")

    def no_load(self: Any) -> None:
        raise AssertionError("piksellar dekodlanmasligi kerak")

    monkeypatch.setattr("PIL.ImageFile.ImageFile.load", no_load)
    upload = SimpleUploadedFile("big.png", buf.getvalue(), content_type="image/png")
    with pytest.raises(InvalidChatImage, match="4096"):
        process_chat_image(upload)


def test_com_04_494_pixel_limit_rejects_large_area_before_decode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """#494: tomonlar <= 4096, lekin maydon > 8,3 MP (4K skrinshot) — dekodlanmasdan rad etiladi."""
    from apps.chat.images import MAX_IMAGE_PIXELS, InvalidChatImage, process_chat_image

    assert MAX_IMAGE_PIXELS == 3840 * 2160
    buf = io.BytesIO()
    Image.new("L", (4000, 2200)).save(buf, format="PNG")

    def no_load(self: Any) -> None:
        raise AssertionError("piksellar dekodlanmasligi kerak")

    monkeypatch.setattr("PIL.ImageFile.ImageFile.load", no_load)
    upload = SimpleUploadedFile("wide.png", buf.getvalue(), content_type="image/png")
    with pytest.raises(InvalidChatImage, match="megapiksel"):
        process_chat_image(upload)


def test_com_04_494_4k_screenshot_accepted() -> None:
    from apps.chat.images import process_chat_image

    buf = io.BytesIO()
    Image.new("L", (3840, 2160)).save(buf, format="PNG")
    result = process_chat_image(SimpleUploadedFile("s.png", buf.getvalue()))
    assert (result.width, result.height) == (3840, 2160)


def test_com_04_494_global_pillow_limit_not_mutated(monkeypatch: pytest.MonkeyPatch) -> None:
    """#494: `Image.MAX_IMAGE_PIXELS` process-global — so'rovda o'zgartirilmaydi (poyga)."""
    from apps.chat import images

    before = Image.MAX_IMAGE_PIXELS
    seen: list[int | None] = []
    real_open = Image.open

    def spy(*args: Any, **kwargs: Any) -> Any:
        seen.append(Image.MAX_IMAGE_PIXELS)
        return real_open(*args, **kwargs)

    monkeypatch.setattr(Image, "open", spy)
    images.process_chat_image(SimpleUploadedFile("a.png", _png_bytes()))
    assert seen == [before]
    assert before == Image.MAX_IMAGE_PIXELS
