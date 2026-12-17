# %% [markdown]
# # Step 4: Linear benchmarks — sample, balance, average effects and interactions
#
# Fills Tables 1, 2, 3, 4, 5, A2 and the linear half of A6. Unit = stock × CPI release date.
# Treatment = standardized CPI surprise (continuous, 1 = one SD, positive = hot). Outcome =
# market-adjusted return in **basis points**. All standard errors are clustered by release date
# (190 clusters). Moderators are the 46 CPZ characteristics and 9 macro-state variables, each
# scaled to one standard deviation for the interaction tables. `Resid_Var` is dropped from the
# linear models because its rank is identical to `IdioVol`, and the recession dummy because it
# is 1 on only two releases (53 moderators).
#
# Main specification: core surprise, day 0. Day 0 to +1 and the headline surprise are run in
# parallel (design change after the pilot).

# %%
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

ROOT = Path.cwd()
while not (ROOT / ".git").exists():
    ROOT = ROOT.parent
DF, RES = ROOT / "data/forest", ROOT / "results/forest"
RES.mkdir(parents=True, exist_ok=True)

CHARS = ["r2_1", "r12_2", "r12_7", "r36_13", "ST_REV", "LT_Rev", "Investment", "NOA", "DPI2A", "NI",
         "PROF", "ATO", "CTO", "FC2Y", "OP", "PM", "RNA", "ROA", "ROE", "SGA2S", "D2A", "AC", "OA", "OL", "PCM",
         "A2ME", "BEME", "C", "CF", "CF2P", "D2P", "E2P", "Q", "S2P", "Lev",
         "AT", "Beta", "IdioVol", "LME", "LTurnover", "MktBeta", "Rel2High", "Resid_Var", "Spread", "SUV", "Variance"]
MACRO = ["infl_yoy", "hi_infl", "tight", "fedfunds", "vix", "recession", "tms", "dfy", "dp"]
# Resid_Var and IdioVol have identical monthly ranks (IdioVol = sqrt(Resid_Var)), so the linear
# models drop Resid_Var. The NBER recession dummy is 1 on only two releases (Apr and May 2020,
# both cool), so a surprise x recession term is identified by two clusters and makes the
# clustered covariance singular; it is also dropped from the linear models. That leaves
# 53 moderators (8 macro + 45 characteristics). The forest keeps all 46 characteristics + 9 macro.
MACRO_L = [m for m in MACRO if m != "recession"]
MODS = MACRO_L + [c for c in CHARS if c != "Resid_Var"]
MODS_ALL = MACRO + CHARS
NM = len(MODS)
SPECS = [("core_z", "x_d0"), ("core_z", "x_d01"), ("head_z", "x_d0"), ("head_z", "x_d01")]

p = pd.read_parquet(DF / "panel.parquet")
for c in [c for c in p.columns if c[:2] in ("x_", "b_") or c.startswith("raw_")]:
    p[c] = p[c] * 1e4  # basis points
p[MODS] = p[MODS].astype(float)
print(p.shape, p.cpi_date.nunique(), "releases")

# %% [markdown]
# ## Helper: OLS with standard errors clustered by date (numpy, fast enough for permutations)

# %%
def ols_cl(y, X, g):
    """OLS of y on X (with intercept already in X); CR1 covariance clustered on integer codes g."""
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ (X.T @ y)
    u = y - X @ b
    S = np.zeros((g.max() + 1, X.shape[1]))
    np.add.at(S, g, X * u[:, None])
    G, n, k = S.shape[0], len(y), X.shape[1]
    V = XtX_inv @ (S.T @ S) @ XtX_inv * G / (G - 1) * (n - 1) / (n - k)
    return b, V

def wald(b, V, idx):
    bb, VV = b[idx], V[np.ix_(idx, idx)]
    return float(bb @ np.linalg.solve(VV, bb))

def design(d, z, mods_int=(), controls=(), year_fe=False):
    """Columns: const, z, controls, year dummies, z*mods (mods centered and per SD)."""
    cols, names = [np.ones(len(d)), d[z].to_numpy()], ["const", "z"]
    for c in controls:
        cols.append(d[c].to_numpy()); names.append(c)
    if year_fe:
        for yr in sorted(d.year.unique())[1:]:
            cols.append((d.year == yr).to_numpy(float)); names.append(f"y{yr}")
    for m in mods_int:
        x = (d[m] - d[m].mean()) / d[m].std()
        cols.append(d[z].to_numpy() * x.to_numpy()); names.append("z:" + m)
    return np.column_stack(cols), names

def stars(pv):
    return "***" if pv < .01 else "**" if pv < .05 else "*" if pv < .1 else ""

