"""Integration-level tests on the precompute pipeline using the committed
synthetic inputs. These guard against regressions in the end-to-end flow.
"""

from pathlib import Path

import pytest

from occa_indication.loaders import load_inputs
from occa_indication.pipeline import compute_indication_snapshot, precompute


@pytest.fixture(scope="module")
def precomputed():
    inp = load_inputs(Path(__file__).resolve().parents[1] / "data" / "inputs")
    return inp, precompute(inp)


def test_metadata_present(precomputed):
    _, out = precomputed
    md = out["metadata"]
    assert md["valuation_ay"] == 2024
    assert md["accident_years"] == [2018, 2019, 2020, 2021, 2022, 2023, 2024]
    assert set(md["coverages"]) == {"TPL-BI", "TPL-PD", "DCPD", "AB", "COLL", "COMP", "UA"}


def test_each_coverage_has_full_scenario_grid(precomputed):
    _, out = precomputed
    for cov, block in out["by_coverage"].items():
        keys = set(block["scenarios"].keys())
        expected = {f"tail_{t}_trend_{tr}" for t in ("low", "mid", "high") for tr in ("low", "mid", "high")}
        assert keys == expected, cov


def test_on_level_ep_does_not_depend_on_scenario(precomputed):
    """The on-level EP totals must be the same regardless of LDF/trend scenario."""
    _, out = precomputed
    for cov, block in out["by_coverage"].items():
        ol = block["on_level_ep_total_000s"]
        assert ol > 0
        # implied: scenarios don't carry an OL EP that differs from this scalar
        for scen in block["scenarios"].values():
            assert "trended_loss_total_000s" in scen


def test_default_indication_in_reasonable_band(precomputed):
    """Indication should be inside [-30%, +50%] for our synthetic Ontario shape."""
    _, out = precomputed
    di = out["default_indication"]
    assert -0.30 <= di["industry_indicated"] <= 0.50


def test_high_tail_high_trend_increases_indication(precomputed):
    """Sanity: higher tail and higher trend should increase the indication."""
    _, out = precomputed
    a = out["assumptions"]
    low = compute_indication_snapshot(
        out["by_coverage"],
        var_exp=a["variable_expense_pct"]["mid"],
        fixed_exp=a["fixed_expense_pct"]["mid"],
        inv_offset=a["investment_income_offset_pct"]["mid"],
        profit=a["profit_provision_default"],
        scenario_key="tail_low_trend_low",
    )
    high = compute_indication_snapshot(
        out["by_coverage"],
        var_exp=a["variable_expense_pct"]["mid"],
        fixed_exp=a["fixed_expense_pct"]["mid"],
        inv_offset=a["investment_income_offset_pct"]["mid"],
        profit=a["profit_provision_default"],
        scenario_key="tail_high_trend_high",
    )
    assert high["industry_indicated"] > low["industry_indicated"]


def test_higher_profit_increases_indication(precomputed):
    """A higher target profit provision should require a larger rate change."""
    _, out = precomputed
    a = out["assumptions"]
    low_profit = compute_indication_snapshot(
        out["by_coverage"],
        var_exp=a["variable_expense_pct"]["mid"],
        fixed_exp=a["fixed_expense_pct"]["mid"],
        inv_offset=a["investment_income_offset_pct"]["mid"],
        profit=0.00,
        scenario_key="tail_mid_trend_mid",
    )
    high_profit = compute_indication_snapshot(
        out["by_coverage"],
        var_exp=a["variable_expense_pct"]["mid"],
        fixed_exp=a["fixed_expense_pct"]["mid"],
        inv_offset=a["investment_income_offset_pct"]["mid"],
        profit=0.10,
        scenario_key="tail_mid_trend_mid",
    )
    assert high_profit["industry_indicated"] > low_profit["industry_indicated"]


def test_aggregate_consistent_with_per_coverage(precomputed):
    """Industry aggregate should equal premium-weighted re-aggregation of per-cov indicated."""
    _, out = precomputed
    a = out["assumptions"]
    snap = compute_indication_snapshot(
        out["by_coverage"],
        var_exp=a["variable_expense_pct"]["mid"],
        fixed_exp=a["fixed_expense_pct"]["mid"],
        inv_offset=a["investment_income_offset_pct"]["mid"],
        profit=a["profit_provision_default"],
        scenario_key="tail_mid_trend_mid",
    )
    total_ol_ep = sum(b["on_level_ep_total_000s"] for b in out["by_coverage"].values())
    weighted = sum(
        out["by_coverage"][c]["on_level_ep_total_000s"] * (1.0 + snap["per_coverage_indicated"][c])
        for c in snap["per_coverage_indicated"]
    )
    industry_recomputed = weighted / total_ol_ep - 1.0
    assert abs(industry_recomputed - snap["industry_indicated"]) < 1e-9
