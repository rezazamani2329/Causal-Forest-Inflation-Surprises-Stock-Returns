# %% [markdown]
# # Step 7: Hedge portfolio, who is exposed (CLAN, industries) and the filled tables
#
# Uses the full-sample forests (step 5), the held-out predictions (step 6) and the linear results
# (step 4). The **held-out ranking** of a stock on a release is its predicted effect from forests
# that never saw that release's year, averaged over the random year partitions.
# Effects are in **bp per one-SD surprise**; a negative effect = hurt by hot inflation news.
# Quintiles are formed within each release date: **Q5 = most exposed** (most negative
# predicted effect), **Q1 = least exposed**.
#
# Outputs: `results/forest/tables.md` (all tables), `paper/paper3_tables.tex` (filled shells),
# figures in `results/forest/`.

# %%
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import matplotlib.pyplot as plt
from IPython.display import Markdown, display

ROOT = Path.cwd()
while not (ROOT / ".git").exists():
    ROOT = ROOT.parent
DF, RES = ROOT / "data/forest", ROOT / "results/forest"
CHARS = ["r2_1", "r12_2", "r12_7", "r36_13", "ST_REV", "LT_Rev", "Investment", "NOA", "DPI2A", "NI",
         "PROF", "ATO", "CTO", "FC2Y", "OP", "PM", "RNA", "ROA", "ROE", "SGA2S", "D2A", "AC", "OA", "OL", "PCM",
         "A2ME", "BEME", "C", "CF", "CF2P", "D2P", "E2P", "Q", "S2P", "Lev",
         "AT", "Beta", "IdioVol", "LME", "LTurnover", "MktBeta", "Rel2High", "Resid_Var", "Spread", "SUV", "Variance"]
MACRO = ["infl_yoy", "hi_infl", "tight", "fedfunds", "vix", "recession", "tms", "dfy", "dp"]
SPECS = ["core_d0", "core_d01", "head_d0", "head_d01"]
MD, TEX = [], []

def show(title, df=None, note=None, floatfmt=".2f"):
    s = f"\n### {title}\n"
    if note: s += f"\n{note}\n"
    if df is not None: s += "\n" + df.to_markdown(index=False, floatfmt=floatfmt) + "\n"
    MD.append(s); display(Markdown(s))
    if df is not None:
        body = df.to_latex(index=False, float_format=lambda v: f"{v:{floatfmt}}", na_rep="", escape=True)
        body = body.replace("\\begin{tabular}", "\\resizebox{\\ifdim\\width>\\textwidth\\textwidth\\else\\width\\fi}{!}{\\begin{tabular}").replace("\\end{tabular}", "\\end{tabular}}")
        TEX.append("\\begin{table}[htbp]\\centering\\scriptsize\n\\caption*{" + title.replace("&", "\\&").replace("_", "\\_").replace("%", "\\%") + "}\n"
                   + body + ("\\par\\footnotesize " + note.replace("_", "\\_").replace("&", "\\&") + "\n" if note else "") + "\\end{table}\n")

def cl_mean(x, g):
    x = np.asarray(x, float); g = pd.factorize(g)[0]
    m = x.mean(); s = np.bincount(g, x - m); G = len(s)
    return m, np.sqrt((s ** 2).sum()) / len(x) * np.sqrt(G / (G - 1))

p = pd.read_parquet(DF / "panel.parquet")
for c in [c for c in p.columns if c[:2] in ("x_", "b_")]:
    p[c] = p[c] * 1e4
key = ["permno", "cpi_date"]

def utc_date(x):  # R writes the dates in local time; UTC gives back the release date
    return x.dt.tz_convert("UTC").dt.tz_localize(None)

def heldout(spec):
    h = pd.read_parquet(DF / f"heldout_{spec}.parquet")
    h["cpi_date"] = utc_date(h.cpi_date)
    return h.groupby(key, as_index=False).agg(tau_ho=("tau_cf", "mean"), tau_lin=("tau_lin", "mean"), dr_ho=("dr", "mean"))

# %% [markdown]
# ## 7.1 Held-out ranking and quintiles (Q5 = most exposed)

