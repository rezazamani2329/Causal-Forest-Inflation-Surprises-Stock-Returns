"""Write the README figures (docs/figures/*.png) from the aggregated results in results/forest/*.csv.
Run from the repo root: .venv/bin/python code/make_readme_figures.py"""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
R, F = ROOT / "results/forest", ROOT / "docs/figures"
F.mkdir(parents=True, exist_ok=True)
rd = lambda n: pd.read_csv(R / f"{n}.csv")
BLUE, ORANGE, INK, MUTED = "#2a6fb0", "#c05621", "#222222", "#6b6b6b"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#9a9a9a",
                     "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK, "ytick.color": INK, "figure.facecolor": "white", "axes.titlesize": 10.5})

def save(fig, name):
    fig.tight_layout(); fig.savefig(F / f"{name}.png", dpi=200); plt.close(fig)
def zero(ax, v=False): (ax.axvline if v else ax.axhline)(0, color="#9a9a9a", lw=.8, zorder=0)

# 1. market response by inflation regime
d = rd("regime_market"); fig, ax = plt.subplots(1, 2, figsize=(8, 3.4), sharey=True)
for a, w, t in zip(ax, ["d0", "d01"], ["Release day", "Release day and next day"]):
    for k, (g, c, m, l) in enumerate([("low", BLUE, "o", "Low inflation (145 releases)"), ("high", ORANGE, "s", "High inflation (45 releases)")]):
        q = [d[(d.outcome == "mkt_vw") & (d.window == w) & (d.surprise == z)].iloc[0] for z in ("core_z", "head_z")]
        x = np.arange(2) + (k - .5) * .28
        a.errorbar(x, [r[g] for r in q], yerr=[1.96 * r[g + "_se"] for r in q], fmt=m, ms=7, color=c, lw=1.8, label=l)
        for xi, r in zip(x, q): a.annotate(f"{r[g]:.0f}".replace("-0", "0").replace("-", "−"), (xi, r[g]), xytext=(8, 0), textcoords="offset points", va="center", fontsize=9)
    zero(a); a.set_xticks([0, 1], ["Core CPI", "Headline CPI"]); a.set_xlim(-.5, 1.6); a.set_title(t, loc="left")
ax[0].set_ylabel("Market return (bp per SD surprise)"); ax[0].legend(frameon=False, loc="lower left", fontsize=9)
save(fig, "fig1_regime")

# 2. variable importance
NAMES = dict(fedfunds="Federal funds rate", infl_yoy="Inflation", tms="Term spread", dp="Dividend–price ratio", vix="VIX", dfy="Default spread", hi_infl="High-inflation regime",
             Beta="CAPM beta", LME="Size", LTurnover="Turnover", r12_2="Momentum (12–2)", Rel2High="Price to 52-week high", Spread="Bid–ask spread", Variance="Return variance", MktBeta="Market beta")
MACRO = {"fedfunds", "infl_yoy", "tms", "dp", "vix", "dfy", "hi_infl", "tight", "recession"}
v = rd("cf_variable_importance"); v = v[(v.spec == "core_d0") & (v["rank"] <= 12)].sort_values("rank", ascending=False)
fig, ax = plt.subplots(figsize=(8, 4)); b = ax.barh([NAMES[x] for x in v["var"]], 100 * v.importance, height=.62, color=[ORANGE if x in MACRO else BLUE for x in v["var"]])
ax.bar_label(b, fmt="%.1f", padding=3, fontsize=9); ax.set_xlabel("Share of splits, weighted by depth (%)"); ax.tick_params(left=False); ax.spines["left"].set_visible(False)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=ORANGE), plt.Rectangle((0, 0), 1, 1, color=BLUE)], ["State of the economy", "Firm characteristic"], frameon=False, loc="lower right")
save(fig, "fig2_importance")

# 3. held-out ranking quality of every rule
d = rd("heldout_table10").set_index(["spec", "rule"]); RL = dict(forest="Causal forest", linear="Interacted linear model", beta="Market beta", duration="Low book-to-market", random="Random", lasso="Lasso")
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2), sharex=True, sharey=True); y = np.arange(len(RL))[::-1]
for a, s, t in zip(ax, ["core_d0", "head_d0"], ["Core CPI, release day", "Headline CPI, release day"]):
    m, se = d.loc[s].loc[list(RL), "median"], d.loc[s].loc[list(RL), "median_se"]
    a.errorbar(m, y, xerr=1.96 * se, fmt="o", ms=7, color=BLUE, lw=1.8); zero(a, True); a.set_yticks(y, RL.values()); a.set_ylim(-.5, 5.7); a.set_title(t, loc="left"); a.set_xlabel("AUTOC (bp per SD surprise)")
    for mi, yi in zip(m, y): a.annotate(f"{mi:.1f}".replace("-", "−"), (mi, yi), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8.5)
