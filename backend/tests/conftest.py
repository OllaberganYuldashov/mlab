"""Backend testlari uchun umumiy fixture'lar (NFR-14)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from apps.sections.models import Membership, MembershipStatus
from tests.sections.factories import decide_membership


@pytest.fixture
def approve_membership() -> Callable[[Membership], Membership]:
    """A'zolikni bitta vaqt manbai bilan tasdiqlaydi (Docker/Windows soat siljishiga chidamli)."""
    return lambda m: decide_membership(m, MembershipStatus.APPROVED)


@pytest.fixture
def public_only_content(settings: Any) -> None:
    """Repodagi haqiqiy `content/` ni o'qiydigan testlar uchun (ADR-0014): yopiq kontent bo'lmasa
    ham ishlaydi. To'liq kontent testlari — MLab-content-private CI'sida."""
    settings.MLAB_CONTENT_PUBLIC_ONLY = True
