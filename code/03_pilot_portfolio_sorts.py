# %% [markdown]
# # Step 3: Pilot — characteristic-sorted spreads around CPI releases
#
# Pilot: do characteristic-sorted spreads respond to CPI surprises?
#
# Inputs (data/pilot/, built by 01 and 02) plus the CPZ rank-normalized panel. In that panel
# row `ym` holds month-ym returns and characteristics known at the end of ym-1, so the
# characteristics for a release in month m are taken from row ym = m (pre-release).
# Outputs: docs/pilot/tables.md and figures in docs/pilot/.

# %%
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.formula.api as smf
import matplotlib.pyplot as plt

ROOT = Path.cwd()
while not (ROOT / ".git").exists():  # works from code/, notebooks/ or the repo root
    ROOT = ROOT.parent
DP, OUT = ROOT / "data/pilot", ROOT / "docs/pilot"
PANEL = ROOT / "data/cpz/2_panels/panel_ranked.parquet"
WINDOWS = {"d0": (0, 0), "d0_1": (0, 1), "pre_m5_m1": (-5, -1), "post_2_5": (2, 5)}
DAYS = {f"day{k}": (k, k) for k in range(-5, 6)}  # single days, for the event-time figure
SORTS = {  # name: (column, label of quintile 5 = the "long" leg)
    "dur_bm": ("dur_bm", "long duration (low B/M)"),
    "dur_val": ("dur_val", "long duration (low valuation ratios)"),
    "size": ("LME", "big"),
    "lev": ("Lev", "high leverage"),
}
TXT = []

def out(s=""):
    print(s); TXT.append(s)

def rank(x):
    return x.rank(pct=True) - 0.5

def load():
    cpi = pd.read_csv(DP / "cpi_surprises.csv", parse_dates=["date"]).rename(columns={"date": "cpi_date"})
    ev = pd.read_csv(DP / "event_calendar.csv", parse_dates=["cpi_date", "date"])
    mkt = pd.read_csv(DP / "mkt_event_days.csv", parse_dates=["date"])
    r = pd.read_parquet(DP / "crsp_event_days.parquet")
    r = r.merge(mkt[["date", "mkt_vw"]], on="date")
    r["xret"] = r.ret - r.mkt_vw
    r = r.merge(ev, on="date")
    ch = pd.read_parquet(PANEL, columns=["ym", "permno", "BEME", "E2P", "CF2P", "D2P", "S2P", "LME", "Lev"])
    ch["ym"] = ch.ym.astype(str)
    ch = ch[ch.ym >= "2010-01"]
    ch["dur_bm"] = -ch.BEME
    ch["dur_val"] = -ch[["BEME", "E2P", "CF2P", "D2P", "S2P"]].mean(axis=1)
    ch["dur_val"] = ch.groupby("ym").dur_val.transform(rank)
    r["ym"] = r.cpi_date.dt.strftime("%Y-%m")
    r = r.merge(ch[["ym", "permno", "dur_bm", "dur_val", "LME", "Lev"]], on=["ym", "permno"])  # CPZ universe
    w0 = r[r.rel_day == 0][["permno", "cpi_date", "prevcap"]].rename(columns={"prevcap": "w"})
    rows = []
    for name, (a, b) in {**WINDOWS, **DAYS}.items():
        s = r[(r.rel_day >= a) & (r.rel_day <= b)]
        g = s.groupby(["permno", "cpi_date"]).agg(xret=("xret", "sum"), n=("xret", "size"),
                                                   mret=("mkt_vw", "sum")).reset_index()
        g = g[g.n == b - a + 1].drop(columns="n")
        g["win"] = name
        rows.append(g)
    st = pd.concat(rows).merge(w0, on=["permno", "cpi_date"])
    st = st.merge(r[r.rel_day == 0][["permno", "cpi_date", "dur_bm", "dur_val", "LME", "Lev"]], on=["permno", "cpi_date"])
    st = st.merge(cpi[["cpi_date", "core_z", "head_z", "core_grp", "head_grp", "core_surp", "head_surp"]], on="cpi_date")
    return st.dropna(subset=["w"]), cpi

def portfolios(st):
    """Quintile portfolio market-adjusted returns per release and window (EW and VW)."""
    res = []
    for name, (col, _) in SORTS.items():
        q = st.groupby(["win", "cpi_date"])[col].transform(lambda x: pd.qcut(x, 5, labels=False, duplicates="drop") + 1)
        t = st.assign(q=q)
        ew = t.groupby(["win", "cpi_date", "q"]).xret.mean()
        vw = t.groupby(["win", "cpi_date", "q"]).apply(lambda g: np.average(g.xret, weights=g.w))
        p = pd.concat([ew.rename("ew"), vw.rename("vw")], axis=1).reset_index().assign(sort=name)
        res.append(p)
    return pd.concat(res)

