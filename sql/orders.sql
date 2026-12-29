-- Order lines and reviews both have multiple rows per order. Reduce them separately.
CREATE TEMP TABLE item_counts AS
SELECT order_id, count(*) AS items
FROM items GROUP BY order_id;
CREATE UNIQUE INDEX ix_items ON item_counts(order_id);

CREATE TEMP TABLE latest AS
WITH ranked AS (
    SELECT order_id, score, answered, count(*) OVER (PARTITION BY order_id) AS review_count,
           row_number() OVER (
              PARTITION BY order_id ORDER BY answered DESC, review_id DESC, score DESC
           ) AS position
    FROM reviews
)
SELECT order_id, score, answered, review_count FROM ranked WHERE position = 1;
CREATE UNIQUE INDEX ix_latest ON latest(order_id);

CREATE TEMP TABLE facts AS
SELECT o.order_id, c.state, i.items, r.score, r.answered, r.review_count,
       strftime('%Y', o.purchased) || '-Q' ||
         (1 + (CAST(strftime('%m', o.purchased) AS INTEGER) - 1) / 3) AS quarter,
       CASE WHEN i.items = 1 THEN 'single' ELSE 'multi' END AS basket,
       o.delivered, o.promised,
       CAST(julianday(date(o.delivered)) - julianday(date(o.promised)) AS INTEGER) AS delay,
       o.delivered > o.promised AS late_by_timestamp,
       r.answered >= o.delivered AS answered_after
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
JOIN item_counts AS i ON i.order_id = o.order_id
LEFT JOIN latest AS r ON r.order_id = o.order_id
WHERE o.status = 'delivered'
  AND date(o.delivered) IS NOT NULL AND date(o.promised) IS NOT NULL
  AND o.delivered >= o.purchased;

-- This fails immediately if a new join accidentally changes the order grain.
CREATE UNIQUE INDEX ix_facts ON facts(order_id);

CREATE TEMP VIEW scored AS
SELECT *, CASE
            WHEN delay <= 0 THEN 0
            WHEN delay <= 3 THEN 1
            WHEN delay <= 7 THEN 2
            ELSE 3
          END AS band
FROM facts WHERE score IS NOT NULL;
