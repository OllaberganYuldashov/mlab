"""Yakuniy natija javobining shakli (GRD-01): serializer va `FinalScore` → JSON (#635).

`/api/me/score`, o'qituvchi sahifasi (`views_score`) va "Mening ma'lumotlarim" (`reports`) bir xil
komponentni ishlatadi — shuning uchun view modulida emas, shu yerda (view → view importi yo'q,
ARX-08).
Ballar satr ("72.50"): Decimal aniqligi saqlanadi (float yo'q).
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import inline_serializer
from rest_framework import serializers

from apps.grading import final
from config.api import api_datetime


def _points() -> serializers.DecimalField:
    """#414: har maydonga yangi obyekt (umumiy Field'ni drf-spectacular tashlab yuboradi)."""
    return serializers.DecimalField(max_digits=5, decimal_places=2)


class ConfirmedFinalScoreSerializer(serializers.Serializer[dict[str, Any]]):
    score = _points()
    recommended = _points()
    overridden = serializers.BooleanField()
    reason = serializers.CharField()
    confirmed_by = serializers.CharField()
    confirmed_at = serializers.DateTimeField()


class FinalScoreComponentSerializer(serializers.Serializer[dict[str, Any]]):
    """Bitta klass — `FinalScore` va `StaffFinalScore` bir xil komponentni ishlatadi (#560)."""

    key = serializers.ChoiceField(choices=list(final.ORDER))
    weight = serializers.IntegerField()
    percent = _points()
    points = _points()
    available = serializers.BooleanField()


def score_fields() -> dict[str, serializers.Field[Any, Any, Any, Any]]:
    return {
        "total": _points(),
        "recommended": _points(),
        "max": serializers.IntegerField(),
        "components": serializers.ListField(child=FinalScoreComponentSerializer()),
        "confirmed": ConfirmedFinalScoreSerializer(allow_null=True),
    }


ScoreOut = inline_serializer("FinalScore", score_fields())


def score_payload(score: final.FinalScore) -> dict[str, Any]:
    confirmed = None
    if score.confirmed is not None:
        c = score.confirmed
        confirmed = {
            "score": f"{c.score:.2f}",
            "recommended": f"{c.recommended:.2f}",
            "overridden": c.overridden,
            "reason": c.reason,
            "confirmed_by": c.confirmed_by,
            "confirmed_at": api_datetime(c.confirmed_at),
        }
    return {
        "total": f"{score.total:.2f}",
        "recommended": f"{score.recommended:.2f}",
        "max": 100,
        "components": [
            {
                "key": c.key,
                "weight": c.weight,
                "percent": f"{c.percent:.2f}",
                "points": f"{c.points:.2f}",
                "available": c.available,
            }
            for c in score.components
        ],
        "confirmed": confirmed,
    }
