# %% [markdown]
# # Step 8: Which industries are most exposed to CPI surprises?
#
# Two independent measures, for the Fama-French 12 and 49 industries:
# 1. **Industry portfolios** (no forest): value-weighted market-adjusted return of *all* CRSP
#    common stocks in the industry, regressed on the standardized surprise, and on the surprise,
#    a high-inflation dummy (last published YoY CPI > 3%) and their interaction. There is one
#    observation per release, so robust (HC1) standard errors are clustered by date.
# 2. **Forest**: the industry average of the doubly robust scores and predicted effects (CPZ
#    universe only, which has few utilities and financials).
#
# Units are bp per one-SD surprise. Negative = the industry does worse than the market on hot news.
# With this many industries some look extreme by luck, so the notebook also reports Holm p-values, a
# permutation test that surprises matter for *any* industry, and a held-out-years test of the ranking.

# %%
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import matplotlib.pyplot as plt
pd.set_option("display.width", 220, "display.max_columns", 30)
from IPython.display import display

ROOT = Path.cwd()
while not (ROOT / ".git").exists():
    ROOT = ROOT.parent
DP, DF, RES = ROOT / "data/pilot", ROOT / "data/forest", ROOT / "results/forest"
RAW = ROOT / "data/cpz/2_panels/panel_raw.parquet"
B = 1000         # permutation draws
NPART = 50       # random year partitions
rng = np.random.default_rng(20261215)

FF12 = {"NoDur": [(100, 999), (2000, 2399), (2700, 2749), (2770, 2799), (3100, 3199), (3940, 3989)],
        "Durbl": [(2500, 2519), (2590, 2599), (3630, 3659), (3710, 3711), (3714, 3714), (3716, 3716), (3750, 3751), (3792, 3792), (3900, 3939), (3990, 3999)],
        "Manuf": [(2520, 2589), (2600, 2699), (2750, 2769), (3000, 3099), (3200, 3569), (3580, 3629), (3700, 3709), (3712, 3713), (3715, 3715), (3717, 3749), (3752, 3791), (3793, 3799), (3830, 3839), (3860, 3899)],
        "Enrgy": [(1200, 1399), (2900, 2999)], "Chems": [(2800, 2829), (2840, 2899)],
        "BusEq": [(3570, 3579), (3660, 3692), (3694, 3699), (3810, 3829), (7370, 7379)],
        "Telcm": [(4800, 4899)], "Utils": [(4900, 4949)], "Shops": [(5000, 5999), (7200, 7299), (7600, 7699)],
        "Hlth": [(2830, 2839), (3693, 3693), (3840, 3859), (8000, 8099)], "Money": [(6000, 6999)]}
FF49 = {}
for line in open(ROOT / "code/ff49_siccodes.txt"):
    if not line.startswith("#"):
        n, a, b = line.split(); FF49.setdefault(n, []).append((int(a), int(b)))
assert len(FF49) == 49

def classify(sic, scheme):
    return next((n for n, rg in scheme.items() if any(a <= sic <= b for a, b in rg)), "Other")

# %% [markdown]
# ## 8.1 Industry portfolios around each release

# %%
panel = pd.read_parquet(DF / "panel.parquet")
rel = panel.drop_duplicates("cpi_date").set_index("cpi_date").sort_index()[["core_z", "head_z", "hi_infl", "core_grp", "year"]]
ev = pd.read_csv(DP / "event_calendar.csv", parse_dates=["cpi_date", "date"])
mkt = pd.read_csv(DP / "mkt_event_days.csv", parse_dates=["date"])
r = pd.read_parquet(DP / "crsp_event_days.parquet").merge(ev[ev.rel_day.isin([0, 1])], on="date").merge(mkt[["date", "mkt_vw"]], on="date")
r["ym"] = r.cpi_date.dt.strftime("%Y-%m")
raw = pd.read_parquet(RAW, columns=["ym", "permno", "MktBeta"]); raw["ym"] = raw.ym.astype(str)
r = r.merge(raw[raw.ym >= "2010-01"], on=["ym", "permno"], how="left")
r["x"] = (r.ret - r.mkt_vw) * 1e4
r["b"] = (r.ret - r.MktBeta.clip(-1, 4) * r.mkt_vw) * 1e4
w = r.pivot_table(index=["cpi_date", "permno"], columns="rel_day", values=["x", "b"])
s = pd.DataFrame({"x_d0": w[("x", 0)], "x_d01": w[("x", 0)] + w[("x", 1)], "b_d0": w[("b", 0)], "b_d01": w[("b", 0)] + w[("b", 1)]}).reset_index()
s = s.merge(r[r.rel_day == 0][["cpi_date", "permno", "prevcap"]], on=["cpi_date", "permno"]).dropna(subset=["prevcap"])
nm = pd.read_parquet(DF / "names.parquet")
k = s[["permno", "cpi_date"]].merge(nm, on="permno")
k = k[(k.cpi_date >= k.secinfostartdt) & (k.cpi_date <= k.secinfoenddt)].drop_duplicates(["permno", "cpi_date"])
s = s.merge(k[["permno", "cpi_date", "siccd"]], on=["permno", "cpi_date"], how="left")
s["siccd"] = pd.to_numeric(s.siccd, errors="coerce").fillna(0).astype(int)
print("share of stock-releases without a SIC code:", round((s.siccd == 0).mean(), 4))
for lab, sch in [("ff12", FF12), ("ff49", FF49)]:
    s[lab] = s.siccd.map({c: classify(c, sch) for c in s.siccd.unique()})

