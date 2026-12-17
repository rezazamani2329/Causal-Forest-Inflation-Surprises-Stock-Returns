# %% [markdown]
# # Step 2: Stock panel
#
# **Part A** pulls CRSP daily returns around each CPI release from WRDS.
# **Part B** builds the firm × release panel used by every later step.
#
# ## Part A: CRSP daily returns
#
# Pull CRSP daily returns (CIZ, crsp.dsf_v2) around CPI release dates, 2010-2025.
#
# Universe = CRSP common stocks on NYSE/AMEX/NASDAQ, the CIZ equivalent of shrcd 10/11 and
# exchcd 1/2/3: sharetype NS, securitytype EQTY, securitysubtype COM, usincflg Y,
# issuertype ACOR/CORP, primaryexch N/A/Q, conditionaltype RW, tradingstatusflg A.
# Only trading days t-5 ... t+5 around each release are pulled.
# Market return = value-weighted mean of the universe (weights = previous-day cap).
# Output: data/pilot/crsp_event_days.parquet, data/pilot/mkt_event_days.csv, data/pilot/event_calendar.csv

# %%
from pathlib import Path
import pandas as pd, numpy as np, wrds

ROOT = Path.cwd()
while not (ROOT / ".git").exists():  # works from code/, notebooks/ or the repo root
    ROOT = ROOT.parent
OUT = ROOT / "data/pilot"
K = 5

def pull_crsp():
    if (OUT / "crsp_event_days.parquet").exists():
        print("CRSP event days already pulled:", OUT / "crsp_event_days.parquet"); return
    cpi = pd.read_csv(OUT / "cpi_surprises.csv", parse_dates=["date"])
    cpi = cpi[(cpi.date >= "2010-01-01") & (cpi.date <= "2025-12-31")]
    db = wrds.Connection(wrds_username="rezazamani2329")
    cal = db.raw_sql("select distinct dlycaldt from crsp.dsf_v2 where permno=14593 "
                     "and dlycaldt between '2009-12-01' and '2025-12-31' order by 1", date_cols=["dlycaldt"])
    cal = pd.DatetimeIndex(cal.dlycaldt)
    ev = []
    for d in cpi.date:
        i = cal.searchsorted(d)  # day 0 = release day (8:30 ET, before the open)
        if cal[i] != d:  # e.g. Good Friday releases: day 0 = next trading day
            print(f"release {d.date()} not a trading day -> day 0 = {cal[i].date()}")
        for k in range(-K, K + 1):
            if 0 <= i + k < len(cal):
                ev.append((d, k, cal[i + k]))
    ev = pd.DataFrame(ev, columns=["cpi_date", "rel_day", "date"])
    ev.to_csv(OUT / "event_calendar.csv", index=False)
    days = sorted(ev.date.dt.strftime("%Y-%m-%d").unique())
    print(len(cpi), "releases,", len(days), "trading days to pull")
    parts = []
    for j in range(0, len(days), 150):
        dl = "','".join(days[j:j + 150])
        q = f"""select permno, dlycaldt as date, dlyret as ret, dlyprevcap as prevcap
                from crsp.dsf_v2
                where dlycaldt in ('{dl}')
                  and sharetype='NS' and securitytype='EQTY' and securitysubtype='COM'
                  and usincflg='Y' and issuertype in ('ACOR','CORP')
                  and primaryexch in ('N','A','Q') and conditionaltype='RW' and tradingstatusflg='A'"""
        parts.append(db.raw_sql(q, date_cols=["date"]))
        print(j, len(parts[-1]))
    db.close()
    r = pd.concat(parts, ignore_index=True).dropna(subset=["ret"])
    r["permno"] = r.permno.astype("int32")
    r.to_parquet(OUT / "crsp_event_days.parquet", index=False)
    w = r.dropna(subset=["prevcap"])
    mkt = w.groupby("date")[["ret", "prevcap"]].apply(lambda g: np.average(g.ret, weights=g.prevcap)).rename("mkt_vw")
    mkt = pd.concat([mkt, r.groupby("date").ret.mean().rename("mkt_ew"), r.groupby("date").size().rename("n")], axis=1)
    mkt.to_csv(OUT / "mkt_event_days.csv")
    print(len(r), "stock-days;", mkt.n.describe().round(0).to_dict())

# %%
pull_crsp()

