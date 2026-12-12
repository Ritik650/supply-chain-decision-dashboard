-- Question: Which shipping modes miss their delivery promise, and by how much?
-- Answer:   The promise is the problem. First Class always takes 2 days against a 1-day promise, so all of its
--           items are late. Second Class takes about 4 days against 2 and is late on 79.8%. Standard Class takes
--           the same 4 days against a 4-day promise and is late on 39.8%. Overall 57.3% of items are late.
-- Decision: Re-promise First Class at 2 days and Second Class at 4 (q1_2).
-- Grain:    one row per shipping mode, then one row for all modes.
-- Scope:    valid orders (is_valid_order), January 2015 to September 2017.
-- Not here: the test that region and market add nothing once the mode is known (Cramér's V, logistic fit) is in
--           notebooks/q1_delivery.ipynb.
SELECT
    coalesce(s.shipping_mode, 'All modes')                                          AS shipping_mode,
    CASE WHEN grouping(s.shipping_mode) = 0 THEN any_value(s.promised_days) END     AS promised_days,
    avg(f.actual_days)                                                              AS avg_actual_days,
    count(*)                                                                        AS order_items,
    avg(CAST(f.is_late AS INTEGER))                                                 AS late_rate
FROM fact_order_items f
JOIN dim_shipping s USING (shipping_key)
WHERE f.is_valid_order AND f.order_date < DATE '2017-10-01'
GROUP BY GROUPING SETS ((s.shipping_mode), ())
ORDER BY grouping(s.shipping_mode), promised_days;
