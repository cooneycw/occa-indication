from occa_indication.trend import ay_midpoint, trend_factor, years_between
from datetime import date


def test_ay_midpoint():
    assert ay_midpoint(2024) == date(2024, 7, 1)


def test_years_between_full_year():
    assert abs(years_between(date(2024, 7, 1), date(2025, 7, 1)) - 1.0) < 1e-3


def test_trend_factor_pure_past():
    # AY 2023 mid = 2023-07-01. trended_to = 2024-07-01 → 1 year past.
    # No future component (future = trended_to).
    # past 5%, future 0% -> factor = 1.05^1 * 1.0^0.something
    f = trend_factor(
        accident_year=2023,
        past_annual=0.05,
        future_annual=0.00,
        trended_to_iso="2024-07-01",
        future_policy_midpoint_iso="2024-07-01",
    )
    assert abs(f - 1.05) < 1e-3


def test_trend_factor_pure_future():
    # AY 2024 mid = 2024-07-01. trended_to = 2024-07-01 → 0 past years.
    # future_mid = 2026-07-01 → 2 future years. future = 4%.
    # factor = 1.0^0 * 1.04^2 = 1.0816
    f = trend_factor(
        accident_year=2024,
        past_annual=0.05,
        future_annual=0.04,
        trended_to_iso="2024-07-01",
        future_policy_midpoint_iso="2026-07-01",
    )
    assert abs(f - 1.0816) < 1e-3


def test_trend_factor_combined_with_sensitivity():
    # AY 2023, +1pp sensitivity bump. past 4% -> 5%; future 4% -> 5%.
    # 1 yr past * 1.5 yr future = 1.05^1 * 1.05^1.5
    f = trend_factor(
        accident_year=2023,
        past_annual=0.04,
        future_annual=0.04,
        trended_to_iso="2024-07-01",
        future_policy_midpoint_iso="2026-01-01",
        trend_sensitivity_add=0.01,
    )
    expected = (1.05 ** 1.0) * (1.05 ** 1.504)  # ~1.504 = (2026-01-01 - 2024-07-01)/365.25
    assert abs(f - expected) < 1e-3
