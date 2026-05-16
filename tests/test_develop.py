from occa_indication.develop import adjusted_tail_factor, latest_observed_dev, ultimate_for
from occa_indication.loaders import LDFConfig


def test_adjusted_tail_low_mid_high():
    # tail = 1.030 means 3% extra development beyond the curve's last column.
    # low (0.5)  -> +1.5%  -> 1.015
    # mid (1.0)  -> +3.0%  -> 1.030
    # high (1.5) -> +4.5%  -> 1.045
    assert abs(adjusted_tail_factor(1.030, 0.5) - 1.015) < 1e-9
    assert abs(adjusted_tail_factor(1.030, 1.0) - 1.030) < 1e-9
    assert abs(adjusted_tail_factor(1.030, 1.5) - 1.045) < 1e-9


def test_adjusted_tail_no_tail_coverage():
    # If central tail is 1.0, sensitivity multiplier has no effect.
    assert adjusted_tail_factor(1.0, 0.5) == 1.0
    assert adjusted_tail_factor(1.0, 1.5) == 1.0


def test_ultimate_for_simple():
    # Reported $250 at 12 mo where 25% of ultimate is reported, no tail.
    # Expected ultimate: 250 / 0.25 * 1.0 = 1000.
    ldf = LDFConfig(development_pct={12: 0.25, 24: 0.50}, tail_factor=1.0)
    assert ultimate_for(250.0, 12, ldf, tail_sensitivity_mult=1.0) == 1000.0


def test_ultimate_for_with_tail():
    # Reported $980 at 84 mo, 98% reported, tail 1.020 (mid).
    # Ultimate = 980 / 0.98 * 1.020 = 1020.0
    ldf = LDFConfig(development_pct={84: 0.98}, tail_factor=1.020)
    assert abs(ultimate_for(980.0, 84, ldf, 1.0) - 1020.0) < 1e-9


def test_ultimate_for_high_tail_sensitivity():
    # high (1.5) on tail=1.020 -> adjusted = 1.030
    # Ultimate = 980 / 0.98 * 1.030 = 1030.0
    ldf = LDFConfig(development_pct={84: 0.98}, tail_factor=1.020)
    assert abs(ultimate_for(980.0, 84, ldf, 1.5) - 1030.0) < 1e-9


def test_latest_observed_dev():
    # AY 2024 at val_ay 2024: 12 months of development.
    # AY 2018 at val_ay 2024: 12 + 6*12 = 84 months.
    assert latest_observed_dev(2024, 2024) == 12
    assert latest_observed_dev(2018, 2024) == 84
    assert latest_observed_dev(2021, 2024) == 48
