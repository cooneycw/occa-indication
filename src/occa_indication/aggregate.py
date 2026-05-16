"""Premium-weighted industry aggregation."""

from __future__ import annotations


def weighted_loss_ratio(losses_by_cov: dict[str, float], premium_by_cov: dict[str, float]) -> float:
    total_losses = sum(losses_by_cov.values())
    total_premium = sum(premium_by_cov.values())
    if total_premium <= 0:
        raise ValueError("Total on-level premium must be positive")
    return total_losses / total_premium


def industry_indicated_premium(
    on_level_ep_by_cov: dict[str, float],
    indicated_rate_change_by_cov: dict[str, float],
) -> float:
    return sum(
        on_level_ep_by_cov[c] * (1.0 + indicated_rate_change_by_cov[c])
        for c in on_level_ep_by_cov
    )


def industry_indicated_rate_change(
    on_level_ep_by_cov: dict[str, float],
    indicated_rate_change_by_cov: dict[str, float],
) -> float:
    """Premium-weighted aggregate rate change."""
    indicated = industry_indicated_premium(on_level_ep_by_cov, indicated_rate_change_by_cov)
    base = sum(on_level_ep_by_cov.values())
    if base <= 0:
        raise ValueError("Total on-level premium must be positive")
    return indicated / base - 1.0
