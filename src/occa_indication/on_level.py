"""Apply on-level factors to earned premium."""

from __future__ import annotations


def on_level_premium(earned_premium: float, factor: float) -> float:
    return earned_premium * factor
