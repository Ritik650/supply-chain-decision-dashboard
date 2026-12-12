-- Question: What would the late rate be if each mode promised what it actually delivers?
-- Answer:   57.3% today. Promising First Class in 2 days brings it to 41.9%. Also promising Second Class in 4 days
--           brings it to 34.1%, with no change to how parcels move.
-- Grain:    one row per scenario.
-- Assumes:  actual shipping days stay as observed; only the promise changes.
-- Scope:    valid orders (is_valid_order), January 2015 to September 2017.
WITH w AS (
    SELECT f.actual_days, f.scheduled_days, s.shipping_mode
    FROM fact_order_items f
    JOIN dim_shipping s USING (shipping_key)
    WHERE f.is_valid_order AND f.order_date < DATE '2017-10-01'
)
SELECT 1 AS step, 'Current promises' AS scenario,
       avg(CAST(actual_days > scheduled_days AS INTEGER)) AS late_rate
FROM w
UNION ALL
SELECT 2, 'First Class promised in 2 days',
       avg(CAST(actual_days > CASE WHEN shipping_mode = 'First Class' THEN 2 ELSE scheduled_days END AS INTEGER))
FROM w
UNION ALL
SELECT 3, 'First Class in 2 days and Second Class in 4',
       avg(CAST(actual_days > CASE shipping_mode WHEN 'First Class' THEN 2 WHEN 'Second Class' THEN 4
                                                  ELSE scheduled_days END AS INTEGER))
FROM w
ORDER BY step;