# %% [markdown]
# ## Part B: firm × CPI-release panel for the causal forest
#
# One row = one stock on one CPI release date (2010–2025). Columns:
# - **Outcomes** (market-adjusted, and beta-adjusted for robustness): day 0, days 0..+1,
#   placebo windows (day −5 as a pseudo-event, days −5..−1), drift days +2..+5.
# - **Treatment**: standardized core and headline CPI MoM surprise (actual − Bloomberg median).
# - **Moderators**: the 46 CPZ characteristics (rank-normalized, known at the end of the month
#   before the release) and 9 macro-state variables known before the release.
# - **Extra (not forest inputs)**: raw characteristics for the best linear projection, FF12
#   industry, ticker / name, S&P 500 membership, prior-day market cap for value weights.
#
# Inputs: `data/pilot/*` (steps 1–2), CPZ panels and macro files in
# `data/cpz`, and small WRDS pulls (VIX, security
# names / SIC, S&P 500 membership). Output: `data/forest/panel.parquet` (git-ignored).

# %%
from pathlib import Path
import numpy as np, pandas as pd

DP, DF = ROOT / "data/pilot", ROOT / "data/forest"
DF.mkdir(exist_ok=True, parents=True)
SRC = ROOT / "data/cpz"

CHARS = ["r2_1", "r12_2", "r12_7", "r36_13", "ST_REV", "LT_Rev",
         "Investment", "NOA", "DPI2A", "NI",
         "PROF", "ATO", "CTO", "FC2Y", "OP", "PM", "RNA", "ROA", "ROE", "SGA2S", "D2A",
         "AC", "OA", "OL", "PCM",
         "A2ME", "BEME", "C", "CF", "CF2P", "D2P", "E2P", "Q", "S2P", "Lev",
         "AT", "Beta", "IdioVol", "LME", "LTurnover", "MktBeta", "Rel2High", "Resid_Var", "Spread", "SUV", "Variance"]
MACRO = ["infl_yoy", "hi_infl", "tight", "fedfunds", "vix", "recession", "tms", "dfy", "dp"]
WINDOWS = {"d0": (0, 0), "d01": (0, 1), "pre": (-5, -1), "post": (2, 5), "plc0": (-5, -5), "plc01": (-5, -4)}
assert len(CHARS) == 46

# %% [markdown]
# ## 2B.1 Small WRDS pulls (cached): daily VIX, security names / SIC, S&P 500 membership

# %%
def wrds_pulls():
    f = DF / "wrds_small.npz"
    if (DF / "vix.parquet").exists():
        return
    import wrds
    db = wrds.Connection(wrds_username="rezazamani2329")
    vix = db.raw_sql("select date, vix from cboe.cboe where date between '2009-12-01' and '2025-12-31'", date_cols=["date"])
    names = db.raw_sql("""select permno, secinfostartdt, secinfoenddt, ticker, issuernm, siccd
                          from crsp.stksecurityinfohist where secinfoenddt >= '2009-12-01'""",
                       date_cols=["secinfostartdt", "secinfoenddt"])
    sp = db.raw_sql("select permno, mbrstartdt, mbrenddt from crsp.dsp500list_v2 where indno=1000500",
                    date_cols=["mbrstartdt", "mbrenddt"])
    db.close()
    vix.to_parquet(DF / "vix.parquet"); names.to_parquet(DF / "names.parquet"); sp.to_parquet(DF / "sp500.parquet")

wrds_pulls()

# %% [markdown]
# ## 2B.2 Release-level data: surprises and the macro state
# Monthly macro series use month m−1 for a release in month m. Inflation is the last published
# YoY CPI (Bloomberg "prior"), so it is known before the release. VIX is the close of the
# trading day before day 0.

# %%
cpi = pd.read_csv(DP / "cpi_surprises.csv", parse_dates=["date"]).rename(columns={"date": "cpi_date"})
ev = pd.read_csv(DP / "event_calendar.csv", parse_dates=["cpi_date", "date"])
cpi = cpi[cpi.cpi_date.isin(ev.cpi_date)].copy()

mr = pd.read_parquet(SRC / "3_macro/macro_raw.parquet")[["FEDFUNDS", "tms", "dfy", "dp"]]
mr.index = mr.index.astype(str)
rec = pd.read_csv(SRC / "6_external/usrec_fred.csv", parse_dates=["observation_date"])
rec["ym"] = rec.observation_date.dt.strftime("%Y-%m")
cpi["ym"] = cpi.cpi_date.dt.strftime("%Y-%m")
cpi["ym_prev"] = (cpi.cpi_date.dt.to_period("M") - 1).astype(str)
cpi["ym_prev7"] = (cpi.cpi_date.dt.to_period("M") - 7).astype(str)
cpi["fedfunds"] = cpi.ym_prev.map(mr.FEDFUNDS)
cpi["tight"] = (cpi.fedfunds - cpi.ym_prev7.map(mr.FEDFUNDS) > 0).astype(int)
for c in ["tms", "dfy", "dp"]:
    cpi[c] = cpi.ym_prev.map(mr[c])
