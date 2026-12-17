# Pilot results: do characteristic spreads respond to CPI surprises? (2026-12-14)

Feasibility check before building the causal forest. Code: `code/01_cpi_surprises.py`, `02_stock_panel.py`,
`03_pilot_portfolio_sorts.py` (notebooks with outputs in `notebooks/`) (run with the repo's `.venv`, Python 3.11; see the
note at the end). Full tables: [`docs/pilot/tables.md`](pilot/tables.md).

## Bottom line

- **There is signal, but it is in the valuation-based duration measure, not in book-to-market alone.**
  A long-minus-short duration spread sorted on a composite of valuation ratios (low B/M, E/P,
  CF/P, D/P, S/P = long duration) falls by about **15-21 bp per 1 SD surprise on day 0** and
  **32-35 bp over days 0 to +1**. The day 0 to +1 result is significant at 5% for core and
  headline, EW and VW. On day 0 the core VW estimate (-14.9, SE 10.8) is not significant; the
  other three are. The plain B/M spread is negative but small and insignificant (-2 to -11 bp).
- **Headline works at least as well as core.** The market itself falls 28 bp per SD headline
  surprise on day 0 (t ≈ 2.4) but only 18 bp per SD core surprise (t ≈ 1.6). Headline and core
  surprises are correlated 0.70. Core should stay the main treatment for the economics, but
  it is not the stronger one in this sample.
- **The response partly reverses.** The duration spread falls on days 0 to +1 and climbs back
  by day +5 (days +2 to +5: +30 to +36 bp per SD, significant). The pre-release placebo
  (days −5 to −1) is not significant at 5% for any sort
  (VW leverage on core is at 10%: 20.3, SE 11.9).
- **Leverage matters with a sign worth thinking about.** Value-weighted high-leverage stocks
  *outperform* on hot prints (+12 bp/SD day 0, +24 bp/SD days 0 to +1, both significant),
  consistent with nominal debt being an inflation hedge for large levered firms; equal-weighted
  it flips sign. Size: big firms do relatively better on hot prints (stock-level z×size +16 bp, t ≈ 1.7).
- **Hot / zero / cool is too noisy to say much.** Group means of the day-0 duration spread
  differ by 7–50 bp hot vs cool, significant only for headline with the composite sort
  (t = −2.1). The response looks driven more by cool prints than hot ones, but n ≈ 50–70 per
  group is small.
- **Results lean on 2020–2025.** For the B/M spread the slope is ~0 in 2010–2019 and −8 to
  −21 bp in 2020–2025 / 2021–2023 (insignificant with 36–70 releases).

**Implication for the causal forest.** The average effects are modest (one SD surprise moves the
market ~20–30 bp and the duration spread ~15–35 bp), but there is real cross-sectional
heterogeneity along valuation, leverage and size, which is exactly what the forest should
pick up. Three design changes follow: (1) use **day 0 to +1** as a co-main window, since day 0
alone misses much of the move; (2) keep headline as a **parallel** treatment, not only a
robustness check; (3) give the forest the **macro state / period** as a moderator, since the
effect appears concentrated after 2020. The B/M-only benchmark will be weak; the valuation
composite is the benchmark to beat. The reversal by day +5 should be reported (drift window).

## Data built