def portfolios(lab, y):
    d = s.dropna(subset=[y])
    g = d.assign(wy=d[y] * d.prevcap).groupby(["cpi_date", lab])[["wy", "prevcap"]].sum()
    return (g.wy / g.prevcap).astype(float).unstack(lab).reindex(rel.index)

firms = {lab: s.groupby(["cpi_date", lab]).size().unstack(lab).fillna(0) for lab in ["ff12", "ff49"]}
PORT = {(lab, y): portfolios(lab, y) for lab in ["ff12", "ff49"] for y in ["x_d0", "x_d01", "b_d0", "b_d01"]}
for lab in ["ff12", "ff49"]:
    miss = PORT[(lab, "x_d0")].isna().sum()
    print(lab, "industries:", PORT[(lab, "x_d0")].shape[1], "| with missing releases:", miss[miss > 0].to_dict(),
          "| fewer than 10 firms on average:", firms[lab].mean()[lambda v: v < 10].round(1).to_dict())

# %% [markdown]
# ## 8.2 Regressions and ranking (rank 1 = most hurt by a hot surprise)
# `slope` = all releases. `low` and `high` = slope in the low- and high-inflation regimes.

# %%
def ols(y, X):
    XtXi = np.linalg.inv(X.T @ X); b = XtXi @ X.T @ y; u = y - X @ b
    return b, XtXi @ (X.T * u ** 2) @ X @ XtXi * len(y) / (len(y) - X.shape[1])

def holm(p):
    o = np.argsort(p); a = np.empty(len(p))
    a[o] = np.minimum(1, np.maximum.accumulate(np.sort(p) * np.arange(len(p), 0, -1))); return a

def rank_table(lab, y, z):
    rows = []
    for ind, col in PORT[(lab, y)].items():
        ok = col.notna().to_numpy(); yy = col.to_numpy()[ok]; zz = rel[z].to_numpy()[ok]; hi = rel.hi_infl.to_numpy(float)[ok]
        b, V = ols(yy, np.column_stack([np.ones(ok.sum()), zz]))
        c, U = ols(yy, np.column_stack([np.ones(ok.sum()), zz, hi, zz * hi]))
        hs, hse = c[1] + c[3], np.sqrt(U[1, 1] + U[3, 3] + 2 * U[1, 3])
        rows.append(dict(industry=ind, firms=firms[lab][ind].mean(), slope=b[1], se=np.sqrt(V[1, 1]), low=c[1], low_se=np.sqrt(U[1, 1]),
                         high=hs, high_se=hse, inter=c[3], inter_se=np.sqrt(U[3, 3])))
    t = pd.DataFrame(rows)
    for a in ["slope", "high", "inter"]:
        se = t["se"] if a == "slope" else t[a + "_se"]
        t[a + "_p"] = 2 * stats.norm.sf(np.abs(t[a] / se)); t[a + "_holm"] = holm(t[a + "_p"].to_numpy())
    t["lo95"], t["hi95"] = t.slope - 1.96 * t.se, t.slope + 1.96 * t.se
    t = t.sort_values("slope").reset_index(drop=True); t.insert(0, "rank", t.index + 1)
    return t

RANK = {}
for lab in ["ff12", "ff49"]:
    for y in ["x_d0", "x_d01", "b_d0", "b_d01"]:
        for z in ["core_z", "head_z"]:
            t = rank_table(lab, y, z); RANK[(lab, y, z)] = t
            t.to_csv(RES / f"industry_{lab}_{y}_{z}.csv", index=False)
COLS = ["rank", "industry", "firms", "slope", "se", "lo95", "hi95", "slope_p", "slope_holm", "low", "high", "high_se", "inter", "inter_p", "inter_holm"]
for y in ["x_d0", "x_d01"]:
    for z in ["core_z", "head_z"]:
        print(f"\nFF12, {z}, {y}"); display(RANK[("ff12", y, z)][COLS].round(3))
