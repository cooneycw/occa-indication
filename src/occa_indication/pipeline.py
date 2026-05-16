"""Orchestrate develop -> trend -> on-level into JSON-ready structures.

The output of `precompute(inputs)` is what the HTML embeds and the JS
consumes. The final indication formula (loss-ratio method with expenses
and profit) runs *client-side* so the slider and radios are instant.
"""

from __future__ import annotations

from .develop import latest_observed_dev, ultimate_for
from .indication import IndicationInputs, indicated_rate_change
from .loaders import Inputs
from .on_level import on_level_premium
from .trend import trend_factor


SENSITIVITY_LEVELS = ["low", "mid", "high"]


def _valuation_ay(accident_years: list[int]) -> int:
    return max(accident_years)


def precompute(inp: Inputs) -> dict:
    val_ay = _valuation_ay(inp.accident_years)

    # 1) On-level EP per (AY, coverage); totals per coverage.
    ay_detail: dict[str, list[dict]] = {c: [] for c in inp.coverages}
    on_level_ep_total: dict[str, float] = {c: 0.0 for c in inp.coverages}

    for cov in inp.coverages:
        for ay in inp.accident_years:
            ep = inp.earned_premium[(ay, cov)]
            ol_factor = inp.on_level[ay]
            ol_ep = on_level_premium(ep, ol_factor)
            on_level_ep_total[cov] += ol_ep
            ay_detail[cov].append({
                "accident_year": ay,
                "earned_premium_000s": ep,
                "earned_car_years": inp.earned_exposures[(ay, cov)],
                "on_level_factor": ol_factor,
                "on_level_ep_000s": ol_ep,
                "observed_dev_months": latest_observed_dev(ay, val_ay),
                "cumulative_reported_000s": inp.triangles[(ay, cov, latest_observed_dev(ay, val_ay))],
            })

    # 2) Per coverage, scenario grid (tail × trend) → trended loss totals.
    by_coverage: dict[str, dict] = {}
    for cov in inp.coverages:
        ldf = inp.ldfs[cov]
        tr = inp.trends[cov]
        cov_block: dict = {
            "on_level_ep_total_000s": on_level_ep_total[cov],
            "tail_factor_central": ldf.tail_factor,
            "trend_selection": {"past_annual": tr.past_annual, "future_annual": tr.future_annual},
            "ay_detail": ay_detail[cov],   # mid×mid ultimates added below
            "scenarios": {},
        }

        scenario_grid = {}
        for tail_lvl in SENSITIVITY_LEVELS:
            tail_mult = inp.tail_sensitivity[tail_lvl]
            ult_by_ay = {}
            for entry in ay_detail[cov]:
                ay = entry["accident_year"]
                reported = entry["cumulative_reported_000s"]
                dev_mo = entry["observed_dev_months"]
                ult_by_ay[ay] = ultimate_for(reported, dev_mo, ldf, tail_mult)

            for trend_lvl in SENSITIVITY_LEVELS:
                trend_add = inp.trend_sensitivity[trend_lvl]
                trended_total = 0.0
                trended_by_ay = {}
                for ay, ult in ult_by_ay.items():
                    f = trend_factor(
                        accident_year=ay,
                        past_annual=tr.past_annual,
                        future_annual=tr.future_annual,
                        trended_to_iso=inp.trended_to_date,
                        future_policy_midpoint_iso=inp.future_policy_midpoint,
                        trend_sensitivity_add=trend_add,
                    )
                    trended = ult * f
                    trended_by_ay[ay] = trended
                    trended_total += trended
                key = f"tail_{tail_lvl}_trend_{trend_lvl}"
                scenario_grid[key] = {
                    "trended_loss_total_000s": trended_total,
                    "ultimate_by_ay_000s": ult_by_ay,
                    "trended_by_ay_000s": trended_by_ay,
                }

        cov_block["scenarios"] = scenario_grid

        # Annotate ay_detail with mid×mid figures for the Trends tab tables.
        mid_scen = scenario_grid["tail_mid_trend_mid"]
        for entry in ay_detail[cov]:
            ay = entry["accident_year"]
            entry["ultimate_loss_000s_mid"] = mid_scen["ultimate_by_ay_000s"][ay]
            entry["trended_loss_000s_mid"] = mid_scen["trended_by_ay_000s"][ay]
            entry["loss_ratio_mid"] = (
                entry["trended_loss_000s_mid"] / entry["on_level_ep_000s"]
                if entry["on_level_ep_000s"] > 0 else 0.0
            )

        by_coverage[cov] = cov_block

    # 3) Indication at default assumptions, all-mid scenario, for a baseline display.
    a = inp.assumptions
    default_indication = compute_indication_snapshot(
        by_coverage=by_coverage,
        var_exp=a["variable_expense_pct"]["mid"],
        fixed_exp=a["fixed_expense_pct"]["mid"],
        inv_offset=a["investment_income_offset_pct"]["mid"],
        profit=a["profit_provision_default"],
        scenario_key="tail_mid_trend_mid",
    )

    return {
        "metadata": {
            "valuation_ay": val_ay,
            "accident_years": inp.accident_years,
            "coverages": inp.coverages,
            "trended_to_date": inp.trended_to_date,
            "future_policy_midpoint": inp.future_policy_midpoint,
        },
        "by_coverage": by_coverage,
        "sensitivity_levels": SENSITIVITY_LEVELS,
        "tail_sensitivity": inp.tail_sensitivity,
        "trend_sensitivity": inp.trend_sensitivity,
        "assumptions": inp.assumptions,
        "default_indication": default_indication,
    }


def compute_indication_snapshot(
    by_coverage: dict,
    var_exp: float,
    fixed_exp: float,
    inv_offset: float,
    profit: float,
    scenario_key: str,
) -> dict:
    """Compute the indication summary for one (scenario, assumption) combination.
    Mirrors what JS does live, used for unit tests and a baseline figure.
    """
    per_cov_indicated = {}
    per_cov_lr = {}
    on_level_ep = {}
    for cov, block in by_coverage.items():
        ol_ep = block["on_level_ep_total_000s"]
        trended = block["scenarios"][scenario_key]["trended_loss_total_000s"]
        lr = trended / ol_ep if ol_ep > 0 else 0.0
        ind = indicated_rate_change(IndicationInputs(
            adjusted_loss_ratio=lr,
            fixed_expense_pct=fixed_exp,
            variable_expense_pct=var_exp,
            profit_provision_pct=profit,
            investment_income_offset_pct=inv_offset,
        ))
        per_cov_lr[cov] = lr
        per_cov_indicated[cov] = ind
        on_level_ep[cov] = ol_ep

    total_ol_ep = sum(on_level_ep.values())
    weighted_indicated_premium = sum(
        on_level_ep[c] * (1.0 + per_cov_indicated[c]) for c in on_level_ep
    )
    industry_indicated = weighted_indicated_premium / total_ol_ep - 1.0

    return {
        "per_coverage_loss_ratio": per_cov_lr,
        "per_coverage_indicated": per_cov_indicated,
        "industry_indicated": industry_indicated,
        "total_on_level_ep_000s": total_ol_ep,
    }
