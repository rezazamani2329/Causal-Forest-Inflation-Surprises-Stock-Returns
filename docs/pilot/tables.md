## 1. Market (VW CRSP common stocks) return on the standardized surprise, bp per 1 SD
| window | core | headline | N |
|---|---|---|---|
| d0 |  -18.2 (11.3) |  -28.3** (11.7) | 190 |
| d0_1 |  -23.9* (12.3) |  -37.2** (17.5) | 190 |
| pre_m5_m1 |  -29.1 (19.2) |    2.6 (17.4) | 190 |
| post_2_5 |    3.4 (11.4) |   -4.5 (13.6) | 190 |

## 2. Q5 minus Q1 spread (market-adjusted) on the standardized surprise, bp per 1 SD
Q5 = long duration (low B/M or low valuation ratios), big, high leverage. HC1 SEs, one obs per release.

| sort | window | core EW | core VW | headline EW | headline VW | N |
|---|---|---|---|---|---|---|
| dur_bm | d0 |   -1.7 (6.9) |   -2.9 (9.5) |   -8.2 (6.3) |   -5.2 (8.9) | 190 |
| dur_bm | d0_1 |   -3.0 (7.9) |   -6.5 (13.8) |  -11.2 (8.2) |  -10.4 (12.7) | 190 |
| dur_bm | pre_m5_m1 |   -6.1 (19.3) |    2.6 (25.1) |   -4.6 (16.2) |  -20.2 (19.2) | 190 |
| dur_bm | post_2_5 |   13.6 (13.0) |   27.0* (16.3) |   19.1 (12.5) |   37.5** (18.3) | 190 |
| dur_val | d0 |  -16.3** (7.0) |  -14.9 (10.8) |  -18.2*** (6.4) |  -21.4** (10.2) | 190 |
| dur_val | d0_1 |  -34.1*** (10.9) |  -31.9** (15.3) |  -35.1*** (10.1) |  -34.7** (14.4) | 190 |
| dur_val | pre_m5_m1 |  -27.2 (24.9) |   -6.3 (29.4) |  -22.5 (19.8) |  -21.8 (21.3) | 190 |
| dur_val | post_2_5 |   30.7** (12.7) |   35.6** (13.8) |   22.6** (10.7) |   31.9** (13.8) | 190 |
| size | d0 |    6.7 (8.0) |    6.4 (8.0) |   -2.4 (7.7) |    1.6 (8.2) | 190 |
| size | d0_1 |   13.3* (7.9) |    7.3 (9.2) |    4.8 (9.8) |    2.6 (10.4) | 190 |
| size | pre_m5_m1 |    9.0 (20.5) |   17.6 (25.0) |   11.4 (17.5) |   11.0 (21.1) | 190 |
| size | post_2_5 |    5.7 (16.4) |    9.2 (17.5) |   14.1 (17.0) |   18.0 (19.3) | 190 |
| lev | d0 |   -5.0 (4.3) |   12.2** (6.0) |   -9.0** (4.2) |   13.4** (5.8) | 190 |
| lev | d0_1 |    0.0 (5.8) |   23.5*** (8.8) |   -4.7 (6.5) |   24.1*** (8.9) | 190 |
| lev | pre_m5_m1 |   -2.2 (11.9) |   20.3* (11.9) |    8.3 (9.3) |   17.0 (11.2) | 190 |
| lev | post_2_5 |  -12.3* (7.4) |  -13.0 (11.5) |  -17.8*** (6.7) |   -6.9 (11.4) | 190 |

## 3. Hot / zero / cool group means of the day-0 duration spread (B/M sort, VW, bp)
| treatment | hot | zero | cool | hot - cool (t) |
|---|---|---|---|---|
| core, dur_bm | 6.4 (17.0, n=50) | 11.3 (10.0, n=72) | 13.0 (15.4, n=68) | -6.6 (-0.29) |
| core, dur_val | 14.9 (18.7, n=50) | 12.4 (10.1, n=72) | 38.5 (17.8, n=68) | -23.6 (-0.91) |
| headline, dur_bm | 4.7 (16.4, n=52) | 1.9 (10.8, n=73) | 25.2 (15.2, n=65) | -20.5 (-0.92) |
| headline, dur_val | -3.5 (16.8, n=52) | 18.9 (12.3, n=73) | 47.0 (17.1, n=65) | -50.5 (-2.10) |

## 4. Stock-level pooled regression, day 0 and day 0..+1 (market-adjusted return, bp)
xret = a + b z + sum_c (g_c char_c + d_c z*char_c); chars rank-normalized to [-0.5,0.5]; SEs clustered by release date.

| term | core d0 | core d0..+1 | headline d0 | headline d0..+1 |
|---|---|---|---|---|
| z |   -8.7** (3.7) |   -6.8 (6.0) |  -10.5** (4.4) |   -8.4 (6.0) |
| z:dur_bm |   -9.4 (8.4) |  -14.1 (10.2) |  -15.2** (7.2) |  -24.1** (9.9) |
| z:LME |   15.7* (9.2) |   21.7** (9.4) |   10.8 (9.1) |   18.9 (11.6) |
| z:Lev |   -8.6** (4.4) |   -1.7 (6.9) |  -11.7** (5.0) |   -7.6 (8.0) |

N stock-releases (d0): 329414, releases: 190

## 5. Subperiods: day-0 VW duration spread (B/M) on core z, bp per 1 SD
| period | coef | N |
|---|---|---|
| 2010-2019 |    0.1 (8.6) | 120 |
| 2010-2019, headline |   -2.2 (8.1) | 120 |
| 2020-2025 |   -7.7 (13.7) | 70 |
| 2020-2025, headline |  -13.5 (16.0) | 70 |
| 2021-2023 (high inflation) |  -10.1 (16.3) | 36 |
| 2021-2023 (high inflation), headline |  -21.3 (15.7) | 36 |

## 6. Robustness: day-0 and day 0..+1 VW spreads on core z, dropping releases with |z| > 2 (either measure)
| sort | window | all | drop big | N drop big |
|---|---|---|---|---|
| dur_bm | d0 |   -2.9 (9.5) |   -6.0 (13.7) | 181 |
| dur_bm | d0_1 |   -6.5 (13.8) |  -21.6 (17.8) | 181 |
| dur_val | d0 |  -14.9 (10.8) |  -14.3 (14.9) | 181 |
| dur_val | d0_1 |  -31.9** (15.3) |  -39.2** (19.4) | 181 |
| lev | d0 |   12.2** (6.0) |   13.8* (8.0) | 181 |
| lev | d0_1 |   23.5*** (8.8) |   28.0** (11.7) | 181 |

Dropped releases: 2011-08-18, 2017-02-15, 2017-04-14, 2020-08-12, 2021-05-12, 2021-07-13, 2021-11-10, 2022-06-10, 2022-09-13
