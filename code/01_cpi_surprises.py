# %% [markdown]
# # Step 1: CPI surprises
#
# Build core and headline CPI MoM surprises from the Bloomberg economic-release export.
#
# Surprise = actual - survey median (pp). Standardized by the full-sample std dev of the
# surprise (no demeaning, so zero stays zero). Output: data/pilot/cpi_surprises.csv
# Run with the repo's .venv (Python 3.11; the base anaconda Python 3.14 + pandas 2.2.3 segfaults
# in pd.to_datetime).

# %%
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path.cwd()
while not (ROOT / ".git").exists():  # works from code/, notebooks/ or the repo root
    ROOT = ROOT.parent
XLSX = ROOT / "data/raw/Bloomberg Economic Releases.xlsx"
OUT = ROOT / "data/pilot/cpi_surprises.csv"
OUT.parent.mkdir(parents=True, exist_ok=True)
TICKERS = {"CPI CHNG Index": "head", "CPUPXCHG Index": "core"}

def main():
    sheets = pd.read_excel(XLSX, sheet_name=None, header=None)
    d = pd.concat(sheets.values(), ignore_index=True)
    yoy = d[d[11].astype(str) == "CPI YOY Index"][[2, 7, 8]]
    yoy.columns = ["date", "yoy_actual", "yoy_prior"]  # prior = last published YoY, known before release
    yoy["date"] = pd.to_datetime(yoy["date"].astype(str), format="mixed").dt.normalize()
    yoy = yoy.drop_duplicates("date").astype({"yoy_actual": float, "yoy_prior": float}).round(2)
    d = d[d[11].astype(str).isin(TICKERS)][[2, 3, 4, 5, 6, 7, 11]]
    d.columns = ["date", "time", "event", "period", "survey", "actual", "ticker"]
    d["date"] = pd.to_datetime(d["date"].astype(str), format="mixed").dt.normalize()
    for c in ["survey", "actual"]:
        d[c] = pd.to_numeric(d[c], errors="coerce").round(2)
    d["kind"] = d["ticker"].map(TICKERS)
    d = d.dropna(subset=["survey", "actual"]).drop_duplicates(["date", "kind"])
    w = d.pivot(index="date", columns="kind", values=["survey", "actual"])
    w.columns = [f"{k}_{v}" for v, k in w.columns]
    w = w.reset_index().sort_values("date")
    for k in ["head", "core"]:
        w[f"{k}_surp"] = (w[f"{k}_actual"] - w[f"{k}_survey"]).round(2)
        w[f"{k}_z"] = w[f"{k}_surp"] / w[f"{k}_surp"].std()
        w[f"{k}_grp"] = np.select([w[f"{k}_surp"] >= 0.05, w[f"{k}_surp"] <= -0.05], ["hot", "cool"], "zero")  # tolerance: some 2026 surveys have 2 decimals
    w = w.merge(yoy, on="date", how="left")
    w.to_csv(OUT, index=False)
    print(w[["head_surp", "core_surp", "head_z", "core_z"]].describe().round(3).to_string())
    print(len(w), w.date.min().date(), w.date.max().date())
    for k in ["head", "core"]:
        print(k, w[f"{k}_grp"].value_counts().to_dict(), "sd(pp)=", round(w[f"{k}_surp"].std(), 3))
    print("corr head/core surprise:", round(w[["head_surp", "core_surp"]].corr().iloc[0, 1], 3))

# %%
main()
