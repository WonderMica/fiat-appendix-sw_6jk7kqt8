#!/usr/bin/env python3
"""probe-sw_6jk7kqt8.py — reproducible model for AIBTC campaign sw_6jk7kqt8
"Estimate Cost of Post-1971 Fiat System in Current USD" (WonderMica).

Method (distinct slice): two ledgers. Ledger 1 (headline) counts only real
resource / output losses, 1972-2025, restated in November-2026 USD, undiscounted:
 A boom-bust output gap (world real GDP vs 1971-2019 log trend, negative gaps
   only, 2020-21 pandemic years excluded) x attribution alpha;
 B inflation deadweight (Bailey money-demand triangle) computed country-by-
   country from World Bank CPI panel, inflation capped at 50%/yr;
 C malinvestment / excess intermediation: private credit above its 1971
   GDP share x Philippon unit cost x waste/rent share;
 D payment/FX friction: remittance cost above the 3% SDG target (avoidable
   share only) + FX conversion spread on a share of world exports;
 E crisis fiscal excess burden: Laeven-Valencia episode count x median fiscal
   cost x average crisis-economy size x marginal excess burden of taxation
   x alpha. Only the tax-distortion wedge is counted, not the bailout transfer.
Ledger 2 (memo, NOT added): inflation-tax transfer on broad money (country
panel), purchasing-power erosion, debt/money stocks.

Data: World Bank WDI API + FRED CPIAUCNS CSV, fetched live, stdlib only.
Run: python3 probe-sw_6jk7kqt8.py
"""
import csv, io, json, math, statistics, subprocess, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (fiat-cost research)"}
WB = "https://api.worldbank.org/v2/country/{c}/indicator/{s}?format=json&per_page=20000&date=1971:2025"

def fetch_text(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.read().decode("utf-8")
    except Exception:
        return subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "120", url],
                              capture_output=True, text=True, check=True).stdout

def fetch_json(url):
    return json.loads(fetch_text(url))

def wb_world(series):
    d = fetch_json(WB.format(c="WLD", s=series))[1]
    return {int(r["date"]): r["value"] for r in d if r["value"] is not None}

def wb_panel(series, real_countries):
    d = fetch_json(WB.format(c="all", s=series))[1]
    return {(r["countryiso3code"], int(r["date"])): r["value"] for r in d
            if r["value"] is not None and r["countryiso3code"] in real_countries}

# ---- price basis: US CPI-U (FRED CPIAUCNS, BLS), November 2026 = 336.040 ----
cpi_rows = list(csv.DictReader(io.StringIO(
    fetch_text("https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS"))))
cpi_m, cpi_y = {}, {}
for row in cpi_rows:
    v = row["CPIAUCNS"]
    if v in ("", "."):
        continue
    cpi_m[row["observation_date"][:7]] = float(v)
    cpi_y.setdefault(int(row["observation_date"][:4]), []).append(float(v))
cpi_a = {y: statistics.mean(v) for y, v in cpi_y.items()}
P_NOV26 = cpi_m["2026-11"]
to26 = lambda v, y: v * P_NOV26 / cpi_a[y]          # year-y USD -> Nov-2026 USD
T = 1e12
YEARS = range(1972, 2026)

gdp    = wb_world("NY.GDP.MKTP.CD")   # world GDP, current US$
rgdp   = wb_world("NY.GDP.MKTP.KD")   # world GDP, constant 2015 US$
cred   = wb_world("FS.AST.PRVT.GD.ZS")# domestic credit to private sector, % GDP
remit  = wb_world("BX.TRF.PWKR.CD.DT")# personal remittances received, current US$
exports= wb_world("NE.EXP.GNFS.CD")   # exports of goods & services, current US$
broad  = wb_world("FM.LBL.BMNY.GD.ZS")# broad money, % GDP

countries = fetch_json("https://api.worldbank.org/v2/country?format=json&per_page=400")[1]
real = {c["id"] for c in countries if c["region"]["id"] != "NA"}
G  = wb_panel("NY.GDP.MKTP.CD", real)
PI = wb_panel("FP.CPI.TOTL.ZG", real)
BM = wb_panel("FM.LBL.BMNY.GD.ZS", real)

cum_gdp = sum(to26(gdp[y], y) for y in YEARS) / T
print(f"CPI-U Aug-1971={cpi_m['1971-08']:.1f}  Nov-2026={P_NOV26:.3f}  "
      f"cash $1 retained {100*cpi_m['1971-08']/P_NOV26:.1f}% of purchasing power")
