-- Question: How much profit would capping discounts at 10% recover?
-- Answer:   73,106 items (44.4%) are discounted above 10%. Cutting each to 10% recovers $371k a year if volume holds,
--           and the cap still pays unless more than 42% of those items' volume is lost. The notebook's low estimate,
--           which lets volume fall with the price rise, is $240k.
-- Grain:    one row.
-- Assumes:  unit cost is fixed, so each unit of discount removed is a unit of profit. Volume holds (the upper bound).
--           A year is the window total x 12 / 33.
-- Scope:    valid orders (is_valid_order), January 2015 to September 2017.
WITH w AS (
    SELECT discount_rate, sales, profit, discount_rate > 0.10 + 1e-9 AS above_cap
    FROM fact_order_items
    WHERE is_valid_order AND order_date < DATE '2017-10-01'
)
SELECT
    count(*) FILTER (WHERE above_cap)                                        AS items_above_cap,
    items_above_cap / count(*)                                               AS share_of_items,
    sum((discount_rate - 0.10) * sales) FILTER (WHERE above_cap)             AS discount_above_cap_window,
    discount_above_cap_window * 12 / 33                                      AS profit_recovered_per_year,
    -- the share of the capped items' volume that could be lost before the cap stops paying
    discount_above_cap_window
        / (sum(profit) FILTER (WHERE above_cap) + discount_above_cap_window) AS breakeven_volume_loss
FROM w;
