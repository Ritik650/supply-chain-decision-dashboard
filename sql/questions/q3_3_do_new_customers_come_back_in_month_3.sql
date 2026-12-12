-- Question: Do new customers come back three months after their first order?
-- Answer:   12.7% do: 1,553 of the 12,224 customers whose month 3 falls inside the window.
-- Grain:    one row, pooled over the monthly cohorts January 2015 to June 2017.
-- Method:   cohort = month of a customer's first valid order. Retained = a valid order in the third month after it.
-- Scope:    valid orders (is_valid_order), January 2015 to September 2017.
WITH o AS (
    SELECT DISTINCT customer_key, CAST(date_trunc('month', order_date) AS DATE) AS order_month
    FROM fact_order_items
    WHERE is_valid_order AND order_date < DATE '2017-10-01'
),
cohort AS (
    SELECT customer_key, min(order_month) AS cohort_month
    FROM o
    GROUP BY customer_key
)
SELECT count(*)                                            AS cohort_customers,
       count(m3.customer_key)                              AS active_in_month_3,
       count(m3.customer_key) / count(*)                   AS month3_retention
FROM cohort c
LEFT JOIN o AS m3
       ON m3.customer_key = c.customer_key AND m3.order_month = c.cohort_month + INTERVAL 3 MONTH
WHERE c.cohort_month <= DATE '2017-06-01';
