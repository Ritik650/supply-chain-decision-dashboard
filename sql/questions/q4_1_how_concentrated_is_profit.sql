-- Question: How concentrated is profit across products, and is it more concentrated than revenue?
-- Answer:   Profit is exactly as concentrated as revenue. The top 20% of products earn 96.1% of profit and the top
--           20% by revenue take 96.1% of revenue. 7 products earn 82.6% of profit. Only 2 products lose money.
-- Decision: No delisting case. Run the discount-cap test on the 7 A-class products first.
-- Grain:    one row.
-- Method:   products ranked by profit. A class = products whose cumulative profit share is under 80% before them.
-- Scope:    valid orders (is_valid_order), January 2015 to September 2017.
WITH prod AS (
    SELECT product_key, sum(item_total) AS revenue, sum(profit) AS profit
    FROM fact_order_items
    WHERE is_valid_order AND order_date < DATE '2017-10-01'
    GROUP BY product_key
),
ranked AS (
    SELECT *,
           row_number() OVER (ORDER BY profit DESC)                                                 AS profit_rank,
           row_number() OVER (ORDER BY revenue DESC)                                                AS revenue_rank,
           CAST(ceil(0.2 * count(*) OVER ()) AS INTEGER)                                            AS top_n,
           (sum(profit) OVER (ORDER BY profit DESC ROWS UNBOUNDED PRECEDING) - profit) / sum(profit) OVER () AS profit_share_before
    FROM prod
)
SELECT
    count(*)                                                          AS products,
    any_value(top_n)                                                  AS top_20pct_products,
    sum(profit) FILTER (WHERE profit_rank <= top_n) / sum(profit)     AS top_20pct_profit_share,
    sum(revenue) FILTER (WHERE revenue_rank <= top_n) / sum(revenue)  AS top_20pct_revenue_share,
    count(*) FILTER (WHERE profit_share_before < 0.80)                AS a_class_products,
    sum(profit) FILTER (WHERE profit_share_before < 0.80) / sum(profit) AS a_class_profit_share,
    count(*) FILTER (WHERE profit < 0)                                AS loss_making_products
FROM ranked;
