"""Build paper/paper3_tables_summary.pdf: the main result tables in readable form.
Reads results/forest/*.csv (steps 4-8), writes HTML and prints it to PDF with headless Chrome."""
from pathlib import Path
import subprocess, tempfile
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]; R = ROOT / "results/forest"
OUT = ROOT / "paper/paper3_tables_summary.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
rd = lambda f: pd.read_csv(R / f)
SP = {"core_d0": "Core, day 0", "core_d01": "Core, days 0 to +1", "head_d0": "Headline, day 0", "head_d01": "Headline, days 0 to +1"}
ZY = {"core_d0": ("core_z", "x_d0"), "core_d01": ("core_z", "x_d01"), "head_d0": ("head_z", "x_d0"), "head_d01": ("head_z", "x_d01")}
H = []
VN = dict(fedfunds="Fed funds rate", infl_yoy="Inflation (YoY)", tms="Term spread", dp="Market dividend yield", vix="VIX", Beta="CAPM beta", dfy="Default spread", LME="Size",
          LTurnover="Turnover", r12_2="Momentum (12-2)", Variance="Return variance", Spread="Bid-ask spread", hi_infl="High-inflation flag")
N49 = dict(Agric="Agriculture", Food="Food products", Soda="Candy and soda", Beer="Beer and liquor", Smoke="Tobacco", Toys="Recreation", Fun="Entertainment", Books="Printing and publishing",
           Hshld="Consumer goods", Clths="Apparel", Hlth="Healthcare services", MedEq="Medical equipment", Drugs="Pharmaceuticals", Chems="Chemicals", Rubbr="Rubber and plastics", Txtls="Textiles",
           BldMt="Construction materials", Cnstr="Construction", Steel="Steel works", FabPr="Fabricated products", Mach="Machinery", ElcEq="Electrical equipment", Autos="Automobiles and trucks",
           Aero="Aircraft", Ships="Shipbuilding, railroad equip.", Guns="Defense", Gold="Precious metals", Mines="Mining (non-metallic, metal)", Coal="Coal", Oil="Petroleum and natural gas", Util="Utilities",
           Telcm="Communication", PerSv="Personal services", BusSv="Business services", Hardw="Computers (hardware)", Softw="Computer software", Chips="Electronic equipment", LabEq="Measuring and control equip.",
           Paper="Business supplies", Boxes="Shipping containers", Trans="Transportation", Whlsl="Wholesale", Rtail="Retail", Meals="Restaurants, hotels", Banks="Banking", Insur="Insurance",
           RlEst="Real estate", Fin="Trading (asset managers, brokers)", Other="Almost nothing (other)")

def st(p): return "***" if p < .01 else "**" if p < .05 else "*" if p < .1 else ""
def cell(b, se, d=1): return f"{b:.{d}f}{st(2 * norm.sf(abs(b / se)))} <span>({se:.{d}f})</span>"
def add(title, df, note="", brk=False):
    two = df.columns[1] in ("Industry", "Specification", "Ranking")
    H.append(f"<section class='{'brk ' if brk else ''}{'two' if two else ''}'><h2>{title}</h2>{df.to_html(index=False, escape=False, border=0)}<p>{note}</p></section>")

# 1 average effects
t3, cs = rd("table3_average.csv"), rd("cf_summary.csv").set_index("spec")
def a3(s, panel, col, v="coef", se="se"):
    z, y = ZY[s]; r = t3[(t3.z == z) & (t3.y == y) & (t3.panel == panel) & (t3.col == col)].iloc[0]; return cell(r[v], r[se])
rows = [("Linear, no controls", lambda s: a3(s, "A", 1)), ("Linear, year fixed effects", lambda s: a3(s, "A", 2)),
        ("Linear, + characteristics and macro", lambda s: a3(s, "A", 3)), ("Causal forest", lambda s: cell(cs.ate[s], cs.ate_se[s])),
        ("Causal forest, beta-adjusted returns", lambda s: cell(cs.ate[s + "_beta"], cs.ate_se[s + "_beta"]) if s + "_beta" in cs.index else "not run"),
        ("Placebo: day -5 (or -5 to -4), no controls", lambda s: a3(s, "C", 1)),
        ("Hot vs near-zero surprise (bp)", lambda s: a3(s, "B", 1, "hot", "hot_se")), ("Cool vs near-zero surprise (bp)", lambda s: a3(s, "B", 1, "cool", "cool_se"))]
add("1. Average effect of a CPI surprise on the market-adjusted return", pd.DataFrame([{"": l, **{SP[s]: f(s) for s in SP}} for l, f in rows]),
    "The average stock falls about 11 to 15 bp on day 0 in the forest, but the effect is not significant once returns are beta-adjusted.")

