"""Load curated YAML/CSV inputs into plain Python data structures."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class LDFConfig:
    development_pct: dict[int, float]   # dev_months -> fraction reported
    tail_factor: float


@dataclass(frozen=True)
class TrendConfig:
    past_annual: float
    future_annual: float


@dataclass(frozen=True)
class Inputs:
    earned_premium: dict[tuple[int, str], float]      # (AY, cov) -> $000s
    earned_exposures: dict[tuple[int, str], float]    # (AY, cov) -> car-years
    triangles: dict[tuple[int, str, int], float]      # (AY, cov, dev_mo) -> $000s
    ldfs: dict[str, LDFConfig]                        # cov -> LDFConfig
    tail_sensitivity: dict[str, float]                # low/mid/high -> multiplier
    trends: dict[str, TrendConfig]                    # cov -> TrendConfig
    trend_sensitivity: dict[str, float]               # low/mid/high -> additive
    trended_to_date: str
    future_policy_midpoint: str
    on_level: dict[int, float]                        # AY -> factor
    assumptions: dict                                  # raw dict from assumptions.yaml
    coverages: list[str]
    accident_years: list[int]


def _read_csv(path: Path) -> list[dict]:
    with open(path) as f:
        return list(csv.DictReader(f))


def load_inputs(inputs_dir: Path) -> Inputs:
    inputs_dir = Path(inputs_dir)

    ep_rows = _read_csv(inputs_dir / "earned_premium.csv")
    earned_premium = {
        (int(r["accident_year"]), r["coverage"]): float(r["earned_premium_000s"])
        for r in ep_rows
    }

    exp_rows = _read_csv(inputs_dir / "earned_exposures.csv")
    earned_exposures = {
        (int(r["accident_year"]), r["coverage"]): float(r["earned_car_years"])
        for r in exp_rows
    }

    tri_rows = _read_csv(inputs_dir / "reported_loss_triangles.csv")
    triangles = {
        (int(r["accident_year"]), r["coverage"], int(r["dev_months"])): float(r["cumulative_reported_000s"])
        for r in tri_rows
    }

    with open(inputs_dir / "selected_ldfs.yaml") as f:
        ldf_cfg = yaml.safe_load(f)
    ldfs = {
        cov: LDFConfig(
            development_pct={int(k): float(v) for k, v in cfg["development_pct"].items()},
            tail_factor=float(cfg["tail_factor"]),
        )
        for cov, cfg in ldf_cfg["coverages"].items()
    }
    tail_sensitivity = {k: float(v) for k, v in ldf_cfg["tail_sensitivity"].items()}

    with open(inputs_dir / "selected_trends.yaml") as f:
        trend_cfg = yaml.safe_load(f)
    trends = {
        cov: TrendConfig(past_annual=float(cfg["past_annual"]), future_annual=float(cfg["future_annual"]))
        for cov, cfg in trend_cfg["coverages"].items()
    }
    trend_sensitivity = {k: float(v) for k, v in trend_cfg["trend_sensitivity"].items()}

    with open(inputs_dir / "on_level_factors.yaml") as f:
        ol_cfg = yaml.safe_load(f)
    on_level = {int(k): float(v) for k, v in ol_cfg["by_accident_year"].items()}

    with open(inputs_dir / "assumptions.yaml") as f:
        assumptions = yaml.safe_load(f)

    coverages = sorted({c for _, c in earned_premium.keys()})
    accident_years = sorted({a for a, _ in earned_premium.keys()})

    return Inputs(
        earned_premium=earned_premium,
        earned_exposures=earned_exposures,
        triangles=triangles,
        ldfs=ldfs,
        tail_sensitivity=tail_sensitivity,
        trends=trends,
        trend_sensitivity=trend_sensitivity,
        trended_to_date=trend_cfg["trended_to_date"],
        future_policy_midpoint=trend_cfg["future_policy_midpoint"],
        on_level=on_level,
        assumptions=assumptions,
        coverages=coverages,
        accident_years=accident_years,
    )