# %%
P = {}
for spec in SPECS:
    d = p.merge(heldout(spec), on=key)
    # quintile 1 = highest predicted effect (least exposed), 5 = lowest (most exposed)
    d["q"] = d.groupby("cpi_date").tau_ho.transform(lambda x: 5 - pd.qcut(x.rank(method="first"), 5, labels=False).astype(int))
    oob = pd.read_parquet(DF / f"cf_{spec}.parquet"); oob["cpi_date"] = utc_date(oob.cpi_date)
    P[spec] = d.merge(oob[key + ["tau", "dr"]], on=key); assert len(P[spec]) == len(oob)
    print(spec, len(P[spec]), P[spec].groupby("q").tau_ho.mean().round(1).to_dict())

# %% [markdown]
# ## 7.2 Table 7B: long least-exposed (Q1), short most-exposed (Q5) hedge portfolio
# Held-out ranking. Return of Q1 − Q5 (market-adjusted, bp). It should be **positive on hot
# days, negative on cool days, and flat on placebo days** (day −5). Hit rate = share of release
# days with the expected sign. "Slope" = regression of the daily hedge return on the surprise.

# %%
def hedge(d, ycol, weight):
    def one(g):
        f = lambda s: np.average(s[ycol], weights=s.prevcap) if weight == "vw" else s[ycol].mean()
        return f(g[g.q == 1]) - f(g[g.q == 5])
    return d.dropna(subset=[ycol]).groupby("cpi_date").apply(one, include_groups=False).rename("h")

t7b = []
hedges = {}
for spec in SPECS:
    d = P[spec]; z = spec.split("_")[0] + "_z"; grp = spec.split("_")[0] + "_grp"
    y = "x_d0" if spec.endswith("d0") else "x_d01"; yp = "x_plc0" if spec.endswith("d0") else "x_plc01"
    rel = d.drop_duplicates("cpi_date").set_index("cpi_date")[[z, grp]]
    for w in ["ew", "vw"]:
        hh = pd.concat([hedge(d, y, w), hedge(d, yp, w).rename("hp")], axis=1).join(rel)
        hedges[(spec, w)] = hh
        for lab, m, col, sign in [("Hot CPI days", hh[grp] == "hot", "h", 1), ("Near-zero CPI days", hh[grp] == "zero", "h", 0),
                                  ("Cool CPI days", hh[grp] == "cool", "h", -1), ("Placebo day -5, before hot", hh[grp] == "hot", "hp", 1),
                                  ("Placebo day -5, before cool", hh[grp] == "cool", "hp", -1)]:
            x = hh.loc[m, col]
            hit = (np.sign(x) == sign).mean() if sign else (x > 0).mean()
            t7b.append(dict(spec=spec, weight=w, row=lab, mean=x.mean(), t=x.mean() / (x.std() / np.sqrt(len(x))), hit=hit, days=len(x)))
        for col, lab in [("h", "Slope on surprise, release day"), ("hp", "Slope on surprise, placebo day -5")]:
            b = np.polyfit(hh[z], hh[col], 1)[0]
            res = hh[col] - np.polyval(np.polyfit(hh[z], hh[col], 1), hh[z])
            X = np.column_stack([np.ones(len(hh)), hh[z]]); XtXi = np.linalg.inv(X.T @ X)
            V = XtXi @ (X.T * res.to_numpy() ** 2) @ X @ XtXi * len(hh) / (len(hh) - 2)
            t7b.append(dict(spec=spec, weight=w, row=lab, mean=b, t=b / np.sqrt(V[1, 1]), hit=np.nan, days=len(hh)))
t7b = pd.DataFrame(t7b); t7b.to_csv(RES / "table7B_hedge.csv", index=False)
show("Table 7B. Hedge portfolio, long least exposed (Q1) minus most exposed (Q5), held-out ranking, bp",
     t7b.pivot_table(index=["row"], columns=["spec", "weight"], values="mean", sort=False).reset_index().round(1))