# 2 joint tests
t5 = rd("table5_joint.csv"); rows = []
for s, (z, y) in ZY.items():
    r = t5[(t5.z == z) & (t5.y == y)].iloc[0]
    rows.append({"": SP[s], "Wald statistic": f"{r.wald:.1f}", "Textbook p-value": "&lt;0.001" if r.p_chi2 < .001 else f"{r.p_chi2:.3f}",
                 "95th pct. under permutation": f"{r.perm_q95:.1f}", "Permutation p-value": f"{r.p_perm:.3f}", "Draws": int(r.B)})
add("2. Do 53 firm and macro traits jointly change the response? (linear model)", pd.DataFrame(rows),
    "Read the permutation p-value. The textbook test rejects far too often with only 190 releases. The four tests are not corrected for multiple testing.")

# 3 calibration
rows = [{"": n, "Mean prediction": cell(cs.cal_mean[s], cs.cal_mean_se[s], 2), "Differential prediction": cell(cs.cal_diff[s], cs.cal_diff_se[s], 2),
         "SD of predicted effects (bp)": f"{cs.tau_sd[s]:.1f}"} for s, n in {**SP, "core_d0_beta": "Core, day 0, beta-adjusted", "head_d0_beta": "Headline, day 0, beta-adjusted"}.items()]
add("3. Forest calibration (full sample, out-of-bag)", pd.DataFrame(rows), "A differential coefficient near 1 means the predicted differences are well scaled; 0 means no signal. Stars test against 0 (two-sided).")

# 4 variable importance
vi = rd("cf_variable_importance.csv")
d = {"Rank": range(1, 11)}
for s in SP:
    v = vi[(vi.spec == s) & (vi["rank"] <= 10)].sort_values("rank"); d[SP[s]] = [f"{VN.get(a, a)} <span>({b:.3f})</span>" for a, b in zip(v["var"], v.importance)]
add("4. Forest variable importance, top 10", pd.DataFrame(d), "Importance shows where the forest splits, not the direction or significance of an effect.", True)

# 5 AUTOC
t10 = rd("heldout_table10.csv"); rows = []
for k, n in {"forest": "Causal forest", "linear": "Linear model", "lasso": "Lasso", "beta": "Market beta", "duration": "Duration (low B/M)", "random": "Random",
             "forest-linear": "Forest minus linear", "forest-beta": "Forest minus beta", "forest-duration": "Forest minus duration"}.items():
    row = {"Ranking rule": n}
    for s in SP:
        r = t10[(t10.spec == s) & (t10.rule == k)].iloc[0]; row[SP[s]] = f"{r['median']:.1f} <span>({r.median_se:.1f}) {int(r.positive)}/{int(r.P)}, {int(r.signif_pos)} sig.</span>"
    rows.append(row)
add("5. Held-out AUTOC: which rule finds the stocks that lose most?", pd.DataFrame(rows),
    "Median over random year splits (median SE), then splits with a positive value and splits significantly positive at 5%. Higher is better. Core day 0 has 5 splits, the others 2.")

# 6 GATES
g = rd("heldout_table7A.csv"); rows = []
for s in SP:
    for reg, n in [("all", "all releases"), ("high", "high inflation"), ("low", "low inflation")]:
        x = g[(g.spec == s) & (g.regime == reg)].set_index("q")
        rows.append({"": f"{SP[s]}, {n}", **{f"Q{q}": cell(x.eff[q], x.se[q]) for q in range(1, 6)}, "Q5 - Q1 within day": cell(x.eff[51], x.se[51])})
add("6. Held-out group effects by predicted exposure (Q5 = most exposed)", pd.DataFrame(rows),
    "Model-based (doubly robust) scores, median over year splits. Q1 to Q5 pool releases, so they also reflect timing. The last column compares stocks on the same day and is therefore not Q5 minus Q1 of the row. Table 7 tests the same idea with realized portfolio returns, which is the stricter test.", True)

# 7 long-short
c = rd("table7C_regime_beta.csv"); c = c[c.weight == "vw"]; rows = []
for s in SP:
    for rule, adj, n in [("forest", "market-adjusted", "Forest"), ("beta", "market-adjusted", "Market beta"), ("forest", "beta-adjusted", "Forest, beta-adjusted returns"),
                         ("forest within beta", "beta-adjusted", "Forest within beta groups, beta-adjusted returns")]:
        r = c[(c.spec == s) & (c.rule == rule) & (c.returns == adj)].iloc[0]
        rows.append({"Specification": SP[s], "Ranking": n, **{l: cell(r[v], r[v] / r[v + "_t"]) for l, v in [("High inflation", "high"), ("Low inflation", "low"), ("Difference", "gap")]}})
