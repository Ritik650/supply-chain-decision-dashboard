-- Question: Do discounts above 10% buy more volume, or only cost margin?
-- Answer:   They buy no volume: 2.18 units a line on either side of 10%. Margin is 11.8% above 10% and 12.1% at or
--           below, a gap the notebook does not find significant (p = 0.29). Only Women's Apparel shows a real gap.
-- Decision: Cap discounts at 10% (q2_2).
-- Grain:    one row for each side of the 10% line.
-- Scope:    valid orders (is_valid_order), January 2015 to September 2017. The rate is the one actually applied.
-- Not here: the within-product elasticity, the margin test and the per-category tests are in
--           notebooks/q2_discounts.ipynb.
SELECT
    CASE WHEN f.discount_rate > 0.10 + 1e-9 THEN 'Above 10%' ELSE 'At or below 10%' END AS discount_side,
    count(*)                                                                         AS order_items,
    avg(f.quantity)                                                                  AS units_per_line,
    sum(f.profit) / sum(f.item_total)                                                AS profit_margin,
    sum(f.discount)                                                                  AS discount_spend
FROM fact_order_items f
WHERE f.is_valid_order AND f.order_date < DATE '2017-10-01'
GROUP BY 1
ORDER BY min(f.discount_rate);