def reg(y, x, d):
    m = smf.ols(f"{y} ~ {x}", d).fit(cov_type="HC1")  # one obs per release = clustered by date
    return m.params[x] * 1e4, m.bse[x] * 1e4, m.tvalues[x], int(m.nobs)

def fmt(b, se, t):
    star = "***" if abs(t) > 2.58 else "**" if abs(t) > 1.96 else "*" if abs(t) > 1.645 else ""
    return f"{b:6.1f}{star} ({se:.1f})"

def main():
    st, cpi = load()
    pf = portfolios(st)
    rel = st[["cpi_date", "core_z", "head_z", "core_grp", "head_grp"]].drop_duplicates()
    mk = st.groupby(["win", "cpi_date"]).mret.first().reset_index().merge(rel, on="cpi_date")

    out("## 1. Market (VW CRSP common stocks) return on the standardized surprise, bp per 1 SD")
    out("| window | core | headline | N |\n|---|---|---|---|")
    for wn in WINDOWS:
        d = mk[mk.win == wn]
        c, h = reg("mret", "core_z", d), reg("mret", "head_z", d)
        out(f"| {wn} | {fmt(*c[:3])} | {fmt(*h[:3])} | {c[3]} |")

    sp = pf.pivot_table(index=["sort", "win", "cpi_date"], columns="q", values=["ew", "vw"])
    spread = pd.DataFrame({"ew": sp[("ew", 5)] - sp[("ew", 1)], "vw": sp[("vw", 5)] - sp[("vw", 1)]}).reset_index()
    spread = spread.merge(rel, on="cpi_date")
    spread.to_csv(DP / "spreads.csv", index=False)

    out("\n## 2. Q5 minus Q1 spread (market-adjusted) on the standardized surprise, bp per 1 SD")
    out("Q5 = long duration (low B/M or low valuation ratios), big, high leverage. HC1 SEs, one obs per release.\n")
    out("| sort | window | core EW | core VW | headline EW | headline VW | N |\n|---|---|---|---|---|---|---|")
    for s in SORTS:
        for wn in WINDOWS:
            d = spread[(spread["sort"] == s) & (spread.win == wn)]
            cells = [fmt(*reg(v, z, d)[:3]) for z in ["core_z", "head_z"] for v in ["ew", "vw"]]
            out(f"| {s} | {wn} | " + " | ".join(cells) + f" | {len(d)} |")

    out("\n## 3. Hot / zero / cool group means of the day-0 duration spread (B/M sort, VW, bp)")
    out("| treatment | hot | zero | cool | hot - cool (t) |\n|---|---|---|---|---|")
    for z, gcol in [("core", "core_grp"), ("headline", "head_grp")]:
        for s in ["dur_bm", "dur_val"]:
            d = spread[(spread["sort"] == s) & (spread.win == "d0")]
            g = d.groupby(gcol).vw.agg(["mean", "sem", "size"]) * [1e4, 1e4, 1]
            hc = smf.ols("vw ~ C(g)", d[d[gcol] != "zero"].assign(g=d[gcol])).fit(cov_type="HC1")
            k = [i for i in hc.params.index if "hot" in i][0]
            cell = lambda x: f"{g.loc[x,'mean']:.1f} ({g.loc[x,'sem']:.1f}, n={int(g.loc[x,'size'])})"
            out(f"| {z}, {s} | {cell('hot')} | {cell('zero')} | {cell('cool')} | {hc.params[k]*1e4:.1f} ({hc.tvalues[k]:.2f}) |")

    out("\n## 4. Stock-level pooled regression, day 0 and day 0..+1 (market-adjusted return, bp)")
    out("xret = a + b z + sum_c (g_c char_c + d_c z*char_c); chars rank-normalized to [-0.5,0.5]; SEs clustered by release date.\n")
    out("| term | core d0 | core d0..+1 | headline d0 | headline d0..+1 |\n|---|---|---|---|---|")
    cols = {}
    for z in ["core_z", "head_z"]:
        for wn in ["d0", "d0_1"]:
            d = st[st.win == wn].dropna(subset=["dur_bm", "LME", "Lev"])
            m = smf.ols(f"xret ~ {z} * (dur_bm + LME + Lev)", d).fit(cov_type="cluster", cov_kwds={"groups": d.cpi_date.factorize()[0]})
            cols[(z, wn)] = m
    for term in ["{z}", "{z}:dur_bm", "{z}:LME", "{z}:Lev"]:
        cells = []
        for (z, wn), m in cols.items():
            k = term.format(z=z)
            cells.append(fmt(m.params[k] * 1e4, m.bse[k] * 1e4, m.tvalues[k]))
        out(f"| {term.format(z='z')} | " + " | ".join(cells) + " |")
    out(f"\nN stock-releases (d0): {int(cols[('core_z','d0')].nobs)}, releases: {st.cpi_date.nunique()}")

    out("\n## 5. Subperiods: day-0 VW duration spread (B/M) on core z, bp per 1 SD")
    out("| period | coef | N |\n|---|---|---|")
    d = spread[(spread["sort"] == "dur_bm") & (spread.win == "d0")]
    for lab, m in [("2010-2019", d.cpi_date.dt.year <= 2019), ("2020-2025", d.cpi_date.dt.year >= 2020),
                   ("2021-2023 (high inflation)", d.cpi_date.dt.year.between(2021, 2023))]:
        b = reg("vw", "core_z", d[m]); out(f"| {lab} | {fmt(*b[:3])} | {b[3]} |")
        b = reg("vw", "head_z", d[m]); out(f"| {lab}, headline | {fmt(*b[:3])} | {b[3]} |")

    out("\n## 6. Robustness: day-0 and day 0..+1 VW spreads on core z, dropping releases with |z| > 2 (either measure)")
    out("| sort | window | all | drop big | N drop big |\n|---|---|---|---|---|")
    big = spread[(spread.core_z.abs() > 2) | (spread.head_z.abs() > 2)].cpi_date.unique()
    for so in ["dur_bm", "dur_val", "lev"]:
        for wn in ["d0", "d0_1"]:
            d = spread[(spread["sort"] == so) & (spread.win == wn)]
            a, b = reg("vw", "core_z", d), reg("vw", "core_z", d[~d.cpi_date.isin(big)])
            out(f"| {so} | {wn} | {fmt(*a[:3])} | {fmt(*b[:3])} | {b[3]} |")
    out(f"\nDropped releases: {', '.join(pd.Series(big).dt.strftime('%Y-%m-%d'))}")

    (OUT / "tables.md").write_text("\n".join(TXT) + "\n")
    figures(spread, pf, st)