add("7. Long least exposed, short most exposed: forest vs beta", pd.DataFrame(rows),
    "Slope of the realized value-weighted portfolio return on the surprise; positive means the ranking works. High inflation = last published YoY CPI above 3% (45 of 190 releases).", True)

# 8-9 industries
N12 = dict(NoDur="Consumer nondurables", Durbl="Consumer durables", Manuf="Manufacturing", Enrgy="Energy", Chems="Chemicals", BusEq="Business equipment (tech)", Telcm="Telecom",
           Utils="Utilities", Shops="Wholesale and retail", Hlth="Healthcare", Money="Finance", Other="Other")
def ind(lab):
    k = {s: rd(f"industry_{lab}_{y}_{z}.csv").set_index("industry") for s, (z, y) in ZY.items()}; m = k["core_d0"]; rows = []
    for i in m.sort_values("rank").index:
        rows.append({"Rank": int(m["rank"][i]), "Industry": (N12 if lab == "ff12" else N49)[i], "Firms": f"{m.firms[i]:.0f}", "Core, day 0": cell(m.slope[i], m.se[i]),
                     "95% interval": f"[{m.lo95[i]:.0f}, {m.hi95[i]:.0f}]", "Holm p": f"{m.slope_holm[i]:.2f}", "Core, day 0, high infl.": cell(m.high[i], m.high_se[i]),
                     "Core, days 0 to +1": cell(k["core_d01"].slope[i], k["core_d01"].se[i]), "Headline, day 0": cell(k["head_d0"].slope[i], k["head_d0"].se[i]), "Headline rank": int(k["head_d0"]["rank"][i])})
    return pd.DataFrame(rows)
nt = "Rank 1 = most hurt by a hot surprise, relative to the market. Value-weighted, all CRSP common stocks. Firms = average per release. Stars ignore multiple testing; Holm p corrects for it (core, day 0)."
add("8. Industry ranking, Fama-French 12", ind("ff12"), nt, True)
ho = rd("industry_heldout.csv"); rows = []
for lab in ["ff12", "ff49"]:
    for s, (z, y) in ZY.items():
        for reg, n in [("all", "all releases"), ("high", "high inflation")]:
            f = lambda yy: ho[(ho.scheme == lab) & (ho.surprise == z) & (ho.outcome == yy) & (ho.regime == reg)].iloc[0]
            a, b = f(y), f(y.replace("x_", "b_")); rows.append({"Industries": lab.upper(), "Specification": f"{SP[s]}, {n}", "Spread slope (bp)": f"{a.spread_slope:.1f}", "Rank correlation": f"{a.rank_corr:.2f}",
                         "Permutation p": f"{a.p_perm:.3f}", "Permutation p, beta-adjusted": f"{b.p_perm:.3f}"})
add("9. Does the industry ranking hold in held-out years?", pd.DataFrame(rows), "Industries are ranked in training years; the spread is long the least and short the most exposed quarter in held-out years. Positive slope and small p = the ranking holds. p-values are not corrected for the number of tests.")
add("10. Industry ranking, Fama-French 49", ind("ff49"), nt + " Industries with fewer than 10 firms are unreliable.", True)

css = """@page{size:A4 landscape;margin:12mm}body,table{font:10.5px Helvetica,Arial;color:#111}h1{font-size:18px;margin:0 0 4px}h2{font-size:13px;margin:14px 0 5px}
table{border-collapse:collapse;border-top:1.5px solid #111;border-bottom:1.5px solid #111}th{border-bottom:1px solid #111;text-align:right;padding:3px 9px;vertical-align:bottom}
td{text-align:right;padding:2.5px 9px;white-space:nowrap}td:first-child,th:first-child,.two td:nth-child(2),.two th:nth-child(2){text-align:left}
tr{break-inside:avoid}span{color:#666}p{color:#444;max-width:900px;margin:5px 0}.brk{break-before:page}thead{display:table-header-group}"""
html = f"<!doctype html><html><head><meta charset=utf-8><title>Paper 3 result tables</title><style>{css}</style></head><body><h1>Who pays for inflation news? Main result tables</h1><p>Units: bp per one-standard-deviation CPI surprise unless noted. Positive surprise = hotter than expected. Standard errors in parentheses, clustered by release date. * 10%, ** 5%, *** 1%. Sample: 329,414 stock-releases, 190 CPI releases, 2010-2025.</p>{''.join(H)}</body></html>"
with tempfile.TemporaryDirectory() as t:
    f = Path(t) / "t.html"; f.write_text(html)
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={t}/prof", f"--print-to-pdf={OUT}", f.as_uri()], check=True, capture_output=True, timeout=120)
print(OUT, OUT.stat().st_size)