show("Table 7B (t-statistics)", t7b.pivot_table(index=["row"], columns=["spec", "weight"], values="t", sort=False).reset_index().round(2))
show("Table 7B (main spec core_d0 in full)", t7b[t7b.spec == "core_d0"].round(2))

# %% [markdown]
# ## 7.2b Is the ranking useful in high inflation, and is it just market beta?
# Slope of the within-release Q1 - Q5 spread on the surprise (bp per SD; positive = the ranking
# works), by inflation regime, for market-adjusted and beta-adjusted returns. The forest and the
# linear model are ranked on held-out predictions; `beta` ranks on MktBeta (highest = most exposed).
# `forest within beta` ranks by the forest inside beta quintiles, which removes beta from the ranking.

# %%
def slope_by_regime(h, z, hi):
    X = np.column_stack([np.ones(len(h)), z, hi, z * hi]); Xi = np.linalg.inv(X.T @ X); b = Xi @ X.T @ h; u = h - X @ b
    V = Xi @ (X.T * u ** 2) @ X @ Xi * len(h) / (len(h) - 4)
    return b[1], np.sqrt(V[1, 1]), b[1] + b[3], np.sqrt(V[1, 1] + V[3, 3] + 2 * V[1, 3]), b[3], np.sqrt(V[3, 3])

def quint5(d, col, by=("cpi_date",)):  # 5 = lowest value of col (most exposed)
    return 5 - np.minimum(4, (d.groupby(list(by))[col].rank(method="first", pct=True) * 5 - 1e-9).astype(int))

reg = []
for spec in SPECS:
    z = spec.split("_")[0] + "_z"; suf = spec.split("_")[1]
    d = P[spec].assign(nb=lambda x: -x.MktBeta)
    d["bq"] = quint5(d, "nb")
    ranks = {"forest": quint5(d, "tau_ho"), "linear": quint5(d, "tau_lin"), "beta": d.bq,
             "forest within beta": quint5(d, "tau_ho", ("cpi_date", "bq"))}
    for rule, q in ranks.items():
        for adj, y in [("market-adjusted", "x_" + suf), ("beta-adjusted", "b_" + suf)]:
            m = d.assign(q_=q).dropna(subset=[y])
            for w in ["ew", "vw"]:
                g = m.assign(wt=1.0 if w == "ew" else m.prevcap); g["wy"] = g.wt * g[y]
                t = g.groupby(["cpi_date", "q_"])[["wy", "wt"]].sum(); t = (t.wy / t.wt).astype(float).unstack("q_")
                h = t[1] - t[5]; r_ = d.drop_duplicates("cpi_date").set_index("cpi_date").loc[h.index]
                o = slope_by_regime(h.to_numpy(), r_[z].to_numpy(float), r_.hi_infl.to_numpy(float))
                reg.append(dict(spec=spec, rule=rule, returns=adj, weight=w, low=o[0], low_t=o[0] / o[1], high=o[2], high_t=o[2] / o[3],
                                gap=o[4], gap_t=o[4] / o[5]))
reg = pd.DataFrame(reg); reg.to_csv(RES / "table7C_regime_beta.csv", index=False)
show("Table 7C. Held-out Q1 - Q5 spread: slope on the surprise by inflation regime", reg)

# %% [markdown]
# ## 7.3 Table 8: CLAN — characteristics of the most and least exposed stocks (main spec)
# Means of the characteristic ranks (and macro levels) in Q1 and Q5 of the held-out ranking,
# and the standardized difference (Q5 − Q1) / pooled SD. Sorted by |std. difference|.

# %%
def clan(d):
    rows = []
    for v in CHARS + MACRO:
        a, b = d.loc[d.q == 1, v], d.loc[d.q == 5, v]
        rows.append(dict(var=v, q1=a.mean(), q5=b.mean(), std_diff=(b.mean() - a.mean()) / np.sqrt((a.var() + b.var()) / 2)))
    return pd.DataFrame(rows)

