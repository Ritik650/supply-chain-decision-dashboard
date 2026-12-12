# KPI dictionary

One set of definitions for the SQL, the web dashboard, the Power BI measures and the text-to-SQL prompt. Every KPI
is built on `fact_order_items`, whose grain is one row per order item, and every one excludes cancelled and
suspected-fraud orders through `is_valid_order` (see the rules below).

**How to read the grain columns.** *Built from* is the level the KPI is computed at before any rollup. *Adds up
across* says which slices can simply be summed. A KPI that does not add up must be recomputed from its parts at the
level shown: a margin for a region is that region's profit over its revenue, never an average of country margins.

## Sales and profit

| KPI | Definition | Built from | Adds up across | SQL | Power BI measure |
|---|---|---|---|---|---|
| Valid order items | Order items on valid orders | Order item | Every dimension | `count(*) WHERE is_valid_order` | `Valid Items` |
| Revenue | Order item total, net of discount, in USD | Order item | Every dimension | `sum(item_total)` | `Revenue` |
| Profit | Order item profit in USD. Negative profit stays in | Order item | Every dimension | `sum(profit)` | `Profit` |
| Profit margin % | Profit ÷ revenue | Order item, as two sums | Nothing: recompute | `sum(profit) / sum(item_total)` | `Profit Margin %` |
| Orders | Distinct orders | Order | Date, customer, geography, shipping. Not product or category: 42,574 of the 54,854 orders in the window span more than one category | `count(DISTINCT order_id)` | `Orders` |
| Avg order value | Revenue ÷ orders | Order | Nothing: recompute | `sum(item_total) / count(DISTINCT order_id)` | `Avg Order Value` |
| Customers | Distinct customers with a valid order | Customer | Customer attributes only. Not across dates, products or places | `count(DISTINCT customer_key)` | `Customers` |
| Avg units per line | Mean quantity per order item | Order item | Nothing: recompute | `avg(quantity)` | `Avg Units per Line` |

## Delivery

| KPI | Definition | Built from | Adds up across | SQL | Power BI measure |
|---|---|---|---|---|---|
| Late-delivery rate | Share of order items whose actual shipping days exceed the scheduled days. An order of three items counts three times | Order item | Nothing: recompute | `avg(is_late::INT)` | `Late Rate %` |
| On-time % | 1 − late-delivery rate, so early items count as on time | Order item | Nothing: recompute | `1 - avg(is_late::INT)` | `On-time %` |
| Avg delay days | Mean of actual − scheduled days, over late items only | Late order item | Nothing: recompute | `avg(delay_days) FILTER (WHERE is_late)` | `Avg Delay Days (late items)` |
| Avg actual shipping days | Mean actual shipping days | Order item | Nothing: recompute | `avg(actual_days)` | `Avg Actual Days` |
| Promised days | The scheduled days of a shipping mode: 0, 1, 2 or 4 | Shipping mode | Not a sum | `dim_shipping.promised_days` | `Promised Days` |

## Discounts

| KPI | Definition | Built from | Adds up across | SQL | Power BI measure |
|---|---|---|---|---|---|
| Discount spend | Order item discount in USD | Order item | Every dimension | `sum(discount)` | `Discount Spend` |
| Discount rate | The rate actually applied, discount ÷ gross sales. The source lists a 6% rate that was applied at 5.5% | Order item, as an attribute | Not a sum. Bands group items by it | `discount_rate` | Used inside the band measures |
| Discount above 10% | What a 10% cap would remove: for each item above 10%, (rate − 0.10) × gross sales | Order item | Every dimension | [`q2_2`](../sql/questions/q2_2_what_would_a_10pct_discount_cap_recover.sql) | `Discount Above 10%` |
| Profit recovered per year by a 10% cap | Discount above 10% × 12 / 33, if volume holds. The central and low estimates also let volume respond | Order item | Every dimension | [`p3_whatif_cap.sql`](../sql/analysis/p3_whatif_cap.sql) | `Profit Recovered per Year (volume holds)`, `(central)`, `(low)` |
| Break-even volume loss | The share of the capped items' volume that could be lost before the cap stops paying: recovery ÷ (their current profit + recovery) | Order item, as two sums | Nothing: recompute | [`q2_2`](../sql/questions/q2_2_what_would_a_10pct_discount_cap_recover.sql) | `Break-even Volume Loss %` |

## Customers

| KPI | Definition | Built from | Adds up across | SQL | Power BI measure |
|---|---|---|---|---|---|
| RFM segment | Six segments from recency, frequency and revenue quintiles, scored as of a date (1 October 2017 for the dashboard) | Customer, at a scoring date | Customers and revenue add up across segments | [`q3_1`](../sql/questions/q3_1_who_are_the_valuable_customers.sql) | `Segment Customer Share`, `Segment Revenue Share` |
| Next-6-month reorder share | Share of a segment's customers, scored on orders before 1 April 2017, with a valid order from April to September 2017 | Customer | Nothing: recompute | [`q3_2`](../sql/questions/q3_2_does_rfm_predict_who_orders_again.sql) | `RFM Next 6m Share` |
| Month-3 retention | Share of a monthly cohort's customers with a valid order in the third month after the cohort month. Cohort = month of a customer's first valid order. Pooled over the cohorts January 2015 to June 2017 | Customer within a cohort | Nothing: recompute | [`q3_3`](../sql/questions/q3_3_do_new_customers_come_back_in_month_3.sql) | `Month-3 Retention` |

## Products

| KPI | Definition | Built from | Adds up across | SQL | Power BI measure |
|---|---|---|---|---|---|
| Profit share of the top 20% of products | Profit of the top 20% of products ranked by profit ÷ total profit | Product, with profit summed per product first | Nothing: recompute | [`q4_1`](../sql/questions/q4_1_how_concentrated_is_profit.sql) | `Profit Share Top 20% Products` |
| A-class products | Products, ranked by profit, whose cumulative profit share before them is under 80% | Product | Not a sum | [`q4_1`](../sql/questions/q4_1_how_concentrated_is_profit.sql) | `A-class Products` |
| Loss-making products | Products whose total profit is negative | Product | Not a sum | [`q4_2`](../sql/questions/q4_2_which_products_lose_money.sql) | `Loss-making Products` |
| Loss-making line share | Share of order items with negative profit | Order item | Nothing: recompute | `avg((profit < 0)::INT)` | `Loss-making Line Share` |

## Rules behind the definitions

- **Excluded statuses.** `CANCELED` (3,692 items) and `SUSPECTED_FRAUD` (4,062) are excluded from every KPI,
  through `fact_order_items.is_valid_order`. Their `Delivery Status` is "Shipping canceled", so they never shipped.
  Pending, processing, on-hold and payment-review items count as booked revenue.
- **Negative profit stays in.** 18.7% of valid lines lose money; they are real losses, not errors.
- **Late means late against the promise.** `is_late = actual_days > scheduled_days`. On valid orders it agrees
  with the source's `Late_delivery_risk` on every row (rule T06 logs the 4,423 cancelled rows where it doesn't).
- **Analysis window.** The dashboard default, the notebooks and the memo use January 2015 – September 2017
  (33 full months). From October 2017 every order has one item, the catalogue changes and 99% of buyers are new,
  so trends and cohorts would mix two different businesses. The full range stays in the warehouse and the
  dashboard's date filter reaches it.
- **Annualising.** Per-year figures = window total × 12 / 33.
- **Currency.** The data dictionary names no currency; values are treated as USD and not converted.
