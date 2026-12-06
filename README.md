# India Entertainment Industry Dashboard · Power BI

[![Power BI](https://img.shields.io/badge/Power%20BI-Desktop-F2C811?logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/desktop/)
[![Format](https://img.shields.io/badge/format-.pbip%20(TMDL)-555555)](https://learn.microsoft.com/power-bi/developer/projects/projects-overview)
[![DAX](https://img.shields.io/badge/DAX-measures-222222)](dax/measures.dax)
[![Python](https://img.shields.io/badge/Python-pandas-3776AB?logo=python&logoColor=white)](scripts/)
[![Data](https://img.shields.io/badge/data-100%25%20real%2C%20cited-2ea44f)](docs/data_sources.md)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

One interactive page on India's entertainment business: **who earns, who loses money, where India streams, and what pushes viewers away.** 11 companies, eight financial years (FY19–FY26), Google Trends for every state, and not a single made-up number.

<!-- Live demo: once uploaded to novyPro / Power BI Service, uncomment the next line
> **[▶ Open the live dashboard](YOUR_LINK_HERE)**
-->

![Dashboard](assets/dashboard.png)

---

## The problem

India's entertainment money is spread across very different businesses: broadcasters that turned into streamers (JioStar, Zee, Sony, Sun TV), global OTT apps (Netflix, Prime Video), cinemas (PVR INOX), music labels (Saregama, Tips), gaming (Nazara) and studios (Balaji). Their numbers sit in separate filings, in different formats, for different years.

This dashboard puts all of it on one page, so an analyst, an investor or a curious student can answer questions like these in a few clicks:

- Which companies actually make money, and which are burning it?
- How did COVID and the JioStar merger reshape the industry?
- Which streaming platform does each state search for most?
- Why do people cancel subscriptions, or never pay at all?

Click any company and every visual switches to it. Pick a year or a segment to filter the whole page.

## What the data says

- **The industry grew 2.6x in eight years.** Revenue of the 11 companies went from ₹22,839 cr (FY19) to **₹60,264 cr (FY26)**. Over half of FY26 is JioStar's first full year after the Viacom18–Star merger (₹31,048 cr). Without it, the rest grew about 31%.
- **COVID hit cinema hardest.** FY21 revenue fell to ₹19,564 cr. PVR's revenue dropped to **₹280 cr, with a ₹748 cr loss**. PVR INOX only returned to profit in FY26 (₹333 cr), after five loss-making years.
- **Lockdown sent people searching.** Netflix and Prime Video searches peaked in **April 2020**.
- **Hotstar owns the map.** It's the most-searched streaming platform in **21 of 35 states and UTs**, mostly the Hindi belt and the South. Netflix leads in 14, including the whole Northeast, Goa, Punjab and Delhi.
- **Regional content is the growth engine.** Regional languages went from **27% to 56%** of OTT viewing between 2020 and 2025 (FICCI-EY).
- **Price and lock-in push viewers away.** **66%** would take a cheaper plan with ads (Moloco & YouGov, 2024), and **60%** say cancelling is hard (LocalCircles, 2026).
- **Most viewers don't pay.** About **25 paid subscriptions per 100 OTT viewers** (Ormax, 2025).

## Dataset overview

| | |
|---|---|
| **Sources** | Company filings and annual results (via Screener.in, Tofler/RoC, Reliance filings), Google Trends, Ormax Media, FICCI-EY, LocalCircles, YouGov. Every row keeps its source and link. Full list in [docs/data_sources.md](docs/data_sources.md). |
| **Coverage** | 11 companies × 8 years (FY19–FY26), 864 monthly Google Trends points (Jan 2019 – Dec 2026, 9 platforms), 35 states and UTs, 6 survey results, Ormax and FICCI-EY market figures |
| **Key fields** | company, segment, fiscal year, revenue (₹ cr), net profit (₹ cr), data status, search interest, state, share of searches |
| **Preparation** | Python (pandas) builds the model tables: aligns fiscal years, adds last year's figures for like-for-like growth, labels every gap, and puts both Google Trends comparisons on one scale |

### Gaps are shown, not guessed

| Case | Shows as |
|---|---|
| Netflix India FY26 revenue (the filing has profit and total income only) | Not yet reported |
| Amazon Prime Video India (no separate India accounts) | Not disclosed |
| JioStar before FY25 (formed 14 Nov 2024) | Company not formed yet |
| JioStar FY25 (4.5 months) | Part year, and left out of year-on-year growth |

## How it's built

```
raw CSVs  ──►  Python (pandas)  ──►  star schema in Power BI  ──►  DAX measures  ──►  one-page report
```

```mermaid
erDiagram
    dim_company ||--o{ fact_financials : company
    dim_year ||--o{ fact_financials : fiscal_year
    dim_company ||--o{ fact_platform_kpi : company
    dim_company ||--o{ trend_time : company
    dim_company ||--o{ trend_state : company
```

Market tables (`fact_ott_audience`, `fact_industry`, `fact_friction`, `trend_state_leader`) are left unlinked on purpose. They describe the whole market, so clicking a company shouldn't filter them.

### DAX worth a look

The full set is in [dax/measures.dax](dax/measures.dax). Three that do the heavy lifting:

**Like-for-like growth.** Only companies with both years count, so a merger can't show up as growth.
```dax
Revenue PY Comparable =
    VAR yr = SELECTEDVALUE ( dim_year[fiscal_year], "FY26" )
    RETURN CALCULATE ( SUM ( fact_financials[prev_revenue_cr] ), fact_financials[yoy_ok] = "Yes", dim_year[fiscal_year] = yr )

Revenue YoY % =
    IF ( NOT ISBLANK ( [Revenue PY Comparable] ),
         DIVIDE ( [Revenue Comparable] - [Revenue PY Comparable], [Revenue PY Comparable] ) )
```

**A headline that writes itself** for any year or segment.
```dax
Takeaway =
    VAR topCo = [Top Revenue Company]
    VAR lowCo = [Biggest Loss Company]
    VAR topRev = CALCULATE ( [Revenue (Rs cr)], dim_company[company] = topCo )
    VAR lowPat = CALCULATE ( [Net Profit (Rs cr)], dim_company[company] = lowCo )
    RETURN
        "In " & [Selected Year] & ", " & topCo & " had the highest revenue ("
            & FORMAT ( topRev, "Rs #,##0" ) & " cr), "
            & [Profitable Companies] & " of " & [Companies Reporting] & " companies made a profit"
            & IF ( lowPat < 0,
                   ", and " & lowCo & " posted the biggest loss (" & FORMAT ( lowPat, "Rs #,##0;-Rs #,##0" ) & " cr).",
                   ", and none made a loss." )
```

**Blanks become words**, so an empty card never gets read as zero.
```dax
Revenue Display =
    VAR v = [Revenue (Rs cr)]
    RETURN IF ( ISBLANK ( v ), COALESCE ( [Revenue Status], "Not available" ), FORMAT ( v, "Rs #,##0" ) & " cr" )
```

## Why .pbip and not .pbix?

A `.pbix` is a zipped binary, so GitHub can't show what's inside or what changed. The Power BI Project format (`.pbip`) saves the model as TMDL and the report as JSON: plain text you can read, diff and review on GitHub. Want a single file anyway? Open the `.pbip` and use **File → Save as → .pbix**, or grab the `.pbix` from [Releases](../../releases).

## Repository

```
├── India Entertainment Dashboard.pbip                 open this in Power BI Desktop
├── India Entertainment Dashboard.pbix.Report/         report layout (JSON)
├── India Entertainment Dashboard.pbix.SemanticModel/  tables, relationships, measures (TMDL)
├── data/
│   ├── raw/                company results, surveys, market figures, Google Trends exports
│   └── processed/          the tables the model uses
├── scripts/
│   ├── build_tables.py     company + market tables
│   └── build_trends.py     Google Trends tables
├── dax/measures.dax        every measure, readable without Power BI
├── theme/                  black & white report theme (reusable)
├── assets/                 screenshots
└── docs/data_sources.md    every source with its link
```

## Run it

1. Clone the repo, or download it as a ZIP.
2. Open `India Entertainment Dashboard.pbip` in Power BI Desktop (free, Windows) and click **Refresh**. The data is embedded, so there are no paths to set.
3. To rebuild the tables from the raw files:
   ```bash
   pip install -r requirements.txt
   python scripts/build_tables.py
   python scripts/build_trends.py
   ```

If the map stays blank, turn on **File → Options → Security → Use Map and Filled Map visuals** and restart Power BI.

## Limitations

- Google Trends measures search interest (0–100), not viewers or subscribers. "Hotstar" covers both Disney+ Hotstar and JioHotstar.
- Companies report on slightly different bases (consolidated vs standalone); each one's basis shows on the page when you select it.
- PVR INOX FY19–FY22 is PVR before the merger. Tips Music FY19 is before the film business was demerged.
- The surveys come from different organisations and years, so their percentages don't add up to anything.

## Built with

Power BI Desktop · DAX · Power Query · TMDL / Power BI Project · Python (pandas)

---

**Renaissance Nath** · B.Tech, Artificial Intelligence & Data Science · RAIT, D. Y. Patil University
[GitHub](https://github.com/renaissancenath) · [LinkedIn](https://www.linkedin.com/in/renaissancenath)

If this helped you or gave you ideas for your own dashboard, a ⭐ is appreciated.