t8 = {s: clan(P[s]) for s in SPECS}
for s in SPECS: t8[s].to_csv(RES / f"table8_clan_{s}.csv", index=False)
c = t8["core_d0"]
top = c[c["var"].isin(CHARS)].reindex(c[c["var"].isin(CHARS)].std_diff.abs().sort_values(ascending=False).index).head(12)
show("Table 8. CLAN, core day 0: top characteristics by |std. difference| (ranks in [-0.5, 0.5])", top.round(3))
show("Table 8. CLAN, core day 0: macro state", c[c["var"].isin(MACRO)].round(3))
cmp = pd.DataFrame({s: t8[s].set_index("var").std_diff for s in SPECS}).reset_index()
show("Table 8 (all specs): std. difference Q5 − Q1 for the expected candidates",
     cmp[cmp["var"].isin(["LME", "BEME", "D2P", "E2P", "Lev", "IdioVol", "Beta", "MktBeta", "OP", "r12_2", "Spread", "hi_infl", "tight", "vix", "recession"])].round(3))

# %% [markdown]
# ## 7.4 Table 8A: effects by Fama–French 12 industry (main spec)
# DR effect = mean doubly robust score of the full-sample forest within the industry, SE clustered
# by date. Mean predicted effect = out-of-bag tau. Shares in Q5/Q1 use the held-out quintiles.

# %%
FF = {"NoDur": "Consumer nondurables", "Durbl": "Consumer durables", "Manuf": "Manufacturing", "Enrgy": "Energy",
      "Chems": "Chemicals", "BusEq": "Business equipment (tech)", "Telcm": "Telecommunications", "Utils": "Utilities",
      "Shops": "Wholesale and retail", "Hlth": "Healthcare", "Money": "Finance", "Other": "Other"}
t8a = {}
for s in SPECS:
    d = P[s]; rows = []
    for k, lab in FF.items():
        g = d[d.ff12 == k]
        if len(g) == 0: continue
        m, se = cl_mean(g.dr, g.cpi_date)
        rows.append(dict(industry=lab, firms=g.permno.nunique(), obs=len(g), dr_effect=m, se=se, mean_tau=g.tau.mean(),
                         share_q5=(g.q == 5).mean(), share_q1=(g.q == 1).mean()))
    t8a[s] = pd.DataFrame(rows); t8a[s].to_csv(RES / f"table8A_ff12_{s}.csv", index=False)
show("Table 8A. Effects by FF12 industry, core day 0 (bp per SD)", t8a["core_d0"].round(2))
show("Table 8A (all specs): mean predicted effect by industry",
     pd.DataFrame({s: t8a[s].set_index("industry").mean_tau for s in SPECS}).reset_index().round(1))

# %% [markdown]
# ## 7.5 Company-level table (not included)
# The table of individual companies is left out of this repository because it uses
# licensed firm-level data.

# %% [markdown]
# ## 7.6 Forest summaries: average effect, calibration (A3), clustered vs unclustered (A5),
# variable importance, BLP (Table 9), BLP on B/M with regime terms (A6)

# %%
cs = pd.read_csv(RES / "cf_summary.csv")
show("Causal forest summary (all specs; ATE and tau in bp per SD)", cs.round(3))
a5 = cs[cs.spec.isin(["core_d0", "core_d0_nocluster"])][["spec", "ate", "ate_se", "tau_sd", "tau_min", "tau_max", "cal_diff", "cal_diff_se"]]
show("Table A5. Date-clustered vs unclustered forest (core day 0)", a5.round(3))
show("Table A3. Calibration test (mean and differential forest prediction; 1 = well calibrated)",
     cs[["spec", "cal_mean", "cal_mean_se", "cal_diff", "cal_diff_se"]].round(3))
vi = pd.read_csv(RES / "cf_variable_importance.csv")
show("Variable importance, top 15", vi[vi["rank"] <= 15].pivot(index="rank", columns="spec", values="var")[SPECS].reset_index())
blp = pd.read_csv(RES / "cf_blp.csv")
# Raw units differ wildly (e.g. CPZ D2P is in small decimal units), so also report the effect of a
# one-SD change in each covariate, using the same per-release 1/99% winsorization as step 5.
raw = p[["cpi_date", "LME_raw", "BEME_raw", "Lev_raw", "D2P_raw", "MktBeta_raw", "IdioVol_raw", "PCM_raw", "hi_infl", "tight", "vix", "recession"]].copy()
for v in ["LME_raw", "BEME_raw", "Lev_raw", "D2P_raw", "MktBeta_raw", "IdioVol_raw", "PCM_raw"]:
    raw[v] = raw.groupby("cpi_date")[v].transform(lambda x: x.clip(x.quantile(.01), x.quantile(.99)))
