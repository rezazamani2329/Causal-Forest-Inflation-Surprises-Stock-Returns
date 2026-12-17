# Data (not in this repository)

The Bloomberg and WRDS (CRSP, Compustat) data are licensed and are not shared. Nothing in `data/` except this README is tracked by git.

| Source | What | Expected location |
|---|---|---|
| Bloomberg Economic Releases | CPI release dates, actual and survey (consensus) values, headline and core, MoM; about 195 releases 2010–2026 | `data/raw/Bloomberg Economic Releases.xlsx` |
| CRSP daily (WRDS) | Daily stock returns for announcement windows | to be pulled via WRDS |
| CPZ characteristics | 46 firm characteristics in Chen–Pelger–Zhu format (monthly, rank-normalized), extended to 2025 | `data/cpz/` (e.g. `2_panels/panel_ranked.parquet`) |
| FRED / FRED-MD, Welch–Goyal | Macro state: inflation, fed funds rate, VIX, recession, term spread, default spread, dividend–price ratio | `data/cpz/` and FRED downloads |
| Bauer–Swanson (extension) | FOMC monetary policy surprises | public, to be downloaded |

To reproduce, place (or symlink) the files above at these locations.