# The local FRED USREC file ends in 2016-12; after that the only NBER recession is
# peak 2020-02 / trough 2020-04, i.e. USREC = 1 in 2020-03 and 2020-04.
usrec = rec.set_index("ym").USREC.to_dict()
usrec.update({str(m): int(str(m) in ("2020-03", "2020-04")) for m in pd.period_range("2017-01", "2025-12", freq="M")})
cpi["recession"] = cpi.ym_prev.map(usrec)
cpi["infl_yoy"] = cpi.yoy_prior
cpi["hi_infl"] = (cpi.infl_yoy > 3).astype(int)
day0 = ev[ev.rel_day == 0][["cpi_date", "date"]].rename(columns={"date": "day0"})
dm1 = ev[ev.rel_day == -1][["cpi_date", "date"]].rename(columns={"date": "dm1"})
vix = pd.read_parquet(DF / "vix.parquet")
cpi = cpi.merge(day0, on="cpi_date").merge(dm1, on="cpi_date").merge(vix.rename(columns={"date": "dm1"}), on="dm1", how="left")
print(cpi[MACRO].describe().T.round(2))
print("missing macro:", cpi[MACRO].isna().sum().to_dict())

# %% [markdown]
# ## 2B.3 Stock returns: market-adjusted and beta-adjusted window returns
# Market-adjusted = r − r_mkt (VW CRSP). Beta-adjusted = r − β·r_mkt with β = CPZ raw `MktBeta`
# (estimated with data up to the prior month-end). Window returns are sums of daily returns and
# require every day of the window.

# %%
r = pd.read_parquet(DP / "crsp_event_days.parquet")
mkt = pd.read_csv(DP / "mkt_event_days.csv", parse_dates=["date"])
r = r.merge(mkt[["date", "mkt_vw"]], on="date").merge(ev, on="date")
r = r[r.cpi_date.isin(cpi.cpi_date)]
r["ym"] = r.cpi_date.dt.strftime("%Y-%m")

raw = pd.read_parquet(SRC / "2_panels/panel_raw.parquet",
                      columns=["ym", "permno", "LME", "BEME", "Lev", "D2P", "MktBeta", "IdioVol", "PCM"])
raw["ym"] = raw.ym.astype(str)
raw = raw[raw.ym >= "2010-01"].rename(columns={c: c + "_raw" for c in ["LME", "BEME", "Lev", "D2P", "MktBeta", "IdioVol", "PCM"]})
r = r.merge(raw[["ym", "permno", "MktBeta_raw"]], on=["ym", "permno"], how="left")
r["xret"] = r.ret - r.mkt_vw
r["bret"] = r.ret - r.MktBeta_raw.clip(-1, 4) * r.mkt_vw

parts = []
for name, (a, b) in WINDOWS.items():
    s = r[(r.rel_day >= a) & (r.rel_day <= b)]
    g = s.groupby(["permno", "cpi_date"]).agg(x=("xret", "sum"), b=("bret", "sum"), raw=("ret", "sum"), n=("xret", "size"))
    g.loc[g.n < b - a + 1, ["x", "b", "raw"]] = np.nan
    parts.append(g[["x", "b", "raw"]].add_suffix("_" + name))
y = pd.concat(parts, axis=1).reset_index()
w = r[r.rel_day == 0][["permno", "cpi_date", "prevcap"]]
y = y.merge(w, on=["permno", "cpi_date"])  # stock must trade on day 0
print("stock-releases with a day-0 return:", len(y))

# %% [markdown]
# ## 2B.4 Characteristics (CPZ universe, row ym = release month = values at end of ym−1)

# %%
ch = pd.read_parquet(SRC / "2_panels/panel_ranked.parquet", columns=["ym", "permno"] + CHARS)
ch["ym"] = ch.ym.astype(str)
ch = ch[ch.ym >= "2010-01"]
y["ym"] = y.cpi_date.dt.strftime("%Y-%m")
n_crsp = len(y)
p = y.merge(ch, on=["ym", "permno"]).merge(raw, on=["ym", "permno"], how="left")
p = p.merge(cpi[["cpi_date", "core_z", "head_z", "core_surp", "head_surp", "core_grp", "head_grp"] + MACRO], on="cpi_date")
p["year"] = p.cpi_date.dt.year