print("\nFF49, core, day 0: 10 most and 10 least exposed")
t = RANK[("ff49", "x_d0", "core_z")]; display(pd.concat([t.head(10), t.tail(10)])[COLS].round(3))

# %% [markdown]
# ## 8.3 Do industries respond differently at all? Permutation test
# Statistic = sum of squared t-statistics over industries. Surprises are reshuffled across releases
# within calendar year, which keeps the dependence between industries. "high-inflation gap" uses the
# surprise x high-inflation coefficients.

# %%
def tstats(Y, z, hi=None):
    """t-statistics (HC1) of z, or of z*hi, for every column of Y at once."""
    X = np.column_stack([np.ones(len(z)), z] if hi is None else [np.ones(len(z)), z, hi, z * hi])
    A = np.linalg.inv(X.T @ X) @ X.T; b = A @ Y; U = Y - X @ b
    se = np.sqrt(((A[-1][:, None] * U) ** 2).sum(0) * len(z) / (len(z) - X.shape[1]))
    return b[-1] / se

def permute(z, yr):
    zp = z.copy()
    for a in np.unique(yr):
        i = np.where(yr == a)[0]; zp[i] = rng.permutation(zp[i])
    return zp

yr = rel.year.to_numpy(); hi = rel.hi_infl.to_numpy(float); perm = []
for lab in ["ff12", "ff49"]:
    for y in ["x_d0", "x_d01", "b_d0", "b_d01"]:
        Y = PORT[(lab, y)].dropna(axis=1).to_numpy()
        for z in ["core_z", "head_z"]:
            zz = rel[z].to_numpy(); obs = [(tstats(Y, zz) ** 2).sum(), (tstats(Y, zz, hi) ** 2).sum()]
            null = np.array([[(tstats(Y, q) ** 2).sum(), (tstats(Y, q, hi) ** 2).sum()] for q in (permute(zz, yr) for _ in range(B))])
            perm.append(dict(scheme=lab, outcome=y, surprise=z, industries=Y.shape[1], p_any_industry=(1 + (null[:, 0] >= obs[0]).sum()) / (B + 1),
                             p_high_infl_gap=(1 + (null[:, 1] >= obs[1]).sum()) / (B + 1)))
perm = pd.DataFrame(perm); perm.to_csv(RES / "industry_permutation.csv", index=False); display(perm.round(3))

# %% [markdown]
# ## 8.4 Does the ranking hold in held-out years?
# Years are split into 4 random folds (50 partitions). Industries are ranked by their slope in the
# training years. In the held-out years we go long the least exposed and short the most exposed
# quarter of industries, and regress that spread on the surprise. A **positive** slope means
# the ranking works. `rank_corr` is the Spearman correlation of training and held-out slopes.
# The p-value is from reshuffling surprises within year and repeating the whole procedure.
# `high` ranks on and evaluates only high-inflation releases (45 releases in few years).

# %%
years = np.unique(yr)
FOLDS = [dict(zip(years, np.random.default_rng(i).permutation(np.resize(np.arange(4), len(years))))) for i in range(NPART)]
FID = np.array([[f[a] for a in yr] for f in FOLDS])

def slopes(Y, z):
    zc = z - z.mean(); return zc @ Y / (zc @ zc)

def heldout(Y, z, fid, use):
    n = max(2, round(Y.shape[1] / 4)); out, rc = [], []
    for f in fid:
        sp = np.full(len(z), np.nan)
        for j in range(4):
            tr, te = (f != j) & use, (f == j) & use
            if tr.sum() < 10 or te.sum() < 3 or z[te].std() == 0: continue
            b = slopes(Y[tr], z[tr]); o = np.argsort(b)
            sp[te] = Y[te][:, o[-n:]].mean(1) - Y[te][:, o[:n]].mean(1)
            rc.append(stats.spearmanr(b, slopes(Y[te], z[te]))[0])
        m = ~np.isnan(sp); out.append(slopes(sp[m], z[m]))
    return np.mean(out), np.mean(rc), np.mean(np.array(out) > 0)

ho = []
for lab in ["ff12", "ff49"]:
    for y in ["x_d0", "x_d01", "b_d0", "b_d01"]:
        Y = PORT[(lab, y)].dropna(axis=1).to_numpy()
        for z in ["core_z", "head_z"]:
            zz = rel[z].to_numpy()
            for reg, use in [("all", np.ones(len(zz), bool)), ("high", hi == 1)]:
                o = heldout(Y, zz, FID, use)
                null = np.array([heldout(Y, permute(zz, yr), FID[:5], use)[0] for _ in range(200)])
                o5 = heldout(Y, zz, FID[:5], use)[0]  # same 5 partitions as the null draws
                ho.append(dict(scheme=lab, outcome=y, surprise=z, regime=reg, spread_slope=o[0], rank_corr=o[1], share_positive=o[2],
                               p_perm=(1 + (null >= o5).sum()) / 201))