# %% [markdown]
# ## Table 2: summary statistics and balance, hot vs near-zero core CPI days
# Difference and p-value from a regression of the variable on a hot dummy (hot and near-zero days
# only), clustered by date. Firm characteristics are monthly cross-sectional ranks, so they balance
# by construction; the macro rows are the real test.

# %%
hz = p[p.core_grp.isin(["hot", "zero"])].copy()
hz["hot"] = (hz.core_grp == "hot").astype(float)
gcode = hz.cpi_date.factorize()[0]
rows = []
for v in ["x_d0", "x_d01", "core_z"] + MODS_ALL:
    s = p[v]
    b, V = ols_cl(hz[v].to_numpy(float), np.column_stack([np.ones(len(hz)), hz.hot]), gcode)
    pv = 2 * stats.norm.sf(abs(b[1] / np.sqrt(V[1, 1])))
    rows.append(dict(var=v, N=s.notna().sum(), miss=100 * s.isna().mean(), mean=s.mean(), sd=s.std(), min=s.min(),
                     median=s.median(), max=s.max(), zero=hz.loc[hz.hot == 0, v].mean(), hot=hz.loc[hz.hot == 1, v].mean(),
                     diff=b[1], p=pv))
t2 = pd.DataFrame(rows)
# joint test: all 53 moderators predicting the hot label (linear probability, clustered by date)
BM = [m for m in MODS if hz[m].std() > 0]  # recession is 0 on every hot and near-zero day
Xs = (hz[BM] - hz[BM].mean()) / hz[BM].std()
b, V = ols_cl(hz.hot.to_numpy(), np.column_stack([np.ones(len(hz)), Xs]), gcode)
chi = wald(b, V, list(range(1, len(BM) + 1)))
MB = [m for m in MACRO_L if m in BM]
bm, Vm = ols_cl(hz.hot.to_numpy(), np.column_stack([np.ones(len(hz)), Xs[MB]]), gcode)
chim = wald(bm, Vm, list(range(1, len(MB) + 1)))
t2.to_csv(RES / "table2_balance.csv", index=False)
print(t2.round(3).to_string())
print(f"Joint chi2({len(BM)}) all moderators -> hot: {chi:.1f}, p = {stats.chi2.sf(chi, len(BM)):.3g}; macro only chi2({len(MB)}) = {chim:.1f}, p = {stats.chi2.sf(chim, len(MB)):.3g}")
pd.DataFrame([dict(test="all", chi2=chi, df=len(BM), p=stats.chi2.sf(chi, len(BM))),
              dict(test="macro", chi2=chim, df=len(MB), p=stats.chi2.sf(chim, len(MB)))]).to_csv(RES / "table2_joint.csv", index=False)

# %% [markdown]
# ## Table 3: average effect of a one-SD CPI surprise (bp)
# (1) no controls; (2) year fixed effects; (3) + 46 characteristics and macro state;
# (4) + surprise × all 53 moderators (centered, so the z coefficient is the average effect).
# Panel B replaces z by hot and cool dummies (near-zero = control). Panel C is a placebo: the
# same surprise assigned to day −5 (and days −5..−4), a non-announcement day.

# %%
def avg_effect(d, z, y):
    d = d.dropna(subset=[y])
    g = d.cpi_date.factorize()[0]
    out = []
    for k, (ctrl, fe, inter) in enumerate([((), False, ()), ((), True, ()), (MODS, True, ()), (MODS, True, MODS)]):
        X, names = design(d, z, mods_int=inter, controls=ctrl, year_fe=fe)
        b, V = ols_cl(d[y].to_numpy(), X, g)
        resid = d[y].to_numpy() - X @ b
        r2 = 1 - resid.var() / d[y].var()
        out.append(dict(col=k + 1, coef=b[1], se=np.sqrt(V[1, 1]), n=len(d), G=g.max() + 1, r2=r2))
    return out

def hot_cool(d, zgrp, y):
    d = d.dropna(subset=[y])
    g = d.cpi_date.factorize()[0]
    out = []
    for k, (ctrl, fe) in enumerate([((), False), ((), True), (MODS, True)]):
        dd = d.assign(hot=(d[zgrp] == "hot").astype(float), cool=(d[zgrp] == "cool").astype(float))
        X, names = design(dd, "hot", controls=("cool",) + tuple(ctrl), year_fe=fe)
        b, V = ols_cl(dd[y].to_numpy(), X, g)
        a = np.zeros(len(b)); a[1] = 1; a[2] = 1  # hot - |cool| = hot + cool if cool > 0
        out.append(dict(col=k + 1, hot=b[1], hot_se=np.sqrt(V[1, 1]), cool=b[2], cool_se=np.sqrt(V[2, 2]),
                        asym=b[1] + b[2], asym_se=np.sqrt(a @ V @ a)))
    return out

