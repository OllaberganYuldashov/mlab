"""Backend testlari uchun umumiy fixture'lar (NFR-14)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from apps.sections.models import Membership, MembershipStatus
from tests.sections.factories import decide_membership


@pytest.fixture
def approve_membership() -> Callable[[Membership], Membership]:
    """A'zolikni bitta vaqt manbai bilan tasdiqlaydi (Docker/Windows soat siljishiga chidamli)."""
    return lambda m: decide_membership(m, MembershipStatus.APPROVED)
