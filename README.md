# Supply Chain Decision Dashboard

[![tests](https://github.com/Ritik650/supply-chain-decision-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/Ritik650/supply-chain-decision-dashboard/actions/workflows/tests.yml)

**Where is this retailer losing money and missing deliveries, and what should operations do about it?**
180,519 DataCo order items modelled into a DuckDB star schema with 15 data-quality rules, four business questions
answered with significance tests, a five-page BI dashboard with a discount-cap what-if, a one-page decision memo,
and an LLM text-to-SQL assistant with a 40-question execution-accuracy harness.

**[Live dashboard](https://ritik650.github.io/supply-chain-decision-dashboard/)** ·
**[Decision memo (PDF)](memo/decision_memo.pdf)** ·
**[Power BI report (PDF)](dashboard/powerbi/supply_chain_dashboard.pdf)** ·
[Business questions in SQL](sql/questions/) · [KPI dictionary](docs/kpi_definitions.md) ·
[Star schema](docs/architecture.md#star-schema) · [Notebooks](notebooks/) · [Data-quality log](docs/data_quality_log.md) ·
[Architecture](docs/architecture.md)

![Dashboard demo](dashboard/demo.gif)

<details>
<summary><b>Power BI version</b> (5 pages + definitions, generated as a PBIP project): click to expand</summary>

| | |
|---|---|
| ![Summary](dashboard/powerbi/screenshots/1_summary.png) | ![Delivery](dashboard/powerbi/screenshots/2_delivery.png) |
| ![Discounts](dashboard/powerbi/screenshots/3_discounts.png) | ![Customers](dashboard/powerbi/screenshots/4_customers.png) |
| ![Products](dashboard/powerbi/screenshots/5_products.png) | ![Definitions](dashboard/powerbi/screenshots/6_definitions.png) |

</details>

## Findings

Window: January 2015 – September 2017 (33 months), cancelled and suspected-fraud orders excluded. Every number
traces to a query in [`sql/analysis/`](sql/analysis/) and a notebook cell. Each question also has its own SQL
files in [`sql/questions/`](sql/questions/), one per business question, which a test holds to the notebooks'
numbers. Findings are associations, not causes.

| Question | Finding (number + comparison) | Decision | Where |
|---|---|---|---|
| Q1. What drives late deliveries? | The shipping mode's promise, not geography. First Class is late on **100%** of items (always 2 days against a 1-day promise); Second Class **79.8%**, and it ships no faster than Standard (3.99 vs 3.99 days, p = 0.85). Cramér's V: mode 0.48, next factor (region) 0.02. | Re-promise First Class at 2 days, Second Class at 4 (or make it faster): late rate **57.3% → 34.1%** with no operational change. | [Q1 notebook](notebooks/q1_delivery.ipynb) · page 2 |
| Q2. Where do discounts cut into margin? | Deeper discounts buy no volume: **2.18 vs 2.18** units per line above vs at or below 10% (within-product elasticity −0.006, 95% CI −0.057 to +0.044); margin 11.8% vs 12.1% (p = 0.29). One category (Women's Apparel) shows a real margin gap. | Cap discounts at **10%**: **$240k–$371k profit a year** (central $371k); pays unless more than 42% of capped volume is lost. Test in one market first. | [Q2 notebook](notebooks/q2_discounts.ipynb) · page 3 |
| Q3. Who are the valuable customers, and do they come back? | Champions are 19% of customers and 30% of revenue, but RFM does not predict the next order: scored to March 2017, segments reordered at **54–57%** over six months (Champions 54.2% vs Hibernating 55.5%, p = 0.45; AUC 0.49–0.50). Month-3 retention is a flat **12.7%**. | Don't fund RFM-targeted win-back; run one broad offer as a randomised holdout. +1 pt of monthly repeat rate ≈ **$100k profit a year**. | [Q3 notebook](notebooks/q3_customers.ipynb) · page 4 |
| Q4. Which products make the profit? | Profit is exactly as concentrated as revenue: the top 20% of products earn **96.1%** of profit and **96.1%** of revenue; **7** products earn 83% of profit; only **2** small products lose money. The 18.7% of loss-making lines are spread evenly (Cramér's V ≤ 0.02). | No delisting case. Product mix isn't the lever; discount policy is. Run the cap test on the 7 A-class products. | [Q4 notebook](notebooks/q4_products.ipynb) · page 5 |
| GenAI. How often is the text-to-SQL assistant right? | **9/10 on fresh, held-back questions** (open-weight `gpt-oss-120b` via Groq, strict execution accuracy). Prompt v1 scored **24/30** on the test set; one revision took it to **28/30** (optimistic: written after reading those failures). Top failures: month and label representation, "all statuses" scope wording, table grain. | Use it for ad-hoc questions with the SQL always shown; keep the dashboard as the source of record for KPIs. | [results.md](genai/eval/results.md) |

## Data-quality catches

The build checks 15 rules on every run and logs the rows each one affects ([log](docs/data_quality_log.md)).
The ones that changed the analysis:

- **The market rotates with time.** In a typical month 89% of items go to one market, so "market" comparisons are
  really period comparisons. Late rates are tested *within* shipping mode for that reason.
- **The data changes regime in October 2017.** Orders drop from about 3 items to exactly 1, the catalogue switches,
  and 99% of buyers are new. Trends and cohorts stop at September 2017 instead of plotting a fake collapse.
- **The "6%" discount was applied at 5.5%** on all 10,029 of its rows. The build uses the rate actually applied.
- **Six column pairs are exact copies** (e.g. `Sales per customer` = `Order Item Total`), confirmed row by row
  before dropping one of each. "Order Profit Per Order" is item-level despite its name.
- **The file is latin-1, and DuckDB's latin-1 reader rejects it**, so the build transcodes to UTF-8 first.
- **Late flag:** `actual > scheduled` matches the source's `Late_delivery_risk` on every valid row; the 4,423
  mismatches are all cancelled shipments, which the KPIs exclude.

## How it works

```mermaid
flowchart LR
    A[("Mendeley CSV")] -->|"download_data.py"| B["build.py<br/>SQL 00-03 + 15 tests"]
    B --> C[("DuckDB<br/>star schema")]
    C --> D["sql/analysis"]
    D --> E["Q1-Q4 notebooks"]
    E --> F["memo PDF"]
    D --> G["web dashboard<br/>GitHub Pages"]
    C --> H["Power BI project<br/>PBIP"]
    C --> I["text-to-SQL<br/>+ eval"]
```

Star schema at order-item grain: `fact_order_items` with `dim_date`, `dim_customer`, `dim_product`,
`dim_geography`, `dim_shipping`. The diagram is drawn from the built warehouse by
[`scripts/draw_schema.py`](scripts/draw_schema.py), and a test fails if it falls out of date. Every KPI's
definition and grain, including which slices it can be summed across, is in the [KPI dictionary](docs/kpi_definitions.md).

![Star schema](docs/star_schema.svg)

**Dashboard.** Five pages (executive summary, delivery, discounts, customers, products) plus definitions, with
the same global filters everywhere (date range, market, segment, category) and a takeaway line on every page.
It is a static site: valid order items ship to the browser as a 1.6 MB (gzipped) columnar file, so every filter
combination gives exact KPIs. [`scripts/check_dashboard.py`](scripts/check_dashboard.py) loads it headless and
confirms 39 default-view numbers equal the SQL. The Power BI version is a generated Power BI Project,
[`dashboard/powerbi/supply_chain_dashboard.pbip`](dashboard/powerbi/): TMDL model with 106 DAX measures and three what-if
parameters, and six PBIR report pages, checked against Microsoft's schemas and, in Power BI's engine, against the SQL.

**Text-to-SQL.** [`genai/ask.py`](genai/ask.py) puts the live schema, the KPI definitions and four worked examples
in the prompt; accepts only a single `SELECT` (DuckDB parser + keyword screen); runs it on a read-only connection
with file access disabled and a 5-second timeout; retries once with the error; and summarises from the result rows
only. [`genai/eval/`](genai/eval/) holds 30 test questions (10 easy, 10 medium, 10 hard) plus 10 fresh questions
held back for the score after one prompt revision.

| Run | Questions | Execution accuracy | Easy / Medium / Hard |
|---|---|---:|---|
| Prompt v1 | 30 test | **24/30** (80%) | 7/10 · 10/10 · 7/10 |
| Prompt v2 (one revision) | same 30 test | 28/30 (93%), optimistic | 10/10 · 10/10 · 8/10 |
| Prompt v2 | **10 fresh, never used for tuning** | **9/10** (90%) | 3/3 · 3/4 · 3/3 |

Model `openai/gpt-oss-120b` on Groq, temperature 0. Strict scoring: a month returned as text instead of a date
counts as wrong even when the values match. The three most common failures, with examples, are written up in
[`genai/eval/results.md`](genai/eval/results.md).

```bash
python genai/ask.py "What was the late-delivery rate by shipping mode in 2016?"
```

## Run it

```bash
pip install -r requirements.txt
python scripts/download_data.py          # 96 MB from Mendeley or the release mirror, SHA-256 checked
python scripts/build.py                  # star schema + data-quality rules (~6 s)
python -m pytest tests -q                # 47 tests
python scripts/run_notebooks.py          # Q1-Q4, writes outputs/findings and outputs/figures
python scripts/export_dashboard.py       # dashboard data
python -m http.server -d dashboard/web   # open http://localhost:8000
python memo/build_memo.py                # memo PDF from the findings
python scripts/draw_schema.py            # redraw docs/star_schema.svg
```

Or `make all`. For the LLM evaluation, put `GROQ_API_KEY=...` (free at console.groq.com) in a `.env` file at the
repo root, then `make eval`. `GEMINI_API_KEY` or any OpenAI-compatible endpoint (`SCDD_PROVIDER=openai` +
`OPENAI_BASE_URL`, e.g. a local Ollama model) also work; see [`genai/llm.py`](genai/llm.py).

## Repository

```
├── scripts/       download_data, build (one command), run_notebooks, export_dashboard, check_dashboard,
│                  make_demo_gif, make_pbip, validate_pbip, draw_schema
├── sql/           00_load → 01_staging → 02_dimensions → 03_fact; tests/ (15 rules); analysis/ (one file per number);
│                  questions/ (one file per business question)
├── scdd/          shared paths, KPI constants, stats helpers, chart style
├── notebooks/     Q1-Q4 (executed) + src/ (diff-friendly sources)
├── outputs/       findings/*.json (numbers the memo cites), figures/
├── dashboard/     web/ (public dashboard, GitHub Pages), powerbi/ (Power BI project), screenshots/, demo.gif
├── memo/          decision_memo.pdf (+ .md), build_memo.py
├── genai/         ask.py, prompt.md, llm.py, eval/ (questions, run_eval, results.md)
├── docs/          data_quality_log.md (generated), kpi_definitions.md (KPI dictionary), architecture.md,
│                  star_schema.svg (generated)
├── tests/         warehouse rules, business questions against the findings, schema diagram, text-to-SQL safety
│                  and scoring
└── it-spend-analysis/  an earlier, separate Power BI dashboard on IT spend (below)
```

## Also here: IT spend analysis in Power BI

[`it-spend-analysis/`](it-spend-analysis/) is an earlier, separate Power BI project, moved here from its own
repository: a two-page report on about 166,000 IT spend transactions, with a star schema of one fact table and four
dimensions, Power Query preparation and DAX measures. It shares no data or code with the supply chain analysis.

## Data and credits

DataCo Smart Supply Chain for Big Data Analysis: Constante, F., Silva, F., Pereira, A. (2019), Mendeley Data, v5,
[doi:10.17632/8gx2fvg2k6.5](https://doi.org/10.17632/8gx2fvg2k6.5), licensed CC BY 4.0. The data appears to be
synthetic (uniform shipping times, evenly rotated discount rates), which the analysis states rather than hides.
Because Mendeley refuses some networks, CI among them, the release
[data-dataco-v5](https://github.com/Ritik650/supply-chain-decision-dashboard/releases/tag/data-dataco-v5) holds an
unmodified copy of the three files under the same licence; `download_data.py` falls back to it and checks either
source against the same pinned SHA-256 hashes.
Dashboard layout started from a Google Stitch design.
