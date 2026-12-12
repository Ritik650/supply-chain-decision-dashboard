# Architecture

```mermaid
flowchart LR
    subgraph Source["Source"]
        M[("Mendeley Data v5<br/>DataCo CSV, latin-1")]
    end
    subgraph Build["python scripts/build.py (one command, about 6 s)"]
        T["transcode to UTF-8"] --> L["00_load.sql<br/>raw.dataco"]
        L --> S["01_staging.sql<br/>types, renames, drops, fixes"]
        S --> D["02_dimensions.sql<br/>5 dimensions"]
        D --> F["03_fact.sql<br/>fact_order_items"]
        F --> Q["sql/tests: 15 rules<br/>data_quality_log.md"]
    end
    M -->|"download_data.py<br/>SHA-256 checked"| T
    F --> W[("DuckDB<br/>supply_chain.duckdb")]
    W --> A["sql/analysis<br/>one query per number"]
    A --> N["notebooks Q1-Q4<br/>stats tests"]
    N --> J["outputs/findings<br/>JSON per question"]
    J --> MEMO["memo/decision_memo.pdf"]
    A --> X["export_dashboard.py<br/>items.bin + reference.json"]
    X --> WEB["dashboard/web<br/>static, GitHub Pages"]
    WEB -.->|"check_dashboard.py<br/>39 numbers vs SQL"| A
    W --> PBI["data/export<br/>CSV per table"]
    PBI --> PBIP["make_pbip.py<br/>Power BI project"]
    W --> G["genai/ask.py<br/>text-to-SQL, read-only"]
    G --> E["genai/eval<br/>40 gold questions"]
```

## Star schema

![Star schema: fact_order_items at order-item grain, joined to dim_date (twice), dim_customer, dim_product, dim_geography and dim_shipping](star_schema.svg)

Drawn from the built warehouse by `python scripts/draw_schema.py`, with every table, column, type and row count
read from DuckDB's catalog. `tests/test_schema_diagram.py` fails if the committed drawing no longer matches the
warehouse. The warehouse declares no foreign keys, so rule T02 checks every join on each build.

Columns whose meaning is not in their name:

| Column | Meaning |
|---|---|
| `fact_order_items.order_id` | Degenerate dimension: the order an item belongs to. Order-level fields are constant within it (rule T15) |
| `fact_order_items.is_valid_order` | FALSE for `CANCELED` and `SUSPECTED_FRAUD`. Every KPI uses only TRUE |
| `fact_order_items.is_late` | `actual_days > scheduled_days` |
| `fact_order_items.sales` | Gross sales, before discount |
| `fact_order_items.item_total` | Net revenue, after discount |
| `fact_order_items.discount_rate` | The rate actually applied, discount ÷ sales. `discount_rate_listed` is the source's label |
| `fact_order_items.late_delivery_risk_src` | The source's own late flag, kept to check `is_late` (rule T06) |
| `dim_customer.cohort_month` | Month of the customer's first valid order |
| `dim_date.in_analysis_window` | TRUE from January 2015 to September 2017 |
| `dim_shipping.promised_days` | The days each mode promises: Same Day 0, First Class 1, Second Class 2, Standard 4 |

## Why these choices

- **DuckDB, one file, plain SQL in numbered files.** 180k rows build in about six seconds with no server; each
  step is a reviewable SQL file. dbt was left out on purpose: the plan's first cut when time is short.
- **Star schema at order-item grain.** Clear grain, reusable dimensions, simpler BI measures and a smaller,
  more legible schema for the text-to-SQL prompt. Order-level counts use `COUNT(DISTINCT order_id)`; rule T15
  checks that order-level attributes are constant across an order's items, so that count is well defined.
- **The KPI rules live in the fact table** (`is_valid_order`, `is_late`, `discount_rate`), so SQL, DAX,
  JavaScript and the LLM prompt cannot drift apart on what "revenue" or "late" means.
- **The web dashboard filters in the browser.** Valid order items ship as one 4.8 MB columnar binary
  (1.6 MB gzipped), so every filter combination gives exact KPIs, including distinct orders and cohorts,
  without a server. `scripts/check_dashboard.py` confirms its default-view numbers equal the SQL.
- **Text-to-SQL safety in three layers:** DuckDB's parser must see exactly one SELECT; a keyword screen blocks
  file-reading functions; the connection is read-only with external access disabled and its configuration
  locked. A watchdog interrupts any query after 5 seconds.
