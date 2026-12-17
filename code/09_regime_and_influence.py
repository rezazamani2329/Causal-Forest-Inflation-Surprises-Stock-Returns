# %% [markdown]
# # Step 9: State dependence of the average response, and influence of single releases
#
# Two checks used in the paper:
# 1. **Market and average-stock response by inflation regime**: regress the day-0 (and day 0..+1)
#    VW market return, the EW CRSP return, and the mean market-adjusted return of the forest sample on the surprise, a
#    high-inflation dummy (last published YoY CPI > 3%) and their interaction. One observation per
#    release, HC1 standard errors. The interaction p-value is also obtained by reshuffling surprises
#    across releases within calendar year.
# 2. **Influence**: the high-inflation slopes behind the paper's main claims, re-estimated leaving
#    out one release at a time (45 high-inflation releases).
#
# Outputs: `results/forest/regime_market.csv`, `results/forest/influence_high_infl.csv`.

# %%
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

ROOT = Path.cwd()
while not (ROOT / ".git").exists():
    ROOT = ROOT.parent
DP, DF, RES = ROOT / "data/pilot", ROOT / "data/forest", ROOT / "results/forest"
rng = np.random.default_rng(20261216)
B = 2000

p = pd.read_parquet(DF / "panel.parquet")
rel = p.drop_duplicates("cpi_date").set_index("cpi_date").sort_index()[["core_z", "head_z", "hi_infl", "year"]]
ev = pd.read_csv(DP / "event_calendar.csv", parse_dates=["cpi_date", "date"])
mkt = pd.read_csv(DP / "mkt_event_days.csv", parse_dates=["date"])
m = ev[ev.rel_day.isin([0, 1])].merge(mkt, on="date")
Y = {}
for v in ["mkt_vw", "mkt_ew"]:
    w = m.pivot(index="cpi_date", columns="rel_day", values=v).reindex(rel.index) * 1e4
    Y[(v, "d0")], Y[(v, "d01")] = w[0], w[0] + w[1]
for w in ["d0", "d01"]:
    Y[("xret_ew", w)] = p.groupby("cpi_date")["x_" + w].mean().reindex(rel.index) * 1e4

# %%
def ols(y, X):
    A = np.linalg.inv(X.T @ X); b = A @ X.T @ y; u = y - X @ b
    return b, A @ (X.T * u ** 2) @ X @ A * len(y) / (len(y) - X.shape[1])

def regime(y, z, hi):
    b, V = ols(y, np.column_stack([np.ones(len(y)), z, hi, z * hi]))
    return dict(low=b[1], low_se=V[1, 1] ** .5, high=b[1] + b[3], high_se=(V[1, 1] + V[3, 3] + 2 * V[1, 3]) ** .5,
                gap=b[3], gap_se=V[3, 3] ** .5)

def permute(z, yr):
    q = z.copy()
    for a in np.unique(yr):
        i = np.where(yr == a)[0]; q[i] = rng.permutation(q[i])
    return q

hi, yr, rows = rel.hi_infl.to_numpy(float), rel.year.to_numpy(), []
for (v, w), y in Y.items():
    y = y.to_numpy(float)
    for s in ["core_z", "head_z"]:
        z = rel[s].to_numpy(float)
        b, V = ols(y, np.column_stack([np.ones(len(y)), z])); r = regime(y, z, hi)
        null = np.array([(lambda q: q["gap"] / q["gap_se"])(regime(y, permute(z, yr), hi)) for _ in range(B)])
        rows.append(dict(outcome=v, window=w, surprise=s, all=b[1], all_se=V[1, 1] ** .5, **r,
                         gap_p=2 * stats.norm.sf(abs(r["gap"] / r["gap_se"])),
                         gap_perm_p=(1 + (np.abs(null) >= abs(r["gap"] / r["gap_se"])).sum()) / (B + 1)))
t = pd.DataFrame(rows); t.to_csv(RES / "regime_market.csv", index=False); print(t.round(3).to_string())
print("surprise SD by regime:\n", rel.groupby("hi_infl")[["core_z", "head_z"]].agg(["std", "count"]).round(2))