raw["logME"] = np.log(raw.LME_raw); raw["abs_z"] = p.core_z.abs()
sd = raw.drop(columns="cpi_date").std()
blp["per_sd"] = blp.est * blp.term.map(sd).fillna(1)
show("Table 9 (per SD). BLP coefficient times the covariate's SD (bp per SD surprise per SD covariate; FF12 dummies unscaled)",
     blp[blp.spec.isin(SPECS)].pivot(index="term", columns="spec", values="per_sd")[SPECS].reset_index().round(2))
bl = blp[blp.spec.isin(SPECS)].assign(cell=lambda x: x.est.map("{:.2f}".format) + x.p.map(lambda v: "***" if v < .01 else "**" if v < .05 else "*" if v < .1 else "") + " (" + x.se.map("{:.2f}".format) + ")")
show("Table 9. Best linear projection of the forest's effect on interpretable covariates (bp per SD per unit)",
     bl.pivot(index="term", columns="spec", values="cell")[SPECS].reset_index())
a6f = pd.read_csv(RES / "cf_A6_blp_beme.csv")
show("Table A6 (forest). BLP on the B/M rank, without and with regime terms", a6f[(a6f.term != "(Intercept)") & a6f.spec.isin(SPECS)].round(3))
a6l = pd.read_csv(RES / "tableA6_linear.csv")
show("Table A6 (linear). B/M interaction, one at a time and joint, without and with regime terms", a6l.round(3))
for s in SPECS:  # BEME gap between most and least exposed quintile
    print(s, "BEME gap Q5 - Q1:", round(P[s].loc[P[s].q == 5, "BEME"].mean() - P[s].loc[P[s].q == 1, "BEME"].mean(), 3))

# %% [markdown]
# ## 7.7 Held-out validation tables (Tables 6, 7A, 10)

# %%
t10 = pd.read_csv(RES / "heldout_table10.csv")
show("Table 10 / Table 6 summary. Held-out AUTOC by ranking rule (bp per SD; positive = finds the most-hurt stocks)", t10.round(2))
for s in SPECS:
    a = pd.read_csv(RES / f"heldout_autoc_{s}.csv")
    show(f"Table 6. Held-out AUTOC of the forest by partition, {s}", a[a.rule == "forest"].round(2))
t7a = pd.read_csv(RES / "heldout_table7A.csv")
t7a["q"] = t7a.q.map(lambda v: "Q5-Q1" if v == 51 else f"Q{v}")
show("Table 7A. Held-out GATES by predicted-loss quintile (median over partitions, mean DR score, bp per SD)",
     t7a.pivot_table(index=["spec", "regime"], columns="q", values="eff").reset_index().round(1))

# %% [markdown]
# ## 7.8 Figures

# %%
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for s, c_ in zip(SPECS, ["#2b6cb0", "#c05621", "#2f855a", "#805ad5"]):
    f = RES / f"heldout_toc_{s}.csv"
    if f.exists():
        toc = pd.read_csv(f)
        ax[0].plot(toc.q, toc.estimate, color=c_, label=s)
        ax[0].fill_between(toc.q, toc.estimate - 1.96 * toc["std.err"], toc.estimate + 1.96 * toc["std.err"], color=c_, alpha=.12)
ax[0].axhline(0, color="grey", lw=.5); ax[0].set_xlabel("Share of stocks treated as most exposed (q)")
ax[0].set_ylabel("Extra loss vs average (bp per SD)"); ax[0].set_title("Held-out TOC, partition 1"); ax[0].legend(frameon=False)
g = t7a[(t7a.regime == "all") & (t7a.q != "Q5-Q1")]
for i, s in enumerate(SPECS):
    gg = g[g.spec == s]
    ax[1].bar(np.arange(5) + i * .2 - .3, gg.eff, width=.2, label=s, yerr=1.96 * gg.se, capsize=2)