save(fig, "fig3_heldout")

# 4. targeting curve of the forest in held-out years
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2), sharey=True)
for a, s, t in zip(ax, ["core_d0", "head_d0"], ["Core CPI, release day", "Headline CPI, release day"]):
    q = rd(f"heldout_toc_{s}"); a.plot(q.q, q.estimate, color=BLUE, lw=2); a.fill_between(q.q, q.estimate - 1.96 * q["std.err"], q.estimate + 1.96 * q["std.err"], color=BLUE, alpha=.15, lw=0)
    zero(a); a.set_title(t, loc="left"); a.set_xlabel("Share of stocks ranked as most exposed")
ax[0].set_ylabel("Extra loss vs. average\n(bp per SD surprise)")
save(fig, "fig4_targeting")

# 5. forest against beta, portfolio spreads
d = rd("table7C_regime_beta"); d = d[d.weight == "vw"].set_index(["spec", "rule", "returns"])
ROW = [("beta", "market-adjusted", "Sort on market beta"), ("forest", "market-adjusted", "Sort on causal forest"), ("forest within beta", "beta-adjusted", "Forest within beta groups,\nbeta-adjusted returns")]
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2), sharex=True, sharey=True); y = np.arange(len(ROW))[::-1]
for a, s, t in zip(ax, ["core_d0", "head_d0"], ["Core CPI, release day", "Headline CPI, release day"]):
    for k, (g, c, m, l) in enumerate([("low", BLUE, "o", "Low inflation"), ("high", ORANGE, "s", "High inflation")]):
        e = np.array([d.loc[(s, r, ret), g] for r, ret, _ in ROW]); se = e / np.array([d.loc[(s, r, ret), g + "_t"] for r, ret, _ in ROW])
        yy = y + (.16 if k else -.16); a.errorbar(e, yy, xerr=1.96 * se, fmt=m, ms=6.5, color=c, lw=1.8, label=l)
        for ei, yi in zip(e, yy): a.annotate(f"{ei:.0f}".replace("-", "−"), (ei, yi), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=8.5)
    zero(a, True); a.set_yticks(y, [r[2] for r in ROW]); a.set_ylim(-.5, 2.6); a.set_title(t, loc="left"); a.set_xlabel("Least minus most exposed quintile\n(bp per SD surprise)")
h, l = ax[0].get_legend_handles_labels(); fig.tight_layout(); fig.legend(h[::-1], l[::-1], frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(.5, 1.07)); fig.savefig(F / "fig5_forest_vs_beta.png", dpi=200, bbox_inches="tight"); plt.close(fig)

# 6. industries with the largest losses and gains in high inflation
IN = dict(Cnstr="Construction", RlEst="Real estate", ElcEq="Electrical equipment", Rubbr="Rubber and plastic", BldMt="Construction materials", Txtls="Textiles", Chips="Electronic equipment", Clths="Apparel", Fun="Entertainment", Coal="Coal",
          Telcm="Communication", Agric="Agriculture", Beer="Beer and liquor", Oil="Petroleum and natural gas", Insur="Insurance", Drugs="Pharmaceuticals", Guns="Defense", Smoke="Tobacco products", Food="Food products", Other="Other", Soda="Candy and soda")
a0 = rd("industry_ff49_x_d0_core_z").sort_values("high"); s = pd.concat([a0.head(8), a0.tail(8)])[::-1]
fig, ax = plt.subplots(figsize=(8, 5.2)); y = np.arange(len(s)) + np.where(np.arange(len(s)) >= 8, .7, 0)
ax.errorbar(s.high, y + .15, xerr=1.96 * s.high_se, fmt="s", ms=6, color=ORANGE, lw=1.8, label="High inflation"); ax.errorbar(s.low, y - .18, xerr=1.96 * s.low_se, fmt="o", ms=5, color=BLUE, lw=1.4, label="Low inflation")
zero(ax, True); ax.set_yticks(y, [IN[i] for i in s.industry]); ax.set_xlabel("Industry return minus market return (bp per SD core surprise)"); ax.legend(frameon=False, loc="lower left")
save(fig, "fig6_industries")
print(s[["industry", "high", "high_se", "low"]].round(1).to_string()); print("wrote", len(list(F.glob("*.png"))), "figures")
