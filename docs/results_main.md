# Main results: causal forest, held-out tests and industry ranking (2026-12-14)

Units: bp per one-SD CPI surprise. 329,414 stock-releases, 3,661 stocks, 190 releases (2010-2025).
Standard errors are clustered by release. All tables: `results/forest/tables.md`;
LaTeX version (not compiled here): `paper/paper3_tables.tex`. Notebooks 04-08.

## Findings

1. **Average effect is negative, but may be market beta.** Forest average effect on day 0: core -10.8 (4.3),
   headline -14.7 (6.3). With beta-adjusted returns: -5.2 (5.0) and -8.8 (7.4), not significant.
2. **Held-out ranking is positive but imprecise.** Median AUTOC, core day 0: 11.5 (typical SE 7.0), positive in 5 of 5
   year partitions, significant in 1. The forest does not reliably beat a market-beta ranking or the
   interacted linear model.
3. **Exposure differences show up in high inflation (YoY CPI > 3%, 45 releases).** Slope of the realized least-minus-most
   exposed portfolio on the surprise, value-weighted, day 0 (Table 7C):

   | ranking | core, high infl. | headline, high infl. | headline, low infl. |
   |---|---|---|---|
   | forest (held-out) | 30.1 (t 1.3) | 98.3 (t 3.6) | 10.6 (t 0.8) |
   | market beta | 76.1 (t 3.0) | 91.1 (t 3.4) | -6.3 (t -0.4) |
   | forest within beta quintiles, beta-adjusted | 14.0 (t 0.8) | 50.1 (t 2.3) | 6.9 (t 0.9) |

   For **core**, the main treatment, plain beta works and the forest does not. For **headline**, the forest
   carries information beyond beta. The doubly robust scores show a high-inflation gap for core too, but
   the realized core portfolios do not confirm it.
4. **Who is exposed (core day 0, held-out ranking):** volatile, high-beta, illiquid, high-turnover, unprofitable stocks.
   This is closer to risk than to duration: ranking on B/M has an AUTOC of about zero.
5. **Industries (notebook 08).** FF12 order for core, day 0, most to least hurt relative to the market: business equipment, other,
   manufacturing, durables, shops, finance, utilities, chemicals, telecom, nondurables, healthcare, energy.
   No FF12 industry survives the Holm correction for core. In FF49, **construction** is the clear loser (-37 (10);
   -88 (21) in high inflation), with real estate next; soft drinks, oil and drugs do best.
   - Held-out years: the FF49 ranking holds in high inflation (permutation p = 0.005 in all four
     surprise/window combinations; 0.02 to 0.09 beta-adjusted). Over all releases it holds for headline day 0
     (p = 0.01) but not for core (p = 0.17 and 0.37). FF12 is mostly too coarse.
   - The forest's own industry averages agree only weakly with these portfolios (rank correlation
     -0.17 to 0.38). It weights stocks equally and covers few utilities and financials.

## Limits

- The high-inflation sample is 45 releases (18 hot on core), largely one episode.
- Year partitions: 5 for core day 0, 2 for the other specifications (the shells plan 10). Partitions reuse the same data.
- Many specifications were examined. The headline high-inflation result was found, not pre-specified.
- Not done: permutation test of the forest AUTOC (A4), FOMC panels, implied duration and floating-rate debt.
- The unclustered forest (A5) keeps the clustered nuisance estimates. A fully unclustered forest memorizes
  the surprise, which is constant within a date, and cannot estimate an effect.
