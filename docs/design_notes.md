# Design notes (decisions as of 2026-12-14)

Working title: *Who Pays for Inflation News? Heterogeneous Stock Responses to CPI Surprises* (Reza Zamani).

## Scope
- **Main design is CPI only.** FOMC surprises (Bauer–Swanson) are an extension, not a co-equal treatment.

## Treatment
- **Core CPI surprise** (actual minus Bloomberg consensus) is the main treatment; **headline CPI** is a robustness check.
- The **continuous surprise** is primary. A discrete **hot / zero / cool** split is a robustness check.
- **Control:** zero-surprise CPI days. **Cool** days test asymmetry. **Non-announcement days and fake (placebo) dates** are placebo tests.

## Units and identification
- Units are **firm × CPI date**. It is a **within-firm crossover design**: each firm is observed on hot, zero and cool release days.
- Moderators: the 46 Chen–Pelger–Zhu characteristics (measured before the release) plus the macro state (inflation level, high-inflation regime, Fed tightening, fed funds rate, VIX, recession, term spread, default spread, dividend–price ratio).

## Outcome windows
| Window | Role |
|---|---|
| Day 0 | Main |
| 0 to +1 | Main, allows for slow reaction |
| +2 to +5 | Drift |
| −5 to −1 | Placebo (pre-trend) |

## Estimation and validation
- Causal forest (GRF), standard errors **clustered by date**.
- **Validate on held-out years** (whole years out of sample).
- Benchmarks for ranking predicted exposure: **random**, **market beta**, **duration / book-to-market**, and a **fully interacted linear model**.
- Economic magnitude: a **long-short hedge portfolio** sorted on predicted CPI exposure.

## Data
- Bloomberg CPI releases 2010–2026: about **195 releases**; on headline MoM roughly **62 zero, 65 hot, 68 cool**. About one third of surprises are exactly zero because of rounding to 0.1 pp.
- CRSP daily returns, CPZ characteristics, FRED macro series. See `data/README.md`.
- **Caveat:** the high-inflation regime has only about **36 releases**, so regime-specific effects will be imprecise.

## Next step
- **Pilot test of the duration spread:** do long-duration (growth, low-payout) stocks fall more than short-duration stocks on hot core CPI days?

## Tables
- Table shells: `paper/paper3_table_shells.tex` / `.pdf` (no numbers yet).