# %% [markdown]
# ## Leave-one-release-out influence on the high-inflation slopes
# Series: VW market, VW beta and forest long-short (least minus most exposed quintile), and the FF49
# construction and real estate portfolios, all day 0.

# %%
key = ["permno", "cpi_date"]
def q5(d, col, by=("cpi_date",)):  # 5 = lowest value of col (most exposed), as in step 7
    return 5 - np.minimum(4, (d.groupby(list(by))[col].rank(method="first", pct=True) * 5 - 1e-9).astype(int))

def spread(d, q, y):
    g = d.assign(q_=q, wy=d[y] * d.prevcap).groupby(["cpi_date", "q_"])[["wy", "prevcap"]].sum()
    g = (g.wy / g.prevcap).astype(float).unstack("q_"); return (g[1] - g[5]).reindex(rel.index) * 1e4

S = {("Market return", s): Y[("mkt_vw", "d0")] for s in ["core_z", "head_z"]}
for s in ["core", "head"]:
    h = pd.read_parquet(DF / f"heldout_{s}_d0.parquet"); h["cpi_date"] = h.cpi_date.dt.tz_convert("UTC").dt.tz_localize(None)
    d = p.merge(h.groupby(key, as_index=False).tau_cf.mean(), on=key); assert len(d) == len(p)
    d["nb"] = -d.MktBeta; d["bq"] = q5(d, "nb")
    S[("Beta long-short", s + "_z")] = spread(d, d.bq, "x_d0")
    S[("Forest long-short", s + "_z")] = spread(d, q5(d, "tau_cf"), "x_d0")
    S[("Forest within beta, beta-adj.", s + "_z")] = spread(d, q5(d, "tau_cf", ("cpi_date", "bq")), "b_d0")

# FF49 portfolios exactly as in step 8 (all CRSP stocks, value-weighted, market-adjusted, day 0)
FF49 = {}
for line in open(ROOT / "code/ff49_siccodes.txt"):
    if not line.startswith("#"):
        n, a, b = line.split(); FF49.setdefault(n, []).append((int(a), int(b)))
r = pd.read_parquet(DP / "crsp_event_days.parquet").merge(ev[ev.rel_day == 0], on="date").merge(mkt[["date", "mkt_vw"]], on="date").dropna(subset=["prevcap"])
nm = pd.read_parquet(DF / "names.parquet"); k = r[key].merge(nm, on="permno")
k = k[(k.cpi_date >= k.secinfostartdt) & (k.cpi_date <= k.secinfoenddt)].drop_duplicates(key)
r = r.merge(k[key + ["siccd"]], on=key, how="left"); r["siccd"] = pd.to_numeric(r.siccd, errors="coerce").fillna(0).astype(int)
for ind, lab in [("Cnstr", "Construction (FF49)"), ("RlEst", "Real estate (FF49)")]:
    g = r[r.siccd.map(lambda c: any(a <= c <= b for a, b in FF49[ind]))].assign(wy=lambda x: (x.ret - x.mkt_vw) * x.prevcap).groupby("cpi_date")[["wy", "prevcap"]].sum()
    for s in ["core_z", "head_z"]: S[(lab, s)] = (g.wy / g.prevcap * 1e4).reindex(rel.index)

out = []
for (lab, s), y in S.items():
    full = regime(y.to_numpy(float), rel[s].to_numpy(float), hi); loo = {}
    for d_ in rel.index[hi == 1]:
        k = rel.index != d_; loo[d_] = regime(y.to_numpy(float)[k], rel[s].to_numpy(float)[k], hi[k])
    L = pd.DataFrame(loo).T; i = (L.high - full["high"]).abs().idxmax()
    out.append(dict(series=lab, surprise=s, high=full["high"], high_se=full["high_se"], loo_min=L.high.min(), loo_max=L.high.max(),
                    min_abs_t=(L.high / L.high_se).abs().min(), most_influential=i.date(),
                    without=L.loc[i, "high"], without_se=L.loc[i, "high_se"]))
o = pd.DataFrame(out); print(o.round(2).to_string())
o.to_csv(RES / "influence_high_infl.csv", index=False)
