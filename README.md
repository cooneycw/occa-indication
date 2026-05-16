# occa-indication

> Companion repository for the talk *Agentic AI for Actuaries* presented at the
> **Ontario Conference of Casualty Actuaries (OCCA) Spring 2026 Conference** on
> **Friday, 8 May 2026**. See [`presentation/`](presentation/) for the deck.
>
> The repo demonstrates blending [GitHub Spec Kit](https://github.com/github/spec-kit)
> style spec-driven development with a real actuarial problem — building an
> illustrative aggregate-book rate indication for Ontario private-passenger
> automobile (PPA) insurance, end-to-end, in one session.

## DISCLAIMER

**This repository is for illustrative and educational purposes only.**
- Inputs are **synthetic** and only loosely calibrated to plausible Ontario PPA
  industry shape.
- Numbers have **not** been reconciled to any GISA, FSRA, IBC, or insurer source.
- Methodology, selections, and outputs have **not** been reviewed by a qualified
  actuary.
- Nothing here constitutes an actuarial opinion, a rate filing, regulatory
  guidance, or investment advice. Do not rely on the figures for any business,
  regulatory, or pricing decision.

## What it does

Renders an interactive single-file HTML — `output/indication.html` — that lets a
viewer move a slider for the underwriting profit target and toggle radio buttons
across low / mid / high sensitivities for variable expense, fixed expense,
investment-income offset, LDF tail strength, and loss-trend selection. The
industry-aggregate indicated rate change and per-coverage breakdown update
client-side in JavaScript.

The page has two tabs:

- **Trends** — selected past + future loss-cost trends per coverage, trended
  ultimate loss ratio by accident year, and cumulative reported-loss development
  pattern.
- **Indication** — controls, big-number industry indication, per-coverage table,
  and an indication-by-coverage bar chart.

## Method (loss-ratio, premium-weighted aggregate)

For each coverage *c* in {TPL-BI, TPL-PD, DCPD, AB, Collision, Comprehensive, UA}:

1. Develop reported losses to ultimate via selected LDFs (+ tail).
2. Trend ultimate losses from AY midpoint → future-policy-period midpoint using
   selected past and future loss-cost trends.
3. On-level historical earned premium to current rate level.
4. Compute adjusted loss ratio *LR<sub>c</sub>*.

Industry aggregate:

```
Indicated rate change = Σ_c [ OL_EP_c · (LR_c + FixedExp − InvOffset) / (1 − VarExp − Profit) ]
                        ──────────────────────────────────────────────────────────────────────  −  1
                                                 Σ_c OL_EP_c
```

Premium-weighted, not an arithmetic mean of per-coverage indications.

## Scope and limitations

- **Aggregate-book illustrative** indication — *not* a regulator-blessed industry
  figure. Each insurer files its own indication with FSRA.
- Experience period: AY 2018–2024, post-2016 AB reform. Trend selections exclude
  2020–2021 COVID-distorted years from past-trend fits in practice.
- All judgmental selections (LDFs, trends, expenses, profit, on-level factors,
  investment offset) are **explicit YAML/CSV inputs** under `data/inputs/`. No
  actuarial values are hardcoded in source.
- v1 inputs are synthetic. Real GISA / FSRA exhibit ingestion is a follow-up.

## Build

```bash
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
pytest                                  # 26 unit tests
python -m occa_indication.build_html    # writes output/indication.html
open output/indication.html
```

## Layout

```
data/inputs/              curated YAML/CSV inputs (source of truth for assumptions)
src/occa_indication/      calc library (loaders, develop, trend, on_level,
                          indication, aggregate, pipeline, build_html)
scripts/                  one-shot synthetic-data generator
web/template.html         Jinja HTML/JS template
tests/                    unit tests with hand-computed expected values
output/indication.html    rendered single-file deliverable
presentation/             OCCA conference deck
```

## Links

- **OCCA**: [Ontario Conference of Casualty Actuaries](https://www.theocca.ca/)
- **GitHub Spec Kit**: [github/spec-kit](https://github.com/github/spec-kit)
