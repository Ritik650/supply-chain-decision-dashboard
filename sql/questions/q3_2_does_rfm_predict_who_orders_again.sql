-- Question: Does the RFM segment predict who orders again?
-- Answer:   No. Scored on orders before April 2017, every segment reordered at 54% to 57% in the next six months:
--           Champions 54.2%, Hibernating 55.5%. The notebook's tests agree (p = 0.45, AUC 0.49 to 0.50).
-- Decision: Don't fund RFM-targeted win-back. Run one broad offer with a randomised holdout.
-- Grain:    one row per RFM segment.
-- Method:   the scoring of q3_1, as of 1 April 2017. "Orders again" = any valid order from April to September 2017.
-- Scope:    valid orders (is_valid_order).
WITH c AS (
    SELECT customer_key,
           max(order_date)          AS last_order_date,
           count(DISTINCT order_id) AS frequency,
           sum(item_total)          AS monetary
    FROM fact_order_items
    WHERE is_valid_order AND order_date < DATE '2017-04-01'
    GROUP BY customer_key
),
scored AS (
    SELECT *,
           ntile(5) OVER (ORDER BY date_diff('day', last_order_date, DATE '2017-04-01') DESC, customer_key) AS r_score,
           ntile(5) OVER (ORDER BY frequency, customer_key)                                              AS f_score,
           ntile(5) OVER (ORDER BY monetary, customer_key)                                               AS m_score
    FROM c
),
segmented AS (
    SELECT *,
           CASE
               WHEN r_score >= 4 AND (f_score + m_score) / 2.0 >= 4   THEN 'Champions'
               WHEN r_score >= 3 AND (f_score + m_score) / 2.0 >= 3   THEN 'Loyal'
               WHEN r_score >= 4                                      THEN 'New & promising'
               WHEN r_score <= 2 AND (f_score + m_score) / 2.0 >= 3.5 THEN 'At risk'
               WHEN r_score <= 2 AND (f_score + m_score) / 2.0 < 2.5  THEN 'Hibernating'
               ELSE 'Needs attention'
           END AS rfm_segment
    FROM scored
),
next_6m AS (
    SELECT DISTINCT customer_key
    FROM fact_order_items
    WHERE is_valid_order AND order_date >= DATE '2017-04-01' AND order_date < DATE '2017-10-01'
)
SELECT s.rfm_segment,
       count(*)                                                   AS customers,
       avg(CAST(n.customer_key IS NOT NULL AS INTEGER))           AS share_ordering_next_6m,
       avg(s.monetary)                                            AS past_revenue_per_customer
FROM segmented s
LEFT JOIN next_6m n USING (customer_key)
GROUP BY s.rfm_segment
ORDER BY past_revenue_per_customer DESC;