def figures(spread, pf, st):
    d = spread[(spread["sort"] == "dur_bm") & (spread.win == "d0")]
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for a, z, lab in [(ax[0], "core_z", "Core"), (ax[1], "head_z", "Headline")]:
        a.scatter(d[z], d.vw * 1e4, s=14, alpha=.6, color="#2b6cb0")
        b = np.polyfit(d[z], d.vw * 1e4, 1); xs = np.linspace(d[z].min(), d[z].max(), 10)
        a.plot(xs, np.polyval(b, xs), color="#c05621", lw=2, label=f"slope {b[0]:.1f} bp/SD")
        a.axhline(0, color="grey", lw=.5); a.axvline(0, color="grey", lw=.5)
        a.set_xlabel(f"{lab} CPI surprise (SD)"); a.set_ylabel("Long-minus-short duration, day 0 (bp)"); a.legend(frameon=False)
    fig.suptitle("Day-0 duration spread (low minus high B/M, VW, market-adjusted) vs CPI surprise")
    fig.tight_layout(); fig.savefig(OUT / "fig1_spread_scatter.png", dpi=150); plt.show()

    fig, ax = plt.subplots(figsize=(8, 4))
    for so, z, ls in [("dur_val", "core_z", "-"), ("dur_val", "head_z", "--"), ("dur_bm", "core_z", "-"), ("dur_bm", "head_z", "--")]:
        bs = [reg("vw", z, spread[(spread["sort"] == so) & (spread.win == f"day{k}")]) for k in range(-5, 6)]
        ax.plot(range(-5, 6), np.cumsum([b[0] for b in bs]), ls, marker="o", ms=3, label=f"{so}, {z.split('_')[0]}")
    ax.axhline(0, color="grey", lw=.5); ax.axvline(-.5, color="grey", lw=.5, ls=":")
    ax.set_xlabel("Trading day relative to CPI release"); ax.set_ylabel("Cumulative bp per 1 SD surprise")
    ax.set_title("Cumulative response of long-minus-short duration spread (VW) to CPI surprise")
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(OUT / "fig3_event_time.png", dpi=150); plt.show()

    p = pf[(pf.win == "d0")].merge(st[["cpi_date", "core_z"]].drop_duplicates(), on="cpi_date")
    fig, ax = plt.subplots(figsize=(8, 4))
    for i, s in enumerate(SORTS):
        bs = [reg("vw", "core_z", p[(p["sort"] == s) & (p.q == q)]) for q in range(1, 6)]
        ax.errorbar(np.arange(1, 6) + (i - 1.5) * .12, [b[0] for b in bs], yerr=[1.96 * b[1] for b in bs], fmt="o-", capsize=3, label=s)
    ax.axhline(0, color="grey", lw=.5); ax.set_xticks(range(1, 6)); ax.set_xlabel("Quintile (5 = long duration / big / high leverage)")
    ax.set_ylabel("bp per 1 SD core surprise"); ax.set_title("Day-0 market-adjusted VW quintile response to core CPI surprise (95% CI)")
    ax.legend(frameon=False, ncol=4); fig.tight_layout(); fig.savefig(OUT / "fig2_quintile_betas.png", dpi=150); plt.show()

# %%
main()