print(f"World GDP 2025=${gdp[2025]/T:.1f}T nominal; cumulative 1972-2025 output "
      f"=${cum_gdp:.0f}T in Nov-2026 USD (undiscounted)")
print(f"Broad money/GDP 1971={broad[1971]:.1f}% -> 2024={broad[2024]:.1f}%; "
      f"private credit/GDP 1971={cred[1971]:.1f}% -> 2024={cred[2024]:.1f}%")

# ---- A. Boom-bust output gap -------------------------------------------------
def neg_gap(trend_years, exclude=(2020, 2021)):
    lg = {y: math.log(rgdp[y]) for y in range(1971, 2026)}
    mx, my = statistics.mean(trend_years), statistics.mean(lg[y] for y in trend_years)
    b = sum((y-mx)*(lg[y]-my) for y in trend_years) / sum((y-mx)**2 for y in trend_years)
    a = my - b*mx
    neg = sum(-min(0.0, lg[y]-(a+b*y)) * to26(gdp[y], y) for y in YEARS if y not in exclude) / T
    return neg, b*100

gap_gross, trend_g = neg_gap(list(range(1971, 2020)))
gap_alt, _ = neg_gap(list(range(1971, 2026)))                    # sensitivity
gap_pand, _ = neg_gap(list(range(1971, 2020)), exclude=())       # sensitivity
print(f"\nA gross negative output gap (1971-2019 trend {trend_g:.2f}%/yr, excl. 2020-21)"
      f" = ${gap_gross:.1f}T  [alt trend71-25 ${gap_alt:.1f}T; incl. pandemic ${gap_pand:.1f}T]")
avg_gdp = cum_gdp / 54
print(f"  cross-check Laeven-Valencia: 164 episodes x 23.2% median output loss x "
      f"1.0% of avg world GDP (${avg_gdp:.0f}T) = ${164*0.232*0.01*avg_gdp:.1f}T gross")

# ---- B. Inflation deadweight (Bailey triangle, country panel) ----------------
def bailey(m_share, eta, cap=0.50, r=0.02, cf_pi=0.02):
    """m_share = non-interest money balances / GDP; eta = interest elasticity of
    money demand (Lucas 2000 log-log eta=0.5). DWL vs counterfactual inflation
    cf_pi: integral of money demand between nominal rates, net of the transfer."""
    tot = cov = 0.0
    for (c, y), g in G.items():
        if y not in YEARS or (c, y) not in PI:
            continue
        cov += to26(g, y)
        i = r + min(max(PI[(c, y)]/100, 0.0), cap)
        icf = r + cf_pi
        if i <= icf:
            continue
        A = m_share * i**eta
        dwl = A/(1-eta) * (i**(1-eta) - icf**(1-eta)) - (i-icf)*m_share
        tot += dwl * to26(g, y)
    return tot/T, cov/T

b_low, cov = bailey(0.08, 0.3); b_base, _ = bailey(0.12, 0.5); b_high, _ = bailey(0.18, 0.5)
print(f"B Bailey DWL low/base/high = ${b_low:.2f}T / ${b_base:.2f}T / ${b_high:.2f}T "
      f"(panel coverage ${cov:.0f}T of ${cum_gdp:.0f}T cumulative GDP)")
print(f"  sensitivity: cap pi at 20% -> ${bailey(0.12,0.5,cap=0.20)[0]:.2f}T; "
      f"cap 100% -> ${bailey(0.12,0.5,cap=1.0)[0]:.2f}T; counterfactual pi=0% -> "
      f"${bailey(0.12,0.5,cf_pi=0.0)[0]:.2f}T; pi=4% -> ${bailey(0.12,0.5,cf_pi=0.04)[0]:.2f}T")

# ---- C. Excess intermediation (malinvestment / rent) -------------------------
cred[2025] = cred[2024]                       # 2025 not yet published; carry 2024
ks = sorted(cred)
for y in YEARS:                               # linear interpolation of missing years
    if y not in cred:
        lo = max(k for k in ks if k < y); hi = min(k for k in ks if k > y)
        cred[y] = cred[lo] + (cred[hi]-cred[lo]) * (y-lo)/(hi-lo)
def excess_credit(baseline_pct):
    return {uc: sum(to26(gdp[y]*max(0.0, cred[y]-baseline_pct)/100*uc, y) for y in YEARS)/T
            for uc in (0.015, 0.0175, 0.02)}