| Item | Detail |
|---|---|
| CPI surprises | Bloomberg ECO `CPI CHNG Index` (headline MoM) and `CPUPXCHG Index` (core MoM): actual − survey median, 197 releases 2010-01 to 2026-07; 190 used (CRSP ends 2025-12). Standardized by full-sample SD (headline 0.120 pp, core 0.117 pp), not demeaned, so zero stays zero. Hot / zero / cool uses ±0.05 pp (a few 2026 surveys have two decimals). Headline: 52 hot, 78 zero, 67 cool; core: 51 / 74 / 72 (all 197). |
| Day 0 | Release day (8:30 ET, before the open). Two releases fell on Good Friday (2017-04-14, 2020-04-10); day 0 is the next trading day. |
| CRSP daily | WRDS `crsp.dsf_v2` (CIZ) for trading days −5 to +5 around each release: 2,090 days, 8.0M stock-days, ~3,800 stocks per day. Common stocks on NYSE/AMEX/NASDAQ (CIZ equivalent of shrcd 10/11, exchcd 1–3). Market = VW average of this universe (prior-day cap); matches Fama–French Mkt with correlation 1.000. |
| Characteristics | CPZ rank-normalized panel (`panel_ranked.parquet`, ~2,100 stocks/month). Row `ym` holds characteristics known at end of `ym−1`, so the release month's row is pre-release. Sorts: `dur_bm` = −B/M; `dur_val` = −mean rank of B/M, E/P, CF/P, D/P, S/P; size = LME; leverage = Lev. 329k stock × release observations. |
| Returns | Market-adjusted (return − VW market), summed over the window. Portfolios: quintiles within release, Q5 − Q1. One observation per release, so HC1 SEs are clustered by date. Stock-level regressions cluster by release date. |

## Key tables (bp per 1 SD surprise; SE in parentheses; * 10%, ** 5%, *** 1%)

**Market (VW) return**

| window | core | headline |
|---|---|---|
| day 0 | −18.2 (11.3) | −28.3** (11.7) |
| day 0 to +1 | −23.9* (12.3) | −37.2** (17.5) |
| days −5 to −1 (placebo) | −29.1 (19.2) | 2.6 (17.4) |

**Long-minus-short duration spread, VW (EW in tables.md)**

| sort | window | core | headline |
|---|---|---|---|
| B/M | day 0 | −2.9 (9.5) | −5.2 (8.9) |
| B/M | day 0 to +1 | −6.5 (13.8) | −10.4 (12.7) |
| B/M | days −5 to −1 | 2.6 (25.1) | −20.2 (19.2) |
| valuation composite | day 0 | −14.9 (10.8) | −21.4** (10.2) |
| valuation composite | day 0 to +1 | −31.9** (15.3) | −34.7** (14.4) |
| valuation composite | days −5 to −1 | −6.3 (29.4) | −21.8 (21.3) |
| valuation composite | days +2 to +5 | 35.6** (13.8) | 31.9** (13.8) |
| high − low leverage | day 0 to +1 | 23.5*** (8.8) | 24.1*** (8.9) |

EW composite spread on day 0: −16.3** core, −18.2*** headline.
Dropping the 9 releases with |z| > 2 leaves the composite day 0 to +1 slope at −39 bp (SE 19).

**Stock-level pooled regression** (xret on z, characteristic ranks and z × characteristic; clustered by date)

| term | core day 0 | core day 0 to +1 | headline day 0 | headline day 0 to +1 |
|---|---|---|---|---|
| z × duration (−B/M) | −9.4 (8.4) | −14.1 (10.2) | −15.2** (7.2) | −24.1** (9.9) |
| z × size | 15.7* (9.2) | 21.7** (9.4) | 10.8 (9.1) | 18.9 (11.6) |
| z × leverage | −8.6** (4.4) | −1.7 (6.9) | −11.7** (5.0) | −7.6 (8.0) |

(Stock-level is equal-weighted, which is why the leverage term is negative here and positive in the VW spread.)

## Figures

![Spread vs surprise](pilot/fig1_spread_scatter.png)
![Quintile responses](pilot/fig2_quintile_betas.png)
![Event time](pilot/fig3_event_time.png)

## Caveats

- 190 releases and about a third of surprises are exactly zero, so the continuous slope is
  identified by roughly 120 nonzero releases; magnitudes have wide intervals.
- Market adjustment is simple (return − market), not beta-adjusted. Part of the spread response
  may be a beta difference; the forest should include `MktBeta` as a moderator and the linear
  benchmark should control for it.
- Only the CPZ universe (stocks with all 46 characteristics) is used for sorts.
- Environment: the base anaconda Python 3.14 + pandas 2.2.3 segfaults in `pd.to_datetime`, so
  the pilot uses a local `.venv` (Python 3.11; pandas, pyarrow, statsmodels, openpyxl,
  matplotlib, wrds). All data files stay in `data/pilot/` (git-ignored).