t3 = []
for z, y in SPECS:
    grp = z.replace("_z", "_grp")
    for r_ in avg_effect(p, z, y): t3.append(dict(panel="A", z=z, y=y, **r_))
    for r_ in hot_cool(p, grp, y): t3.append(dict(panel="B", z=z, y=y, **r_))
    yp = {"x_d0": "x_plc0", "x_d01": "x_plc01"}[y]
    for r_ in avg_effect(p, z, yp): t3.append(dict(panel="C", z=z, y=y, **r_))
t3 = pd.DataFrame(t3)
t3.to_csv(RES / "table3_average.csv", index=False)
for (z, y), d in t3.groupby(["z", "y"], sort=False):
    print(f"\n--- {z}, {y} ---")
    for _, r_ in d.iterrows():
        if r_.panel == "B":
            print(f"B col{r_.col}: hot {r_.hot:.2f} ({r_.hot_se:.2f})  cool {r_.cool:.2f} ({r_.cool_se:.2f})  hot-|cool| {r_.asym:.2f} ({r_.asym_se:.2f})")
        else:
            print(f"{r_.panel} col{r_.col}: {r_.coef:.2f}{stars(2*stats.norm.sf(abs(r_.coef/r_.se)))} ({r_.se:.2f})  N={r_.n} G={r_.G} R2={r_.r2:.4f}")

# %% [markdown]
# ## Table A2: market-level benchmarks (bp per SD)

# %%
mkt = pd.read_csv(ROOT / "data/pilot/mkt_event_days.csv", parse_dates=["date"])
ev = pd.read_csv(ROOT / "data/pilot/event_calendar.csv", parse_dates=["cpi_date", "date"])
cpi = p.drop_duplicates("cpi_date")[["cpi_date", "core_z", "head_z"]]
m0 = ev[ev.rel_day == 0].merge(mkt, on="date").merge(cpi, on="cpi_date")
a2 = []
for z in ["core_z", "head_z"]:
    for idx in ["mkt_vw", "mkt_ew"]:
        X = np.column_stack([np.ones(len(m0)), m0[z]])
        b, V = ols_cl(m0[idx].to_numpy() * 1e4, X, np.arange(len(m0)))
        a2.append(dict(z=z, row=idx, coef=b[1], se=np.sqrt(V[1, 1])))
    # stock-level raw return (not market-adjusted), year FE and full controls
    for lab, ctrl in [("stock_yearFE", ()), ("stock_controls", MODS)]:
        d = p.dropna(subset=["raw_d0"]); g = d.cpi_date.factorize()[0]
        X, _ = design(d, z, controls=ctrl, year_fe=True)
        b, V = ols_cl(d.raw_d0.to_numpy(), X, g)
        a2.append(dict(z=z, row=lab, coef=b[1], se=np.sqrt(V[1, 1])))
a2 = pd.DataFrame(a2); a2.to_csv(RES / "tableA2_market.csv", index=False); print(a2.round(2))

# %% [markdown]
# ## Table 4: interactions, one at a time and all 53 jointly (bp per SD surprise per SD moderator)
# One at a time: y = a + b·z + c·m + d·z·m + year FE. Joint: y = a + b·z + Σ c·m + Σ d·z·m + year FE.
# Holm-adjusted p-values for the 53 joint tests.

# %%
def interactions(d, z, y):
    d = d.dropna(subset=[y]).reset_index(drop=True)
    g = d.cpi_date.factorize()[0]
    rows = []
    for m in MODS:
        X, names = design(d, z, mods_int=[m], controls=[m], year_fe=True)
        b, V = ols_cl(d[y].to_numpy(), X, g)
        rows.append(dict(mod=m, one=b[-1], one_se=np.sqrt(V[-1, -1])))
    X, names = design(d, z, mods_int=MODS, controls=MODS, year_fe=True)
    b, V = ols_cl(d[y].to_numpy(), X, g)
    k0 = len(names) - NM
    for i, m in enumerate(MODS):
        rows[i].update(joint=b[k0 + i], joint_se=np.sqrt(V[k0 + i, k0 + i]))
    t = pd.DataFrame(rows)
    t["one_p"] = 2 * stats.norm.sf(abs(t.one / t.one_se))
    t["joint_p"] = 2 * stats.norm.sf(abs(t.joint / t.joint_se))
    o = np.argsort(t.joint_p.to_numpy()); adj = np.minimum(1, np.maximum.accumulate(t.joint_p.to_numpy()[o] * (NM - np.arange(NM))))
    t.loc[o, "joint_p_holm"] = adj
    idx = list(range(k0, k0 + NM))
    W = wald(b, V, idx)
    Wm = wald(b, V, list(range(k0, k0 + len(MACRO_L))))  # z x macro (regime) terms
    return t, W, Wm, X, names, g, d

