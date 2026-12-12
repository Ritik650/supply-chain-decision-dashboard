# Business questions

One file per business question, each a single query. Every file starts with the question, the answer in numbers,
the grain of its result and its scope, so it can be read without the notebooks. [`tests/test_questions.py`](../../tests/test_questions.py)
checks each file's numbers against the notebooks' results in [`outputs/findings/`](../../outputs/findings/), which
the README, the memo and both dashboards cite.

| # | Question | Answer | File |
|---|---|---|---|
| Q1.1 | Which shipping modes miss their promise, and by how much? | First Class is late on 100% of items, Second Class on 79.8%, Standard on 39.8%; 57.3% overall | [q1_1](q1_1_which_shipping_modes_miss_their_promise.sql) |
| Q1.2 | What would the late rate be if each mode promised what it delivers? | 57.3% today, 34.1% with First Class promised in 2 days and Second Class in 4 | [q1_2](q1_2_what_if_each_mode_promised_what_it_delivers.sql) |
| Q2.1 | Do discounts above 10% buy more volume? | No: 2.18 units a line on either side. Margin 11.8% above against 12.1% at or below | [q2_1](q2_1_do_deeper_discounts_buy_more_volume.sql) |
| Q2.2 | How much profit would capping discounts at 10% recover? | $371k a year if volume holds; it pays unless more than 42% of the capped volume is lost | [q2_2](q2_2_what_would_a_10pct_discount_cap_recover.sql) |
| Q3.1 | Who are the valuable customers? | Champions: 18.6% of customers, 29.8% of revenue | [q3_1](q3_1_who_are_the_valuable_customers.sql) |
| Q3.2 | Does the RFM segment predict who orders again? | No: every segment reordered at 54% to 57% in the next six months | [q3_2](q3_2_does_rfm_predict_who_orders_again.sql) |
| Q3.3 | Do new customers come back three months later? | 12.7% do | [q3_3](q3_3_do_new_customers_come_back_in_month_3.sql) |
| Q4.1 | How concentrated is profit across products? | The top 20% of products earn 96.1% of profit, the same as their share of revenue; 7 products earn 82.6% | [q4_1](q4_1_how_concentrated_is_profit.sql) |
| Q4.2 | Which products lose money overall? | Two small ellipticals, 8 order items between them | [q4_2](q4_2_which_products_lose_money.sql) |

The statistical tests behind these answers (p-values, Cramér's V, the discount elasticity, AUC) are in the
[notebooks](../../notebooks/). The query behind each dashboard number is in [`sql/analysis/`](../analysis/), and the
KPIs are defined, with their grain, in the [KPI dictionary](../../docs/kpi_definitions.md).

To run one after `python scripts/build.py`:

```bash
python -c "from scdd.db import q; print(q(open('sql/questions/q1_1_which_shipping_modes_miss_their_promise.sql').read()))"
```
