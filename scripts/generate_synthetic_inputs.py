"""Generate synthetic earned_premium, earned_exposures and reported-loss
triangles for Ontario PPA, calibrated to plausible industry shape.

Run once after editing parameters; commits CSVs under data/inputs/.

This script will be replaced by a real GISA/FSRA ingestion pipeline once
data sourcing is settled.
"""

from __future__ import annotations

import csv
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "data" / "inputs"

ACCIDENT_YEARS = [2018, 2019, 2020, 2021, 2022, 2023, 2024]
DEV_AGES = [12, 24, 36, 48, 60, 72, 84]
COVERAGES = ["TPL-BI", "TPL-PD", "DCPD", "AB", "COLL", "COMP", "UA"]
VALUATION_AY = 2024  # latest accident year, observed at 12 months

# Coverage share of total industry earned premium (2018 baseline).
COVERAGE_EP_SHARE = {
    "TPL-BI": 0.25,
    "TPL-PD": 0.05,
    "DCPD":   0.15,
    "AB":     0.25,
    "COLL":   0.15,
    "COMP":   0.10,
    "UA":     0.05,
}
TOTAL_EP_2018_M = 14_000  # $M

# Smooth annual growth in EP (combined exposure + rate) over the period.
# Captures: small COVID dip 2020-2021, hard market increases 2022+.
EP_INDEX = {
    2018: 1.000,
    2019: 1.030,
    2020: 1.045,
    2021: 1.020,
    2022: 1.060,
    2023: 1.110,
    2024: 1.180,
}

# Vehicle-year exposures (millions). Compulsory coverages share one base;
# optional coverages (COLL, COMP) have lower take-up.
EXPOSURE_BASE_2018_M = {
    "TPL-BI": 7.00, "TPL-PD": 7.00, "DCPD": 7.00, "AB": 7.00, "UA": 7.00,
    "COLL":   5.00, "COMP":   5.00,
}
EXPOSURE_GROWTH = 0.010  # 1% per year

# Target ultimate loss ratio at base AY (2018), per coverage.
TARGET_BASE_LR = {
    "TPL-BI": 0.95,
    "TPL-PD": 0.50,
    "DCPD":   0.75,
    "AB":     0.90,
    "COLL":   0.75,
    "COMP":   0.65,
    "UA":     0.50,
}

# Multiplier on TARGET_BASE_LR by AY: COVID frequency drop, then severity surge.
AY_LR_MULT = {
    2018: 1.00,
    2019: 1.02,
    2020: 0.85,
    2021: 0.88,
    2022: 1.05,
    2023: 1.08,
    2024: 1.10,
}


def load_dev_pcts():
    with open(INPUTS / "selected_ldfs.yaml") as f:
        ldf_cfg = yaml.safe_load(f)
    return {cov: cfg["development_pct"] for cov, cfg in ldf_cfg["coverages"].items()}


def write_earned_premium():
    rows = []
    for ay in ACCIDENT_YEARS:
        for cov in COVERAGES:
            ep_m = TOTAL_EP_2018_M * EP_INDEX[ay] * COVERAGE_EP_SHARE[cov]
            rows.append({
                "accident_year": ay,
                "coverage": cov,
                "earned_premium_000s": round(ep_m * 1_000, 0),
            })
    _write_csv(INPUTS / "earned_premium.csv", rows)


def write_earned_exposures():
    rows = []
    for ay in ACCIDENT_YEARS:
        years_from_base = ay - 2018
        for cov in COVERAGES:
            base = EXPOSURE_BASE_2018_M[cov]
            exp_m = base * (1 + EXPOSURE_GROWTH) ** years_from_base
            rows.append({
                "accident_year": ay,
                "coverage": cov,
                "earned_car_years": round(exp_m * 1_000_000, 0),
            })
    _write_csv(INPUTS / "earned_exposures.csv", rows)


def write_reported_loss_triangles(ep_lookup):
    """Build cumulative reported-loss triangles by reverse-engineering from a
    'true' ultimate (= EP * target ult LR), applying the dev-pct curve.
    Only cells observable at the valuation date are emitted (lower-triangle).
    """
    dev_pcts = load_dev_pcts()
    rows = []
    for ay in ACCIDENT_YEARS:
        # months of development observable at valuation date
        max_dev = 12 + (VALUATION_AY - ay) * 12
        for cov in COVERAGES:
            ep_000s = ep_lookup[(ay, cov)]
            # 'true' ultimate (in $000s)
            true_ult = ep_000s * TARGET_BASE_LR[cov] * AY_LR_MULT[ay]
            for dev in DEV_AGES:
                if dev > max_dev:
                    continue
                pct = dev_pcts[cov].get(dev, 1.000)
                reported = true_ult * pct
                rows.append({
                    "accident_year": ay,
                    "coverage": cov,
                    "dev_months": dev,
                    "cumulative_reported_000s": round(reported, 0),
                })
    _write_csv(INPUTS / "reported_loss_triangles.csv", rows)


def _write_csv(path: Path, rows: list[dict]):
    if not rows:
        raise ValueError(f"No rows for {path}")
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows):>4} rows -> {path.relative_to(ROOT)}")


def main():
    write_earned_premium()
    ep_lookup = {}
    with open(INPUTS / "earned_premium.csv") as f:
        for r in csv.DictReader(f):
            ep_lookup[(int(r["accident_year"]), r["coverage"])] = float(r["earned_premium_000s"])
    write_earned_exposures()
    write_reported_loss_triangles(ep_lookup)


if __name__ == "__main__":
    main()
