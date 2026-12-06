"""
Builds the company and market tables used by the Power BI model.

    python scripts/build_tables.py

Input  : data/raw/*.csv
Output : data/processed/  (dim_company, dim_year, fact_financials, fact_platform_kpi,
         fact_friction, fact_ott_audience, fact_industry)

Amounts are in Rs crore. Every row keeps the source and link it came from.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

YEARS = ["FY19", "FY20", "FY21", "FY22", "FY23", "FY24", "FY25", "FY26"]
YEAR_NO = {y: i + 1 for i, y in enumerate(YEARS)}

# how each company's numbers are reported - shown on the dashboard when you click a company
BASIS = {
    "JioStar": "Revenue from operations (Reliance filings). FY25 covers only 14 Nov 2024 - 31 Mar 2025; FY26 is the first full year",
    "Zee Entertainment": "Consolidated revenue from operations and net profit (Screener.in)",
    "Sony Pictures Networks India": "Culver Max Entertainment standalone revenue from operations (RoC filings)",
    "Sun TV Network": "Consolidated revenue from operations and net profit (Screener.in)",
    "Netflix India": "Netflix Entertainment Services India LLP (MCA filings). FY26 revenue not yet reported (total income Rs 4,477 cr)",
    "Amazon Prime Video India": "India financials not disclosed separately",
    "PVR INOX": "Consolidated (Screener.in). FY19-FY22 are PVR Ltd before the INOX merger",
    "Saregama India": "Consolidated revenue from operations and net profit (Screener.in)",
    "Tips Music": "Standalone (Screener.in). FY19 is Tips Industries before the film demerger",
    "Nazara Technologies": "Consolidated revenue from operations and net profit (Screener.in)",
    "Balaji Telefilms": "Consolidated revenue from operations and net profit (Screener.in)",
}


def gap_label(row, col):
    """Text to show when a number doesn't exist, so the report never shows an empty card."""
    if pd.notna(row[col]):
        return "Part year" if row["partial_year"] == "Yes" else "Reported"
    if row["company"] == "Amazon Prime Video India":
        return "Not disclosed"
    if row["company"] == "JioStar" and row["year_index"] < YEAR_NO["FY25"]:
        return "Company not formed yet"
    if row["company"] == "Netflix India" and row["fiscal_year"] == "FY26" and col == "revenue_cr":
        return "Not yet reported"
    return "Not available"


# --- companies -------------------------------------------------------------
companies = pd.read_csv(RAW / "companies.csv")
fin = pd.read_csv(RAW / "financials_fy19_fy26.csv")
fin["year_index"] = fin["fiscal_year"].map(YEAR_NO)

latest = fin[fin.fiscal_year == YEARS[-1]].set_index("company")["revenue_cr"]
dim_company = companies.copy()
dim_company["platform"] = dim_company["platform"].fillna("")
dim_company["basis"] = dim_company["company"].map(BASIS)
dim_company["sort_order"] = (-dim_company["company"].map(latest).fillna(-1)).rank(method="first").astype(int)
dim_company["label"] = [
    f"{c} ({p})" if p and p not in c else c for c, p in zip(dim_company.company, dim_company.platform)
]
dim_company.to_csv(OUT / "dim_company.csv", index=False)

pd.DataFrame({
    "fiscal_year": YEARS,
    "year_index": range(1, len(YEARS) + 1),
    "period": [f"Apr {2018 + i} - Mar {2019 + i}" for i in range(len(YEARS))],
}).to_csv(OUT / "dim_year.csv", index=False)

# --- financials ------------------------------------------------------------
# last year's numbers sit on the same row, so YoY in DAX is a plain SUM.
# yoy_ok = Yes only when both years exist and neither is a part year (JioStar FY25),
# otherwise a merger would show up as fake growth.
fin = fin.sort_values(["company", "year_index"])
fin["partial_year"] = ((fin.company == "JioStar") & (fin.fiscal_year == "FY25")).map({True: "Yes", False: "No"})
by_co = fin.groupby("company")
fin["prev_revenue_cr"] = by_co["revenue_cr"].shift(1)
fin["prev_net_profit_cr"] = by_co["net_profit_cr"].shift(1)
prev_year = by_co["year_index"].shift(1)
prev_partial = by_co["partial_year"].shift(1)
ok = (prev_year == fin.year_index - 1) & fin.revenue_cr.notna() & fin.prev_revenue_cr.notna() \
     & (fin.partial_year == "No") & (prev_partial == "No")
fin["yoy_ok"] = ok.map({True: "Yes", False: "No"})
fin.loc[~ok, ["prev_revenue_cr", "prev_net_profit_cr"]] = None

# one row for every company x year, so missing years show up as text instead of vanishing
grid = pd.MultiIndex.from_product([companies.company, YEARS], names=["company", "fiscal_year"]).to_frame(index=False)
fin = grid.merge(fin.drop(columns="year_index"), on=["company", "fiscal_year"], how="left")
fin["year_index"] = fin.fiscal_year.map(YEAR_NO)
fin["yoy_ok"] = fin["yoy_ok"].fillna("No")
fin["partial_year"] = fin["partial_year"].fillna("No")
fin["revenue_status"] = fin.apply(gap_label, axis=1, col="revenue_cr")
fin["profit_status"] = fin.apply(gap_label, axis=1, col="net_profit_cr")
fin["note"] = fin["note"].fillna("")
fin.loc[fin.company == "Amazon Prime Video India", "note"] = "Amazon does not publish India financials for Prime Video"
fin.loc[(fin.company == "JioStar") & (fin.year_index < YEAR_NO["FY25"]), "note"] = "JioStar was formed on 14 Nov 2024"

cols = ["company", "fiscal_year", "year_index", "revenue_cr", "net_profit_cr", "revenue_status", "profit_status",
        "prev_revenue_cr", "prev_net_profit_cr", "yoy_ok", "partial_year", "note", "source", "url"]
fin.sort_values(["company", "year_index"])[cols].to_csv(OUT / "fact_financials.csv", index=False)

# --- market tables -----------------------------------------------------------
kpi = pd.read_csv(RAW / "platforms.csv")
kpi["label"] = kpi.platform + " " + kpi.metric.str.lower() + " (" + kpi.period + ")"
kpi.to_csv(OUT / "fact_platform_kpi.csv", index=False)

surveys = pd.read_csv(RAW / "viewer_surveys.csv")
surveys["pct"] = surveys["pct"] / 100  # stored as a fraction, formatted as % in Power BI
surveys.to_csv(OUT / "fact_friction.csv", index=False)

pd.read_csv(RAW / "ott_audience.csv").to_csv(OUT / "fact_ott_audience.csv", index=False)
pd.read_csv(RAW / "me_industry.csv").to_csv(OUT / "fact_industry.csv", index=False)

for y in ["FY26", "FY25"]:
    t = fin[fin.fiscal_year == y]
    print(f"{y}: revenue Rs {t.revenue_cr.sum():,.0f} cr | net profit Rs {t.net_profit_cr.sum():,.0f} cr")
print(f"tables written to {OUT.relative_to(ROOT)}/")
