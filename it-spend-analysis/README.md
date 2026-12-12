# IT Spend Analysis — Power BI Dashboard

> Moved here from the repository `it-spend-analysis-powerbi`, now archived, so the Power BI work sits in one place.
> It is a separate, earlier project: it shares no data or code with the supply chain analysis in the rest of this
> repository.

An interactive Power BI dashboard that analyzes enterprise **IT spending** across cost elements, business areas, IT areas, geography, and time — with KPI cards, scenario/region slicers, and a multi-dimension data model.

Built as a hands-on assignment for a Power BI workshop (IIT Madras), using a provided IT-spend dataset of ~166K transaction-level records (total spend ~4.20bn).

> **Note:** This is a learning/workshop project built on a provided dataset. The data model, Power Query transformations, DAX measures, and report design are my own work.

---

## Dashboard Overview

The report has **two pages**.

**Page 1 — IT Spending Analysis (overview)**
- KPI card: **Total Cost (~4.20bn)**
- Cost by Business Area (horizontal bar)
- Spend by IT Area (donut)
- Spend by Cost Element Group (pie)
- Sum of Cost by Quarter (column)
- Interactive **Scenario** slicer (Actual, LE1, LE2, LE3, Plan) and **Sales Region** slicer

**Page 2 — Detail & Geography**
- KPI cards: **Total Spend**, **No. of Cost Elements (231)**, **No. of Transactions (166K)**
- Cost element detail table (Cost Element Name, Group, Sum of Cost, Transaction Count)
- Sum of Cost by Country (map)

---

## Key Insights the Dashboard Surfaces

- Total IT spend and how it splits across business areas, IT areas, and cost element groups.
- How spend accumulates quarter over quarter, and how it shifts across forecast scenarios (Actual vs LE1/LE2/LE3 vs Plan).
- Which cost elements drive the most spend and the highest transaction volume.
- Geographic distribution of spend by country and sales region.

---

## Dataset

`Data/ITspend-analysis-dataset-assignment.xlsx` — ~166,000 rows of transaction-level IT spend.

| Column | Description |
|---|---|
| Date, Year, Period, Month | Time attributes |
| Value / Cost | Spend amount |
| Scenario / ScenarioDescription | Actual, LE1, LE2, LE3, Plan |
| Department, VP | Ownership |
| Business Area, IT Area, IT Sub Area | Organizational breakdown |
| Cost Element Name / Group / Sub Group | Spend category |
| Sales Region, Country | Geography |

---

## Data Model (Star Schema)

A central fact table surrounded by dimension tables, related on their keys:

- **Fact_Cost** — spend records (Cost) with keys: Cost Element Id, Date, Geo Id, Org Id, Scenario
- **Dim_Geo** — Country, Geo Id, Sales Region
- **Dim_org** — Business Area, Department, IT Area, IT Sub Area, Org Id, VP
- **Dim_Cost_element** — Cost Element Group, Cost Element Id, Cost Element Name, Cost Element Sub Group
- **Dim_date** — Date, Month, Period, Year

*(See `Screenshots/model-view.png`.)*

---

## What Was Built (mapped to the workshop brief)

- **Data preparation** — loaded the dataset and applied Power Query transformations (removing unnecessary columns, fixing data types, and creating dimension/reference tables).
- **Data model** — a star schema with 1 fact table and 4 dimension tables (geo, org, cost element, date), with relationships defined on ID keys.
- **DAX measures** — measures covering row and filter context (e.g. Total Cost, distinct cost-element count, transaction count).
- **Report** — two clean, interactive pages using KPI cards, bar/donut/pie/column charts, a detail table, a map, and slicers for scenario and region.

---

## Tools & Techniques

Power BI Desktop · Power Query (M) · DAX · Data Modeling (Star Schema) · Data Visualization · Excel

---

## Repository Structure

```
it-spend-analysis/
├── README.md
├── it_spend_dashboard.pbix                     # Power BI report file
├── Data/
│   └── ITspend-analysis-dataset-assignment.xlsx # source dataset
├── Screenshots/
│   ├── overview-and-trends.png                 # IT Spending Analysis overview
│   ├── vp-and-cost-analysis.png                # detail analysis page
│   └── model-view.png                  # star-schema relationships
```

---

## How to Open

1. Install [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (free).
2. Download `it_spend_dashboard.pbix` and open it.
3. If prompted, point the data source to `Data/ITspend-analysis-dataset-assignment.xlsx`.

*A live preview isn't hosted; the screenshots in `/Screenshots` show both report pages and the data model.*
