"""Loss-ratio-method rate indication.

This module exposes the *Python-side* indication — useful for unit tests
and for the static report. The interactive HTML re-implements the same
formula in JavaScript so slider/radio changes are instant.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class IndicationInputs:
    adjusted_loss_ratio: float
    fixed_expense_pct: float
    variable_expense_pct: float
    profit_provision_pct: float
    investment_income_offset_pct: float = 0.0


def indicated_rate_change(i: IndicationInputs) -> float:
    """Return the indicated rate change (e.g., 0.075 = +7.5%)."""
    numerator = i.adjusted_loss_ratio + i.fixed_expense_pct - i.investment_income_offset_pct
    denominator = 1.0 - i.variable_expense_pct - i.profit_provision_pct
    if denominator <= 0:
        raise ValueError(
            f"Indication denominator non-positive: var_exp={i.variable_expense_pct}, "
            f"profit={i.profit_provision_pct}"
        )
    return numerator / denominator - 1.0
