# Who pays for inflation news, and when? Evidence from a causal forest

**Reza Zamani**, University of California, Berkeley

Working paper, December 2026 · [Paper (PDF)](paper/working_paper.pdf) · [LaTeX source](paper/working_paper.tex) · [Notebooks](notebooks) · [Questions and answers (PDF)](docs/inflation_news_QA.pdf) · [Questions and answers (web page)](https://htmlpreview.github.io/?https://github.com/rezazamani2329/Causal-Forest-Inflation-Surprises-Stock-Returns/blob/main/docs/inflation_news_QA.html)

When inflation comes in above expectations, which stocks lose, and when? This repository contains the paper, the code and the aggregated results. A causal forest searches 46 firm characteristics and nine macroeconomic variables for differences in how U.S. stocks respond to CPI surprises, and its rankings are tested in years it has not seen.

**Main findings**

1. **Inflation news matters mainly when inflation is already high.** When inflation exceeds 3%, a one-standard-deviation core surprise lowers the market by 55 basis points on the release day. Otherwise the response is close to zero.
2. **Beta and industry explain most of what can be confirmed.** High-beta stocks lose most, as do construction and real estate firms. The industry ranking in high inflation also holds in years that were not used to form it.
3. **The causal forest adds little to beta for core surprises.** For headline surprises it identifies exposed stocks beyond beta, but this evidence is only suggestive.

For a guided tour of the design, the causal forest and the results, see the **[questions-and-answers page](https://htmlpreview.github.io/?https://github.com/rezazamani2329/Causal-Forest-Inflation-Surprises-Stock-Returns/blob/main/docs/inflation_news_QA.html)** ([PDF](docs/inflation_news_QA.pdf) · [HTML source](docs/inflation_news_QA.html)). It has a presentation mode that shows one question per screen.

![Market response to CPI surprises by inflation regime](docs/figures/fig1_regime.png)

*Figure 1. Response of the value-weighted market to a one-standard-deviation CPI surprise. Bars are 95% confidence intervals. High inflation means that the last published year-over-year rate exceeds 3%.*

## Contents

[Question](#question) · [Data](#data) · [Method](#method) · [Results](#results) · [Robustness](#robustness) · [Limitations](#limitations) · [Future research](#future-research) · [Reproducing the results](#reproducing-the-results) · [Repository layout](#repository-layout) · [Citation](#citation)

## Question

The CPI is released once a month at 8:30 in the morning. Markets know the date but not the number, and stock prices tend to fall when the number is above the consensus forecast. This average response is well documented. Much less is known about who bears it: growth firms with distant cash flows, firms without pricing power, small and constrained firms, or simply the firms that fall most whenever the market falls.

Theory suggests many candidate characteristics, and there are only about twelve releases a year. A researcher who tests one interaction at a time can find a story without knowing how many others would have looked equally good. This paper lets a causal forest search over all candidates together and then tries to make the result fail, with permutation tests, held-out years and simple competing rules.

## Data

| | |
|---|---|
| **Sample** | 329,414 stock-releases, 3,661 U.S. common stocks, 190 CPI releases, 2010–2025 |
| **Surprise** | Published month-over-month CPI change minus the Bloomberg survey median, divided by its standard deviation (about 0.12 percentage points). Core is the main treatment, headline the second |
| **Outcome** | Return minus the value-weighted market return on the release day (day 0) and over days 0 to +1. Beta-adjusted returns are also reported |
| **Firm characteristics** | The 46 characteristics of Chen, Pelger and Zhu (2024), constructed from CRSP and Compustat, as monthly cross-sectional ranks known before the release |
| **State of the economy** | Inflation, a high-inflation indicator, Fed tightening, the federal funds rate, VIX, recession, term spread, default spread and dividend–price ratio |
| **High inflation** | Last published year-over-year CPI inflation above 3%: 45 of the 190 releases, 37 of them between 2021 and 2024 |

Sources: CRSP, Compustat and Cboe (through WRDS), Bloomberg, FRED-MD, Amit Goyal's predictor data, the NBER and Kenneth French's data library. The WRDS and Bloomberg data are licensed and **are not included in this repository**.

## Method

```mermaid
flowchart LR
    A[CPI surprise<br/>actual minus consensus] --> C[Causal forest<br/>clustered by release]
    B[46 firm characteristics<br/>9 macro variables] --> C
    C --> D[Ranking of stocks<br/>by predicted loss]
    D --> E[Test in<br/>held-out years]
    F[Simple rules<br/>beta, linear model, industry] --> E
```

- **Causal forest.** A generalized random forest (`grf`) estimates how the response to a surprise varies with the characteristics of the stock and the state of the economy. All stocks share the same surprise on a given day, so trees sample whole release dates and standard errors are clustered by release.
- **Held-out years.** The 16 years are split into four random groups. Each ranking is formed on twelve years and judged on the other four, and the split is repeated.
- **Competing rules.** The forest is compared with market beta, a linear model with all interactions, a lasso, book-to-market and a random ranking.
- **Permutation tests.** Surprises are reshuffled across releases within calendar years for the regime, linear and industry tests, because tests based on asymptotic theory reject far too often with 190 common shocks.
- **Industries.** Value-weighted portfolios of the 12 and 49 Fama–French industries, with Holm corrections and a held-out test of the ranking.

## Results

All numbers are basis points per one-standard-deviation surprise, with standard errors in parentheses.

### 1. The response depends on the level of inflation

| Market return | Core, day 0 | Core, days 0 to +1 | Headline, day 0 | Headline, days 0 to +1 |
|---|---:|---:|---:|---:|
| Low inflation (145 releases) | 0.3 (13.6) | 8.2 (14.0) | −3.7 (13.2) | −0.1 (18.1) |
| High inflation (45 releases) | **−54.6** (25.9) | **−82.8** (28.4) | **−73.6** (24.3) | **−102.0** (32.6) |
| Permutation *p*-value of the difference | 0.069 | 0.003 | 0.017 | 0.006 |

Over all releases, the typical stock also loses relative to the market. The forest's average effect on day 0 is −10.8 (4.3) for core and −14.7 (6.3) for headline. Part of this reflects beta: with beta-adjusted returns the estimates fall to −5.2 (5.0) and −8.8 (7.4).

### 2. What the forest uses

![Variable importance in the causal forest](docs/figures/fig2_importance.png)

*Figure 2. The twelve most important variables in the forest for core CPI on day 0.*

The macroeconomic variables account for about two thirds of the splits. Among firm characteristics, beta is by far the most important. The stocks that the forest ranks as most exposed are volatile and unprofitable, with high betas, high turnover and wide bid–ask spreads. Book-to-market and leverage, which feature in theories of inflation exposure, play a minor role.

### 3. Rankings in held-out years

![Ranking quality of each rule in held-out years](docs/figures/fig3_heldout.png)

*Figure 3. AUTOC of each ranking rule in held-out years. A positive value means that the stocks ranked as most exposed lose more than average. Medians over random splits of the years, with 95% intervals based on the median standard error.*

The forest ranks stocks in the right direction, but the estimates are imprecise. For core it is 11.5 (7.0), positive in all five splits and significant in one. Evaluated within the same years it would be 24.2, about twice as large. The difference between the forest and beta is 6.0 (5.8) for core and 11.3 (6.7) for headline. Low book-to-market, the textbook proxy for duration, has no ranking ability.

![Targeting curve of the forest in held-out years](docs/figures/fig4_targeting.png)

*Figure 4. How much more the stocks ranked as most exposed lose, compared with the average, in held-out years. One random split; shaded areas are pointwise 95% confidence intervals.*

### 4. The forest against market beta

![Portfolio spreads by sorting rule and inflation regime](docs/figures/fig5_forest_vs_beta.png)

*Figure 5. Response of the least exposed minus the most exposed quintile. A positive value means that the rule finds the stocks that lose on hot news. Bars are 95% confidence intervals.*

In low inflation no rule produces a significant positive spread. In high inflation a plain sort on beta works for both surprises: 76.1 (25.0) for core and 91.1 (26.8) for headline. For core the forest does not improve on it. For headline the forest still finds a spread of 50.1 (21.9) within groups of similar beta and after adjusting for beta. The paper treats this as a hypothesis for future data, because it was not predicted in advance and rests on 45 releases.

### 5. Industries

![Most and least exposed industries](docs/figures/fig6_industries.png)

*Figure 6. The eight industries with the lowest and the eight with the highest response in high inflation, out of 49, relative to the market. Core CPI, day 0, with 95% confidence intervals. All 49 industries are in [this figure](paper/figures/fig_ff49.pdf).*

| Most hurt in high inflation | bp | Most sheltered in high inflation | bp |
|---|---:|---|---:|
| Construction | −87.6 (20.7) | Candy and soda | 44.0 (14.0) |
| Real estate | −75.6 (22.1) | Food products | 37.9 (18.7) |
| Electrical equipment | −50.8 (16.3) | Other | 37.4 (16.7) |
| Rubber and plastic | −38.6 (10.0) | Tobacco products | 35.9 (24.2) |
| Construction materials | −31.6 (12.7) | Defense | 34.8 (16.7) |
| Textiles | −31.0 (18.2) | Pharmaceuticals | 33.6 (14.1) |
| Electronic equipment | −30.9 (14.8) | Insurance | 29.2 (12.9) |
| Apparel | −24.0 (11.1) | Petroleum and natural gas | 27.5 (19.8) |

- The gains are relative to a falling market. They mean that these stocks are largely sheltered, not that they profit from inflation news.
- A ranking formed in high-inflation releases also works in other high-inflation releases that were held out. The spread is 38.5 for core and 60.3 for headline on day 0, with a permutation *p*-value of 0.005.
- Over all releases the held-out ranking works for headline on day 0 (*p* = 0.010) but not for core (*p* = 0.174).
- Construction is more than a high-beta industry. After adjusting for beta it still loses 62.4 (18.3) in high inflation, which survives a Holm correction across 49 industries. Real estate does not pass this stricter test.

## Robustness

- **Single releases.** The release of November 10, 2022 matters most for the market. Without it the core response in high inflation falls from −54.6 to −38.1 and is significant only at the 10% level. The beta, construction and real estate results are significant at the 5% level whichever release is dropped.
- **Clustering.** A forest that ignores the common release date reports a standard error of 0.6 instead of 4.3 for the average effect. This would make noise look like overwhelming evidence.
- **Placebo.** The same surprises have no significant relation with returns four and five trading days before the release.
- **Linear model.** The asymptotic test finds overwhelming heterogeneity in every specification. The permutation test finds it at the 5% level in only one of four.
- **Duration.** A sort on book-to-market alone shows no effect. A composite of five valuation ratios shows one that appears short-lived.

## Limitations

- The high-inflation regime has 45 releases, and 37 of them come from one episode between 2021 and 2024.
- The held-out test uses five splits of the years for the main specification and two for the others. The splits share the same data.
- Many specifications were examined, so the headline result within beta groups is exploratory.
- Few utilities and financial firms have all 46 characteristics, so the forest sample contains few of them. The industry portfolios use all CRSP common stocks.
- Daily returns include other news that arrives on the same day.

## Future research

1. **More inflation episodes:** extend the sample to the late 1970s and early 1980s.
2. **More inflation news:** add producer prices, PCE prices, hourly earnings and survey prices.
3. **Inflation or the Federal Reserve:** apply the same design to monetary policy surprises.
4. **Intraday responses:** use prices in the minutes around 8:30 a.m.
5. **Randomized firm-level variation:** use regulatory pilots to ask why some stocks respond more.

## Reproducing the results

The scripts need access to WRDS and Bloomberg. [`data/README.md`](data/README.md) lists the inputs and where the scripts expect them. The aggregated results in `results/forest/` are included, so the tables and figures can be rebuilt without licensed data.

| Step | Script | What it does |
|---|---|---|
| 1 | [`01_cpi_surprises.py`](code/01_cpi_surprises.py) | CPI surprises from the Bloomberg releases |
| 2 | [`02_stock_panel.py`](code/02_stock_panel.py) | Panel of stock returns, characteristics and macro variables |
| 3 | [`03_pilot_portfolio_sorts.py`](code/03_pilot_portfolio_sorts.py) | Pilot: portfolios sorted on valuation ratios |
| 4 | [`04_linear_interactions.py`](code/04_linear_interactions.py) | Linear models and permutation tests |
| 5 | [`05_causal_forest.R`](code/05_causal_forest.R) | Causal forests on the full sample |
| 6 | [`06_heldout_validation.R`](code/06_heldout_validation.R) | Rankings in held-out years |
| 7 | [`07_hedge_portfolio_and_tables.py`](code/07_hedge_portfolio_and_tables.py) | Portfolios and result tables |
| 8 | [`08_industry_ranking.py`](code/08_industry_ranking.py) | Industry ranking |
| 9 | [`09_regime_and_influence.py`](code/09_regime_and_influence.py) | Inflation regimes and the influence of single releases |

Each step is also an executed notebook with the same name in [`notebooks/`](notebooks). From the root of the repository:

```bash
python code/make_paper_inputs.py      # tables and figures of the paper
python code/make_readme_figures.py    # figures of this page
cd paper && tectonic working_paper.tex
```

Steps 5 and 6 use R with `grf`, `arrow`, `data.table` and `glmnet`. The other steps use Python 3.11 with `pandas`, `numpy`, `scipy`, `statsmodels`, `matplotlib`, `pyarrow` and `wrds`.

## Repository layout

```
paper/       working paper (PDF and LaTeX), tables, figures and references
code/        numbered steps 01 to 09 and the scripts that build tables and figures
notebooks/   the same steps as executed notebooks
results/     aggregated estimates behind every table and figure, no firm-level data
docs/        design notes, literature review, results notes and the figures of this page
data/        only a README; licensed data are never committed
```

## Citation

```bibtex
@unpublished{Zamani2026,
  author = {Zamani, Reza},
  title  = {Who pays for inflation news, and when? {E}vidence from a causal forest},
  note   = {Working paper, University of California, Berkeley},
  year   = {2026}
}
```

Firm characteristics follow Chen, L., Pelger, M., Zhu, J., 2024. Deep learning in asset pricing. *Management Science* 70, 714–750. The full list of references, including all datasets, is in the [paper](paper/working_paper.pdf).

*The views expressed are those of the author and do not necessarily reflect the views of the University of California, Berkeley.*
