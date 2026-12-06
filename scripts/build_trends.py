"""
Turns the Google Trends exports in data/raw/google_trends/ into three tables:

    trend_time.csv          monthly search interest, all 9 platforms on one scale
    trend_state.csv         each platform's share of searches per state (+ 0-100 interest where available)
    trend_state_leader.csv  the most-searched platform in each state

    python scripts/build_trends.py

Google only compares 5 terms at a time, so the data comes from two comparisons:
  1) Netflix, Amazon Prime Video, Hotstar, ZEE5, SonyLIV
  2) Netflix, Sun NXT, PVR, Saregama, ALTBalaji
Netflix is in both, so comparison 2 is rescaled onto comparison 1 using Netflix.
Range: India, web search, 1 Jan 2019 - 4 Dec 2026 (monthly).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "google_trends"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

# search term -> company in dim_company. "Hotstar" covers Disney+ Hotstar and JioHotstar.
COMPANY = {
    "Netflix": "Netflix India", "Amazon Prime Video": "Amazon Prime Video India", "Hotstar": "JioStar",
    "ZEE5": "Zee Entertainment", "SonyLIV": "Sony Pictures Networks India", "Sun NXT": "Sun TV Network",
    "PVR": "PVR INOX", "Saregama": "Saregama India", "ALTBalaji": "Balaji Telefilms",
}
LINK = "https://trends.google.com/trends/explore?date=2019-01-01%202026-12-04&geo=IN&q="
LINK_1 = LINK + "Netflix,Amazon%20Prime%20Video,Hotstar,ZEE5,SonyLIV"
LINK_2 = LINK + "Netflix,Sun%20NXT,PVR,Saregama,ALTBalaji"


def fiscal_year(d):
    # Indian FY runs April to March: Apr 2025 - Mar 2026 is FY26
    return f"FY{(d.year + 1) % 100:02d}" if d.month >= 4 else f"FY{d.year % 100:02d}"


# --- interest over time --------------------------------------------------------
t1 = pd.read_csv(RAW / "time_comparison_1.csv", parse_dates=["month"])
t2 = pd.read_csv(RAW / "time_comparison_2.csv", parse_dates=["month"])
scale = t1["Netflix"].mean() / t2["Netflix"].mean()

long1 = t1.melt(id_vars="month", var_name="term", value_name="interest").assign(url=LINK_1)
long2 = (t2.drop(columns="Netflix").melt(id_vars="month", var_name="term", value_name="interest")
         .assign(interest=lambda d: (d.interest * scale).round(2), url=LINK_2))
time = pd.concat([long1, long2], ignore_index=True)
time["company"] = time.term.map(COMPANY)
time["fiscal_year"] = time.month.map(fiscal_year)
time["month"] = time.month.dt.date
time[["month", "fiscal_year", "term", "company", "interest", "url"]].to_csv(OUT / "trend_time.csv", index=False)

# --- by state ----------------------------------------------------------------------
s1 = pd.read_csv(RAW / "state_share_comparison_1.csv").melt(id_vars="state", var_name="term", value_name="share_pct")
s2 = pd.read_csv(RAW / "state_share_comparison_2.csv").drop(columns="Netflix") \
       .melt(id_vars="state", var_name="term", value_name="share_pct")
s1["comparison"], s2["comparison"] = "Comparison 1", "Comparison 2"
state = pd.concat([s1, s2], ignore_index=True)

single = pd.read_csv(RAW / "state_interest_single_term.csv").melt(id_vars="state", var_name="term", value_name="interest")
state = state.merge(single, on=["state", "term"], how="left")
state["company"] = state.term.map(COMPANY)
state["location"] = state.state + ", India"  # helps the map geocode the right place
state[["comparison", "term", "company", "state", "share_pct", "interest", "location"]].to_csv(OUT / "trend_state.csv", index=False)

# --- leader per state (comparison 1 = the big streaming platforms) ----------------
top2 = s1.sort_values("share_pct", ascending=False).groupby("state").head(2)
rows = []
for st, g in top2.groupby("state"):
    first, second = g.iloc[0], g.iloc[1]
    rows.append({"state": st, "location": f"{st}, India", "leading_platform": first.term,
                 "leader_share_pct": first.share_pct, "second_platform": second.term,
                 "second_share_pct": second.share_pct})
leaders = pd.DataFrame(rows)
leaders.to_csv(OUT / "trend_state_leader.csv", index=False)

print(leaders.leading_platform.value_counts().to_string())
print(f"tables written to {OUT.relative_to(ROOT)}/")
