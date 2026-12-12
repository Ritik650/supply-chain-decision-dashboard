-- Question: Which products lose money overall?
-- Answer:   Two small ones, both ellipticals: SOLE E25 (2 items, -$2,520) and SOLE E35 (6 items, -$724). The 18.7%
--           of order lines that lose money are spread evenly across products, so they are not a product problem.
-- Grain:    one row per loss-making product.
-- Scope:    valid orders (is_valid_order), January 2015 to September 2017.
-- Not here: the test that loss-making lines are spread evenly (Cramér's V <= 0.02) is in notebooks/q4_products.ipynb.
SELECT p.product_name,
       p.category_name,
       count(*)          AS order_items,
       sum(f.item_total) AS revenue,
       sum(f.profit)     AS profit
FROM fact_order_items f
JOIN dim_product p USING (product_key)
WHERE f.is_valid_order AND f.order_date < DATE '2017-10-01'
GROUP BY p.product_name, p.category_name
HAVING sum(f.profit) < 0
ORDER BY profit;
