"""Develop reported losses to ultimate using selected LDFs + tail."""

from __future__ import annotations

from .loaders import LDFConfig


def adjusted_tail_factor(tail_factor: float, sensitivity_mult: float) -> float:
    """Excess-tail multiplier: adjusted = 1 + (tail - 1) * mult."""
    return 1.0 + (tail_factor - 1.0) * sensitivity_mult


def ultimate_for(
    cumulative_reported: float,
    dev_months: int,
    ldf: LDFConfig,
    tail_sensitivity_mult: float = 1.0,
) -> float:
    """Project an AY's reported losses observed at `dev_months` to ultimate.

    ultimate = (reported / development_pct[dev_months]) * adjusted_tail
    """
    pct = ldf.development_pct.get(dev_months)
    if pct is None or pct <= 0:
        raise ValueError(f"No development_pct for dev_months={dev_months}")
    tail = adjusted_tail_factor(ldf.tail_factor, tail_sensitivity_mult)
    return cumulative_reported / pct * tail


def latest_observed_dev(accident_year: int, valuation_ay: int) -> int:
    """Months of development observable at end of valuation_ay's calendar year."""
    return 12 + (valuation_ay - accident_year) * 12
