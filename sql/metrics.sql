-- Direct standardization. Use the mix of delayed orders as the reference population.
-- Restrict the comparison to cells with >= 5 observations in each arm.
WITH cells AS (
    SELECT state, quarter, basket,
           sum(delay > 0) AS n_late,
           sum(delay <= 0) AS n_on,
           sum(delay > 0 AND score <= :threshold) AS low_late,
           sum(delay <= 0 AND score <= :threshold) AS low_on
    FROM scored
    WHERE (:basket = 'all' OR basket = :basket)
      AND (:timing = 'all' OR answered_after = 1)
    GROUP BY state, quarter, basket
),
overlap AS (
    SELECT *, n_late >= 5 AND n_on >= 5 AS kept FROM cells
)
SELECT sum(n_on) AS on_count, sum(low_on) AS on_low,
       sum(n_late) AS late_count, sum(low_late) AS late_low,
       sum(kept) AS matched_cells,
       sum(n_late * kept) AS matched_late,
       sum(n_on * kept) AS matched_on,
       100.0 * sum(low_late * kept) / nullif(sum(n_late * kept), 0) AS std_late_pct,
       100.0 * sum(CASE WHEN kept THEN 1.0 * n_late * low_on / n_on ELSE 0 END)
             / nullif(sum(n_late * kept), 0) AS std_on_pct
FROM overlap;