ax[1].set_xticks(range(5)); ax[1].set_xticklabels([f"Q{i}" for i in range(1, 6)]); ax[1].axhline(0, color="grey", lw=.5)
ax[1].set_ylabel("Held-out effect (bp per SD)"); ax[1].set_title("GATES by predicted-loss quintile (Q5 = most exposed)")
fig.tight_layout(); fig.savefig(RES / "fig_toc_gates.png", dpi=150); plt.show()

fig, ax = plt.subplots(figsize=(7, 5))
v = vi[vi.spec == "core_d0"].head(15)[::-1]
ax.barh(v["var"], v.importance, color="#2b6cb0"); ax.set_title("Variable importance, core day 0 forest")
fig.tight_layout(); fig.savefig(RES / "fig_variable_importance.png", dpi=150); plt.show()

fig, ax = plt.subplots(figsize=(7, 4.5))
hh = hedges[("core_d0", "vw")]
ax.scatter(hh.core_z, hh.h, s=14, alpha=.6, label="release day 0", color="#2b6cb0")
ax.scatter(hh.core_z, hh.hp, s=10, alpha=.4, label="placebo day -5", color="grey")
xs = np.linspace(hh.core_z.min(), hh.core_z.max(), 10)
ax.plot(xs, np.polyval(np.polyfit(hh.core_z, hh.h, 1), xs), color="#c05621", lw=2)
ax.axhline(0, color="grey", lw=.5); ax.set_xlabel("Core CPI surprise (SD)"); ax.set_ylabel("Q1 − Q5 hedge return (bp, VW)")
ax.set_title("Held-out hedge portfolio vs surprise"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(RES / "fig_hedge.png", dpi=150); plt.show()

# %% [markdown]
# ## 7.9 Linear tables (from step 4) and write everything out

# %%
t1 = pd.read_csv(RES / "table1_sample.csv"); show("Table 1. Sample construction", t1, floatfmt=".0f")
t2 = pd.read_csv(RES / "table2_balance.csv"); show("Table 2. Summary statistics and balance, hot vs near-zero core days", t2.round(3))
t2j = pd.read_csv(RES / "table2_joint.csv"); show("Table 2. Joint balance tests", t2j.round(4))
t3 = pd.read_csv(RES / "table3_average.csv"); show("Table 3. Average effects (bp per SD; Panel B hot / cool dummies in bp)", t3.round(2))
a2 = pd.read_csv(RES / "tableA2_market.csv"); show("Table A2. Market-level benchmarks (bp per SD)", a2.round(2))
for z, y in [("core_z", "x_d0"), ("core_z", "x_d01"), ("head_z", "x_d0"), ("head_z", "x_d01")]:
    t4 = pd.read_csv(RES / f"table4_{z}_{y}.csv"); show(f"Table 4. Interactions, {z} {y} (bp per SD surprise per SD moderator)", t4.round(3))
t5 = pd.read_csv(RES / "table5_joint.csv"); show("Table 5. Joint tests and permutation p-values", t5.round(4))
(RES / "tables.md").write_text("# All result tables (generated by notebooks/07)\n\nUnits: bp per one-SD CPI surprise unless noted.\n" + "".join(MD))
tex = ("\\documentclass[10pt]{article}\n\\usepackage[margin=1.5cm]{geometry}\n\\usepackage{booktabs,graphicx,caption}\n"
       "\\begin{document}\n\\begin{center}{\\Large\\bfseries Paper 3: filled result tables}\\\\[4pt]"
       "Generated by \\texttt{notebooks/07\\_hedge\\_portfolio\\_and\\_tables.ipynb}. Units: bp per one-SD CPI surprise unless noted.\\end{center}\n"
       + "\n\\clearpage\n".join(TEX) + "\n\\end{document}\n")
(ROOT / "paper/paper3_tables.tex").write_text(tex)
print("wrote", RES / "tables.md", "and", ROOT / "paper/paper3_tables.tex")