t4all, t5 = {}, []
for z, y in SPECS:
    t, W, Wm, X, names, g, d = interactions(p, z, y)
    t4all[(z, y)] = t
    t.to_csv(RES / f"table4_{z}_{y}.csv", index=False)
    G = g.max() + 1
    t5.append(dict(z=z, y=y, wald=W, p_chi2=stats.chi2.sf(W, NM), p_F=stats.f.sf(W / NM, NM, G - 1), wald_macro=Wm,
                   p_macro=stats.chi2.sf(Wm, len(MACRO_L))))
    print(f"\n=== {z} {y}: joint Wald chi2({NM}) = {W:.1f}  p = {stats.chi2.sf(W, NM):.3g}  F p = {stats.f.sf(W/NM, NM, G-1):.3g}; z x macro chi2({len(MACRO_L)}) = {Wm:.1f}")
    print(t.assign(sig=t.joint_p.map(stars)).round(3).to_string())

# %% [markdown]
# ## Table 5: date-level permutation test of the joint Wald statistic
# The 190 release-level surprises are reshuffled across dates **within calendar year**; the
# 53-interaction Wald statistic is recomputed each time. B = 500 for the main specification
# (core, day 0) and 200 for the others. With 190 clusters and 53 tested terms the asymptotic
# chi-square p-value is unreliable, so the permutation p-value is the one to read.

# %%
rng = np.random.default_rng(20261214)
for row in t5:
    z, y = row["z"], row["y"]
    B = 500 if (z, y) == ("core_z", "x_d0") else 200
    d = p.dropna(subset=[y]).reset_index(drop=True)
    g = d.cpi_date.factorize()[0]
    X0, names = design(d, z, mods_int=MODS, controls=MODS, year_fe=True)
    k0 = len(names) - NM
    Zm = ((d[MODS] - d[MODS].mean()) / d[MODS].std()).to_numpy()
    rel = d.drop_duplicates("cpi_date")[["cpi_date", "year", z]].reset_index(drop=True)
    pos = d.cpi_date.map({c: i for i, c in enumerate(rel.cpi_date)}).to_numpy()
    yv = d[y].to_numpy()
    null = []
    for bdraw in range(B):
        zp = rel[z].to_numpy().copy()
        for yr, ix in rel.groupby("year").indices.items():
            zp[ix] = rng.permutation(zp[ix])
        zs = zp[pos]
        X = X0.copy(); X[:, 1] = zs; X[:, k0:] = zs[:, None] * Zm
        b, V = ols_cl(yv, X, g)
        null.append(wald(b, V, list(range(k0, k0 + NM))))
    null = np.array(null)
    row.update(p_perm=(1 + (null >= row["wald"]).sum()) / (B + 1), perm_q95=np.quantile(null, .95), B=B)
    print(f"Permutation {z} {y}: observed {row['wald']:.1f}, null median {np.median(null):.1f}, 95th pct {np.quantile(null,.95):.1f}, p = {row['p_perm']:.3f}")
t5 = pd.DataFrame(t5); t5.to_csv(RES / "table5_joint.csv", index=False); print(t5.round(4).to_string())

# %% [markdown]
# ## Table A6 (linear part): is the B/M (duration) interaction a high-inflation phenomenon?
# "Without regime terms" drops the 9 surprise × macro interactions; "with" keeps them.

# %%
a6 = []
for z, y in SPECS:
    d = p.dropna(subset=[y]).reset_index(drop=True); g = d.cpi_date.factorize()[0]
    for lab, mods in [("without", [m for m in MODS if m not in MACRO_L]), ("with", MODS)]:
        X, names = design(d, z, mods_int=["BEME"], controls=["BEME"] + (MACRO_L if lab == "with" else []), year_fe=True)
        if lab == "with":  # add z x macro to the one-at-a-time BEME regression
            X2, n2 = design(d, z, mods_int=MACRO_L, year_fe=False); X = np.column_stack([X, X2[:, 2:]])
        b, V = ols_cl(d[y].to_numpy(), X, g)
        one, one_se = b[names.index("z:BEME")], np.sqrt(V[names.index("z:BEME"), names.index("z:BEME")])
        X, names = design(d, z, mods_int=mods, controls=MODS, year_fe=True)
        b, V = ols_cl(d[y].to_numpy(), X, g)
        i = names.index("z:BEME"); k0 = names.index("z:" + mods[0])
        W = wald(b, V, list(range(k0, k0 + len(mods))))
        a6.append(dict(z=z, y=y, spec=lab, one=one, one_se=one_se, joint=b[i], joint_se=np.sqrt(V[i, i]),
                       wald=W, df=len(mods), p=stats.chi2.sf(W, len(mods))))
a6 = pd.DataFrame(a6); a6.to_csv(RES / "tableA6_linear.csv", index=False); print(a6.round(3).to_string())
