"""Trend ultimate losses from AY midpoint to future-policy-period midpoint."""

from __future__ import annotations

from datetime import date


def _parse_date(s: str) -> date:
    return date.fromisoformat(s)


def ay_midpoint(accident_year: int) -> date:
    return date(accident_year, 7, 1)


def years_between(d0: date, d1: date) -> float:
    return (d1 - d0).days / 365.25


def trend_factor(
    accident_year: int,
    past_annual: float,
    future_annual: float,
    trended_to_iso: str,
    future_policy_midpoint_iso: str,
    trend_sensitivity_add: float = 0.0,
) -> float:
    """Combined past + future trend factor for an AY's losses.

    factor = (1 + past_adj) ** yrs_past * (1 + future_adj) ** yrs_future
    where adj = annual + trend_sensitivity_add (additive bump in pp).
    """
    trended_to = _parse_date(trended_to_iso)
    future_mid = _parse_date(future_policy_midpoint_iso)
    yrs_past = years_between(ay_midpoint(accident_year), trended_to)
    yrs_future = years_between(trended_to, future_mid)
    past_adj = past_annual + trend_sensitivity_add
    future_adj = future_annual + trend_sensitivity_add
    return (1 + past_adj) ** yrs_past * (1 + future_adj) ** yrs_future