ho = pd.DataFrame(ho); ho.to_csv(RES / "industry_heldout.csv", index=False); display(ho.round(3))

# %% [markdown]
# ## 8.5 Forest view: average effect by industry
# `dr` = mean doubly robust score, SE clustered by release; `tau` = mean out-of-bag predicted effect.
# `agree` = Spearman correlation between the forest's `dr` and the portfolio slopes above.
# The forest weights stocks equally, the portfolios by market value.

# %%
fr = []
for lab, sch in [("ff12", FF12), ("ff49", FF49)]:
    sic = pd.to_numeric(panel.siccd, errors="coerce").fillna(0).astype(int)
    ind = sic.map({c: classify(c, sch) for c in sic.unique()})
    base = panel[["permno", "cpi_date", "hi_infl"]].assign(industry=ind)
    for spec in ["core_d0", "core_d01", "head_d0", "head_d01", "core_d0_beta", "head_d0_beta"]:
        o = pd.read_parquet(DF / f"cf_{spec}.parquet"); o["cpi_date"] = o.cpi_date.dt.tz_convert("UTC").dt.tz_localize(None)  # R writes local time
        d = base.merge(o, on=["permno", "cpi_date"]); assert len(d) == len(o)
        for i, g in d.groupby("industry"):
            e = (g.dr - g.dr.mean()).groupby(g.cpi_date).sum(); G = len(e)
            h = g[g.hi_infl == 1]
            fr.append(dict(scheme=lab, spec=spec, industry=i, firms=len(g) / g.cpi_date.nunique(), dr=g.dr.mean(),
                           se=np.sqrt((e ** 2).sum()) / len(g) * np.sqrt(G / (G - 1)), tau=g.tau.mean(), tau_high=h.tau.mean(), tau_low=g[g.hi_infl == 0].tau.mean()))
fr = pd.DataFrame(fr); fr["p"] = 2 * stats.norm.sf(np.abs(fr.dr / fr.se))
fr.to_csv(RES / "industry_forest.csv", index=False)
display(fr[(fr.scheme == "ff12") & (fr.spec == "core_d0")].sort_values("dr").round(2))
for lab in ["ff12", "ff49"]:
    for spec, y, z in [("core_d0", "x_d0", "core_z"), ("core_d01", "x_d01", "core_z"), ("head_d0", "x_d0", "head_z"), ("head_d01", "x_d01", "head_z")]:
        m = fr[(fr.scheme == lab) & (fr.spec == spec)].merge(RANK[(lab, y, z)][["industry", "slope"]], on="industry")
        print(lab, spec, "agree:", round(stats.spearmanr(m.dr, m.slope)[0], 2))

# %% [markdown]
# ## 8.6 Figures

# %%
fig, ax = plt.subplots(1, 2, figsize=(11, 4.5), sharey=False)
for a, y, ttl in [(ax[0], "x_d0", "Day 0"), (ax[1], "x_d01", "Days 0 to +1")]:
    t = RANK[("ff12", y, "core_z")][::-1]
    a.errorbar(t.slope, t.industry, xerr=1.96 * t.se, fmt="o", color="#2b6cb0", capsize=3)
    a.axvline(0, color="grey", lw=.7); a.set_title(ttl + ", core CPI"); a.set_xlabel("Market-adjusted bp per 1 SD surprise (95% CI)")
fig.suptitle("Industry exposure to hot CPI news, most exposed at the top (value-weighted, all CRSP stocks)")
fig.tight_layout(); fig.savefig(RES / "fig_industry_ff12.png", dpi=150); plt.show()

fig, ax = plt.subplots(figsize=(7, 10))
t = RANK[("ff49", "x_d0", "core_z")][::-1]
ax.errorbar(t.slope, t.industry, xerr=1.96 * t.se, fmt="o", ms=4, color="#2b6cb0", capsize=2)
ax.axvline(0, color="grey", lw=.7); ax.tick_params(axis="y", labelsize=7)
ax.set_xlabel("Market-adjusted bp per 1 SD core surprise, day 0 (95% CI)"); ax.set_title("FF49 industry exposure, most exposed at the top")
fig.tight_layout(); fig.savefig(RES / "fig_industry_ff49.png", dpi=150); plt.show()