gross_c = excess_credit(cred[1971])
c_low, c_base, c_high = gross_c[0.015]*0.10, gross_c[0.0175]*0.20, gross_c[0.02]*0.35
print(f"C excess-credit intermediation gross (unit cost 1.5/1.75/2%) = "
      f"${gross_c[0.015]:.1f}T/${gross_c[0.0175]:.1f}T/${gross_c[0.02]:.1f}T; "
      f"waste share 10/20/35% -> ${c_low:.2f}T/${c_base:.2f}T/${c_high:.2f}T")
print(f"  sensitivity: baseline credit=90% of GDP instead of 1971's {cred[1971]:.1f}% "
      f"-> base ${excess_credit(90.0)[0.0175]*0.20:.2f}T")

# ---- D. Payment / FX friction -------------------------------------------------
cum_remit = sum(to26(remit[y], y) for y in YEARS) / T
cum_exp   = sum(to26(exports[y], y) for y in YEARS) / T
remit_excess = cum_remit * (0.0636 - 0.03)   # RPW Q3-2025 avg 6.36% vs 3% SDG target
d = [remit_excess*f + cum_exp*0.40*s for f, s in ((0.25, 0.0005), (0.50, 0.001), (0.75, 0.002))]
print(f"D cum. remittances ${cum_remit:.1f}T, excess over 3% target ${remit_excess:.2f}T gross; "
      f"cum. exports ${cum_exp:.0f}T")
print(f"  D low/base/high = ${d[0]:.2f}T/${d[1]:.2f}T/${d[2]:.2f}T")

# ---- E. Crisis fiscal excess burden (wedge only) ------------------------------
def fiscal_wedge(share, meb, alpha):
    return 164 * 0.071 * (share*avg_gdp) * meb * alpha   # 164 eps, 7.1% median fiscal cost
e = [fiscal_wedge(s, m, a) for s, m, a in ((0.006, 0.10, 0.10), (0.010, 0.20, 0.25), (0.016, 0.30, 0.40))]
print(f"E fiscal excess-burden wedge low/base/high = ${e[0]:.2f}T/${e[1]:.2f}T/${e[2]:.2f}T "
      f"(gross fiscal cost at base size = ${164*0.071*0.01*avg_gdp:.1f}T, a transfer, not counted)")

# ---- Totals --------------------------------------------------------------------
alpha = (0.10, 0.25, 0.40)
A = [gap_gross*a for a in alpha]
B = [b_low, b_base, b_high]; C = [c_low, c_base, c_high]; D = d; E = e
print("\n=== LEDGER 1: REAL RESOURCE / OUTPUT LOSSES (Nov-2026 USD trillions) ===")
print(f"{'category':44s} {'low':>7s} {'base':>7s} {'high':>7s}")
for name, v in [("A boom-bust output gap x alpha", A), ("B inflation deadweight (Bailey)", B),
                ("C excess intermediation waste", C), ("D payment/FX friction", D),
                ("E crisis fiscal excess burden", E)]:
    print(f"{name:44s} {v[0]:7.2f} {v[1]:7.2f} {v[2]:7.2f}")
tot = [sum(x) for x in zip(A, B, C, D, E)]
print(f"{'TOTAL':44s} {tot[0]:7.2f} {tot[1]:7.2f} {tot[2]:7.2f}")
print(f"base = {100*tot[1]/cum_gdp:.2f}% of cumulative 1972-2025 world output; "
      f"{100*tot[1]/(gdp[2025]/T):.0f}% of one year (2025) of world GDP")
print(f"sensitivity: alpha=0 -> base ${tot[1]-A[1]-E[1]:.1f}T; alpha=0.50 -> "
      f"${tot[1]+gap_gross*0.25+fiscal_wedge(0.01,0.20,0.25):.1f}T; drop C entirely -> ${tot[1]-C[1]:.1f}T")

# ---- Ledger 2: transfers (memo, NOT added) -------------------------------------
infl_tax = cov2 = 0.0
for (c, y), g in G.items():
    if y in YEARS and (c, y) in PI and (c, y) in BM:
        pi = min(max(PI[(c, y)]/100, 0.0), 1.0)
        infl_tax += to26(g * BM[(c, y)]/100 * pi/(1+pi), y)
        cov2 += to26(g, y)
print(f"\n=== LEDGER 2: TRANSFERS (memo only, excluded from total) ===")
print(f"Inflation tax on broad money, country panel (pi capped 100%): "
      f"${infl_tax/T:.1f}T over covered GDP of ${cov2/T:.0f}T "
      f"({100*cov2/T/cum_gdp:.0f}% coverage; gross, before deposit-interest compensation)")
