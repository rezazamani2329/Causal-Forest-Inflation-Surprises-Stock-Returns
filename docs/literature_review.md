# Related literature for paper 3: causal forests, CPI and FOMC surprises

Dec 14, 2026 · @rezazamani

No published finance paper we found estimates stock-level responses to CPI surprises with a causal forest; the closest work uses linear interactions with a few characteristics, and the only causal-forest papers on macro shocks study firm investment, not announcement returns.

## Our design

Paper 3 is a stock × announcement-date panel. The treatment is the Bloomberg CPI surprise (actual minus consensus), with FOMC surprises as a second treatment. Moderators are the 46 Chen–Pelger–Zhu characteristics plus the macro state (inflation regime, Fed cycle, VIX, recession). The estimator is a causal forest (GRF), clustered by date, with whole years held out. Closeness below is rated High, Medium or Low against this design.

## Causal forests and ML heterogeneity in finance

Causal forests are used in finance, but on policy events or corporate outcomes, not on high-frequency macro announcement returns.

| Paper | Method and finding | Closeness |
| --- | --- | --- |
| [Errico, Pesce and Pollio (2025), "Nonlinearities and Heterogeneity in Firms Response to Aggregate Fluctuations: What Can We Learn from Machine Learning?", ECB WP 3107](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5438235) | GRF on US firms; monetary policy shocks (Fed announcement surprises), GDP and oil shocks; outcomes are sales, investment, employment, debt, with market value as an extension. Responses are strongly nonlinear in firm characteristics; linear models overstate aggregate sensitivity. | High on method and FOMC shocks. Differs: quarterly real outcomes, about 8 characteristics, no CPI news. |
| [Wang and Yang (2022), "The heterogeneous treatment effect of low-carbon city pilot policy on stock return: A generalized random forests approach", Finance Research Letters 47](https://ideas.repec.org/a/eee/finlet/v47y2022ipas154461232200112x.html) | GRF on Chinese stock returns around a one-time climate policy. Low leverage, high profitability and older firms lose more. | Medium: GRF on stock returns, but one event and no macro state. |
| [Gulen, Jens and Page (2026), "Balancing External vs. Internal Validity: An Application of Causal Forest in Finance", Management Science 72(4)](https://www.ebsco.com/articles/business-and-management/4b100ca5-d83f-5316-ba23-38dd97c2f814/balancing-external-vs-internal-validity-an-application-of-causal-forest-in-finance) | Simulations show causal forest beats OLS and RDD under nonlinearity; applied to covenant violations and investment. | Low on topic, useful as a methods citation for finance referees. |
| [Goldsmith-Pinkham and Lyu (2025), "Causal Inference in Financial Event Studies", arXiv 2511.15123](https://arxiv.org/abs/2511.15123) | Shows factor-model abnormal returns are biased when the model is misspecified; proposes synthetic control. Short windows with random timing are fine. | Low on topic; supports our short-window, scheduled-release design. |
| [Wager and Athey (2018), JASA 113(523)](https://arxiv.org/abs/1510.04342) and [Athey, Tibshirani and Wager (2019), "Generalized Random Forests", Annals of Statistics](https://arxiv.org/abs/1610.01271) | The causal forest and GRF estimators with valid confidence intervals. | Methods references. |

## Stock responses to CPI and inflation news

The CPI-surprise event study on individual stocks exists and is active at the Fed Board; all of it uses linear interactions with one or a few characteristics at a time.

| Paper | Method and finding | Closeness |
| --- | --- | --- |
| [Gil de Rubio Cruz, Osambela, Palazzo, Palomino and Suarez (2023), "Inflation Surprises and Equity Returns", Fed Board / SSRN 4280699](https://quantpedia.com/whats-the-fed-perspective-on-inflation-surprises-and-equity-returns/) | Firm close-to-open returns on core CPI surprises, 1993–2023, then surprise × characteristics with date fixed effects. A 0.1 pp core surprise cuts returns about 0.18%; response is larger when inflation expectations and the output gap are high, and largest in 2022. Low leverage, large, high-beta, growth and low-markup firms are hit hardest. | Very high. Same treatment and question; this is the paper to beat. Linear, about 5 characteristics, state tested separately. |
| [Knox and Timmer (2025), "Stagflationary Stock Returns", FEDS 2025-056](https://www.federalreserve.gov/econres/feds/files/2025056pap.pdf) | Actual minus median CPI forecast; local projections and a return decomposition; firm regressions on surprise × markup. Hot CPI lowers prices for days via higher risk premium and lower real cash flows; high-markup firms are shielded. | High on treatment; one moderator (markups). |
| [Hong, Liu, Pan and Tian (2025), "What Can Cross-Sectional Stocks Tell Us About Core Inflation Shocks?"](https://en.saif.sjtu.edu.cn/junpan/inflation_2025.pdf) | Stock-level CPI announcement-day betas, sorted into a long-short inflation portfolio that predicts core CPI news, strongest in 2021 and when the Fed is behind the curve. | High on data; goal is forecasting inflation, not explaining heterogeneity. |
| [Converse and Jain (2025), "Do banks gain from inflation? Evidence from inflation surprises", AEA 2025](https://www.aeaweb.org/conference/2025/program/paper/ZiE76fYQ) | High-frequency CPI event study; banks beat the market on hot CPI, much more when inflation is high. | Medium: one industry, but shows the state dependence we model. |
| [Chaudhary and Marrow (2024), "Inflation Expectations and Stock Returns", LSE FMG DP 984](https://www.fmg.ac.uk/sites/default/files/2026-10/DP984.pdf) | Returns on breakeven changes on CPI days, with Bloomberg CPI surprises as a check; stocks rise with inflation expectations since 2000. | Medium; aggregate focus, some industry and characteristic tests. |
| [Bonelli, Palazzo and Yamarthy (2025), "Good Inflation, Bad Inflation", FEDS 2025-002](https://www.federalreserve.gov/econres/feds/files/2025002pap.pdf) | Inflation-swap moves on macro release days; response flips sign with the stock–bond correlation; riskier firms react more. | Medium: state dependence, CDS-sorted groups only. |
| [Boons, Duarte, de Roon and Szymanowska (2020), "Time-varying inflation risk and stock returns", JFE 136(2)](https://econpapers.repec.org/RePEc:eee:jfinec:v:136:y:2020:i:2:p:444-470) | Monthly inflation betas; the price of inflation risk changes sign with the inflation–growth link. | Low–medium: no announcements, but motivates the macro-state moderator. |
| [Bhamra, Dorion, Jeanneret and Weber (2023), "High Inflation: Low Default Risk and Low Equity Valuations", RFS 36(3)](https://econpapers.repec.org/RePEc:oup:rfinst:v:36:y:2023:i:3:p:1192-1252.) | Sticky-leverage model plus evidence: inflation helps levered firms' default risk but hurts valuations. | Low–medium: theory for the leverage channel. |
| [Fang, Liu and Roussanov (2022), "Getting to the Core: Inflation Risks Within and Across Asset Classes", NBER WP 30169](https://www.nber.org/papers/w30169) | Core vs headline inflation betas across and within asset classes. | Low: monthly betas; supports using core surprises. |
| [Ayadi, Ben Jedidia and Ben Mbarek (2026), "Inflation Shocks and Equity Vulnerability", Economies 14(2)](https://www.mdpi.com/2227-7099/14/2/55) | Nonlinear local projections on G7 indices; losses 2–4× larger in high inflation; hot surprises hurt more than cool ones help. | Low (index level), but documents the regime and sign asymmetry we test. |

## Stock responses to monetary policy surprises

This literature is mature: each paper picks one economic channel and tests it with a linear interaction or sort.

| Paper | Method and finding | Closeness |
| --- | --- | --- |
| [Bernanke and Kuttner (2005), "What Explains the Stock Market's Reaction to Federal Reserve Policy?", JF 60(3)](https://econpapers.repec.org/RePEc:bla:jfinan:v:60:y:2005:i:3:p:1221-1257) | Fed funds futures surprises; a 25 bp surprise cut lifts stocks about 1%, mostly via risk premia; industry responses differ. | Foundational treatment definition. |
| [Gorodnichenko and Weber (2016), "Are Sticky Prices Costly? Evidence from the Stock Market", AER 106(1)](https://econpapers.repec.org/RePEc:aea:aecrev:v:106:y:2016:i:1:p:165-99) | Firms with stickier prices have larger return volatility after FOMC surprises. | Medium: one moderator (price stickiness), which our CPI analysis can echo. |
| [Ozdagli and Weber (2017), "Monetary Policy through Production Networks: Evidence from the Stock Market", NBER WP 23424](https://www.nber.org/papers/w23424) | Spatial autoregressions; 50–85% of the stock response to FOMC shocks flows through input-output links. NBER lists a 2026 RFS version. | Medium: network channel, not characteristics. |
| [Ozdagli (2018), "Financial Frictions and the Stock Price Reaction to Monetary Policy", RFS 31(10)](https://ideas.repec.org/a/oup/rfinst/v31y2018i10p3895-3936..html) | Financially constrained firms react less to FOMC surprises. | Medium: one moderator. |
| [Chava and Hsu (2020), "Financial Constraints, Monetary Policy Shocks, and the Cross-Section of Equity Returns", RFS 33(9)](https://ideas.repec.org/a/oup/rfinst/v33y2020i9p4367-4402..html) | Constrained firms underperform after surprise hikes, with a 3–4 day lag, via cash-flow news. | Medium: one moderator; lag motivates a multi-day window. |
| [Gürkaynak, Karasoy-Can and Lee (2022), "Stock Market's Assessment of Monetary Policy Transmission: The Cash Flow Effect", JF 77(4)](https://econpapers.repec.org/RePEc:bla:jfinan:v:77:y:2022:i:4:p:2375-2421) | Stock reactions to rate and forward-guidance surprises depend on debt type and maturity. | Medium–high: rich balance-sheet heterogeneity, still linear. |
| [Ai, Han, Pan and Xu (2022), "The Cross Section of the Monetary Policy Announcement Premium", JFE 143(1)](https://ideas.repec.org/a/eee/jfinec/v143y2022i1p247-276.html) | Stocks sorted on expected implied-vol drop earn about 30 bp more on FOMC days. | Medium: cross-section on FOMC days, but premium not surprise response. |
| [Knox and Vissing-Jorgensen (2025), "The Effect of the Federal Reserve on the Stock Market: Magnitudes, Channels and Shocks", FEDS 2026-023](https://www.federalreserve.gov/econres/feds/files/2026023pap.pdf) | Survey and extension: Fed effects on stocks are large; reaction-function news matters more than information effects. | Survey reference for the FOMC part. |

## What is done and where the gap is

The average and linear-interaction answers exist; a data-driven map of who loses from hot CPI, and when, does not.

**Already done**

- The stock-level CPI-surprise event study, with leverage, size, beta, value and markups as linear moderators (Gil de Rubio Cruz et al.; Knox and Timmer).
- State dependence in the average response: stronger in high inflation and in 2022, sign changes with the stock–bond or inflation–growth correlation (Gil de Rubio Cruz et al.; Bonelli et al.; Boons et al.).
- Single-channel cross-sections for FOMC surprises: price stickiness, constraints, debt structure, networks.
- GRF for macro shocks on firm real outcomes (Errico et al.) and on stock returns for a single policy event (Wang and Yang).

**The gap paper 3 fills**

1. **Method.** No paper applies a causal forest to stock returns around CPI or FOMC announcements. Existing work pre-selects one to five moderators; we let 46 characteristics and the macro state compete, with honest confidence intervals.
2. **Characteristics × state interactions.** Prior papers test firm traits and the macro state separately. The forest estimates them jointly, so we can show, for example, whether the leverage or duration effect exists only in high-inflation or tightening regimes.
3. **One framework for two treatments.** CPI and FOMC surprises are studied in separate literatures. Estimating both on the same panel and characteristics shows whether the same firms are exposed to inflation news and to policy news.
4. **Asymmetry and out-of-sample ranking.** Hot vs cool surprises and the 2021–23 surge are tested at the stock level, and predicted exposure is validated on held-out years, which linear papers do not do.

**Positioning risk.** Gil de Rubio Cruz et al. is the closest paper. The intro should say plainly that the average effect and its main linear moderators are known, and claim the nonlinear, state-dependent heterogeneity and the CPI–FOMC comparison as the contribution.

## Sources

Every paper above links to the page used to check it (journal record, NBER, Fed, SSRN summary or author PDF). Two links are secondary: Gil de Rubio Cruz et al. points to a Quantpedia summary because SSRN blocked access, and Gulen et al. points to an EBSCO record.
