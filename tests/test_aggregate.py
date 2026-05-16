from occa_indication.aggregate import (
    industry_indicated_premium,
    industry_indicated_rate_change,
    weighted_loss_ratio,
)


def test_weighted_loss_ratio():
    # Two coverages: $80 losses on $100 EP, $30 losses on $50 EP.
    # Weighted LR = 110/150 = 0.7333...
    losses = {"A": 80.0, "B": 30.0}
    premium = {"A": 100.0, "B": 50.0}
    assert abs(weighted_loss_ratio(losses, premium) - (110.0 / 150.0)) < 1e-9


def test_industry_indicated_premium():
    # OL EP $100, $50; rate changes +10%, +20%.
    # Indicated premium = 100*1.1 + 50*1.2 = 110 + 60 = 170
    ep = {"A": 100.0, "B": 50.0}
    rc = {"A": 0.10, "B": 0.20}
    assert industry_indicated_premium(ep, rc) == 170.0


def test_industry_indicated_rate_change():
    # Total = 170, base = 150, indicated change = 170/150 - 1 = 0.13333
    ep = {"A": 100.0, "B": 50.0}
    rc = {"A": 0.10, "B": 0.20}
    assert abs(industry_indicated_rate_change(ep, rc) - (170.0 / 150.0 - 1.0)) < 1e-9


def test_industry_aggregation_weighted_not_simple_average():
    # Simple average of +10% and +20% is +15%. Weighted by 100/50 EP, it's +13.33%.
    # This test ensures we are NOT taking a simple mean.
    ep = {"A": 100.0, "B": 50.0}
    rc = {"A": 0.10, "B": 0.20}
    weighted = industry_indicated_rate_change(ep, rc)
    simple_mean = 0.15
    assert abs(weighted - 0.1333) < 1e-3
    assert abs(weighted - simple_mean) > 0.01