# %% [markdown]
# ## 2B.5 Names, FF12 industry, S&P 500 membership

# %%
def ff12(sic):
    s = sic
    if np.isnan(s): return "Other"
    R = lambda *rg: any(a <= s <= b for a, b in rg)
    if R((100, 999), (2000, 2399), (2700, 2749), (2770, 2799), (3100, 3199), (3940, 3989)): return "NoDur"
    if R((2500, 2519), (2590, 2599), (3630, 3659), (3710, 3711), (3714, 3714), (3716, 3716), (3750, 3751), (3792, 3792), (3900, 3939), (3990, 3999)): return "Durbl"
    if R((2520, 2589), (2600, 2699), (2750, 2769), (3000, 3099), (3200, 3569), (3580, 3629), (3700, 3709), (3712, 3713), (3715, 3715), (3717, 3749), (3752, 3791), (3793, 3799), (3830, 3839), (3860, 3899)): return "Manuf"
    if R((1200, 1399), (2900, 2999)): return "Enrgy"
    if R((2800, 2829), (2840, 2899)): return "Chems"
    if R((3570, 3579), (3660, 3692), (3694, 3699), (3810, 3829), (7370, 7379)): return "BusEq"
    if R((4800, 4899)): return "Telcm"
    if R((4900, 4949)): return "Utils"
    if R((5000, 5999), (7200, 7299), (7600, 7699)): return "Shops"
    if R((2830, 2839), (3693, 3693), (3840, 3859), (8000, 8099)): return "Hlth"
    if R((6000, 6999)): return "Money"
    return "Other"

nm = pd.read_parquet(DF / "names.parquet")
k = p[["permno", "cpi_date"]].drop_duplicates().merge(nm, on="permno")
k = k[(k.cpi_date >= k.secinfostartdt) & (k.cpi_date <= k.secinfoenddt)].drop_duplicates(["permno", "cpi_date"])
p = p.merge(k[["permno", "cpi_date", "ticker", "issuernm", "siccd"]], on=["permno", "cpi_date"], how="left")
p["siccd"] = pd.to_numeric(p.siccd, errors="coerce")
sics = p.siccd.dropna().unique()
p["ff12"] = p.siccd.map({s: ff12(s) for s in sics}).fillna("Other")
sp = pd.read_parquet(DF / "sp500.parquet")
k = p[["permno", "cpi_date"]].merge(sp, on="permno")
k = k[(k.cpi_date >= k.mbrstartdt) & (k.cpi_date <= k.mbrenddt)].drop_duplicates(["permno", "cpi_date"])
p["sp500"] = p.set_index(["permno", "cpi_date"]).index.isin(k.set_index(["permno", "cpi_date"]).index).astype(int)

# %% [markdown]
# ## 2B.6 Sample construction (Table 1) and save

# %%
def counts(d, lab, grp="core_grp"):
    g = d.drop_duplicates("cpi_date")[grp].value_counts()
    return dict(stage=lab, obs=len(d), stocks=d.permno.nunique(), dates=d.cpi_date.nunique(),
                hot=g.get("hot", 0), zero=g.get("zero", 0), cool=g.get("cool", 0))

allrel = pd.read_csv(DP / "cpi_surprises.csv")
t1 = [dict(stage="All CPI releases with Bloomberg consensus, 2010-01 to 2026-07", obs=np.nan, stocks=np.nan,
           dates=len(allrel), **allrel.core_grp.value_counts().reindex(["hot", "zero", "cool"]).to_dict()),
      dict(stage="Releases inside the CRSP sample (2010-2025)", obs=np.nan, stocks=np.nan, dates=len(cpi),
           **cpi.core_grp.value_counts().reindex(["hot", "zero", "cool"]).to_dict()),
      counts(y.merge(cpi[["cpi_date", "core_grp"]], on="cpi_date"), "CRSP common stocks (NYSE/AMEX/NASDAQ) trading on day 0"),
      counts(p, "With all 46 CPZ characteristics (CPZ universe)")]
p = p.dropna(subset=MACRO + ["x_d0"])
t1.append(counts(p, "With macro state and a day-0 return (main sample)"))
t1.append(counts(p[p.x_d01.notna()], "With a day 0 to +1 return"))
t1 = pd.DataFrame(t1)
t1.to_csv(ROOT / "results/forest/table1_sample.csv", index=False)
print(t1.to_string())
p.to_parquet(DF / "panel.parquet", index=False)
print(p.shape, "FF12:", p.ff12.value_counts().to_dict(), "S&P 500 share:", round(p.sp500.mean(), 3))
