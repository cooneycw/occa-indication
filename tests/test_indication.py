import pytest
from occa_indication.indication import IndicationInputs, indicated_rate_change


def test_indication_basic():
    # LR=0.70, fixed=0.05, var=0.18, profit=0.06, no inv offset.
    # numerator = 0.70 + 0.05 = 0.75
    # denominator = 1 - 0.18 - 0.06 = 0.76
    # indicated = 0.75/0.76 - 1 = -0.01316
    i = IndicationInputs(
        adjusted_loss_ratio=0.70,
        fixed_expense_pct=0.05,
        variable_expense_pct=0.18,
        profit_provision_pct=0.06,
    )
    result = indicated_rate_change(i)
    assert abs(result - (0.75 / 0.76 - 1.0)) < 1e-9


def test_indication_with_investment_offset():
    # Same as above but inv offset = 0.02
    # numerator = 0.70 + 0.05 - 0.02 = 0.73
    # denominator = 0.76
    # indicated = 0.73/0.76 - 1
    i = IndicationInputs(
        adjusted_loss_ratio=0.70,
        fixed_expense_pct=0.05,
        variable_expense_pct=0.18,
        profit_provision_pct=0.06,
        investment_income_offset_pct=0.02,
    )
    result = indicated_rate_change(i)
    assert abs(result - (0.73 / 0.76 - 1.0)) < 1e-9


def test_indication_high_lr_positive_change():
    # LR=0.85, others as above -> positive indication
    i = IndicationInputs(
        adjusted_loss_ratio=0.85,
        fixed_expense_pct=0.07,
        variable_expense_pct=0.18,
        profit_provision_pct=0.06,
    )
    result = indicated_rate_change(i)
    assert result > 0.20


def test_indication_denominator_must_be_positive():
    # var + profit = 1.0 -> denom = 0 -> error
    i = IndicationInputs(
        adjusted_loss_ratio=0.85,
        fixed_expense_pct=0.07,
        variable_expense_pct=0.50,
        profit_provision_pct=0.50,
    )
    with pytest.raises(ValueError):
        indicated_rate_change(i)
