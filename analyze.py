"""Olist: delivery date quality, order-level review rates and a sensitivity analysis."""
import csv
import sqlite3
from itertools import product

from source import ROOT, input_rows

SCHEMA = """
CREATE TABLE orders(order_id TEXT PRIMARY KEY, customer_id TEXT, status TEXT,
                    purchased TEXT, delivered TEXT, promised TEXT);
CREATE TABLE customers(customer_id TEXT PRIMARY KEY, state TEXT NOT NULL);
CREATE TABLE items(order_id TEXT, item_no INTEGER, PRIMARY KEY(order_id, item_no));
CREATE TABLE reviews(review_id TEXT, order_id TEXT,
                     score INTEGER NOT NULL CHECK(score BETWEEN 1 AND 5), answered TEXT);
"""
FIELDS = {
    "orders": ("order_id", "customer_id", "order_status", "order_purchase_timestamp",
               "order_delivered_customer_date", "order_estimated_delivery_date"),
    "customers": ("customer_id", "customer_state"),
    "items": ("order_id", "order_item_id"),
    "reviews": ("review_id", "order_id", "review_score", "review_answer_timestamp"),
}
BANDS = """
SELECT band, count(*) AS orders, sum(score <= :threshold) AS low,
       round(100.0 * avg(score <= :threshold), 6) AS low_pct
FROM scored
WHERE (:basket = 'all' OR basket = :basket)
  AND (:timing = 'all' OR answered_after = 1)
GROUP BY band ORDER BY band
"""
AUDIT = """
SELECT (SELECT count(*) FROM orders) AS total_orders,
       (SELECT count(*) FROM customers) AS customers,
       (SELECT count(*) FROM items) AS item_rows,
       (SELECT count(*) FROM reviews) AS review_rows,
       (SELECT count(*) FROM orders WHERE status='delivered') AS delivered_status,
       count(*) AS valid_deliveries,
       sum(delay > 0) AS late_calendar,
       sum(late_by_timestamp) AS late_timestamp,
       sum(late_by_timestamp AND delay = 0) AS due_day,
       count(score) AS reviewed,
       sum(answered_after) AS answered_after,
       sum(review_count > 1) AS multiple_reviews,
       sum(items * coalesce(review_count, 0)) AS naive_join_rows
FROM facts
"""


def query(name):
    return (ROOT / "sql" / name).read_text(encoding="utf8")


def load(conn, inputs):
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    for name, fields in FIELDS.items():
        marks = ",".join("?" for _ in fields)
        conn.executemany(f"INSERT INTO {name} VALUES ({marks})", inputs[name])
    conn.executescript(query("orders.sql"))


def analyze(conn):
    audit = dict(conn.execute(AUDIT).fetchone())
    if not (0 < audit["reviewed"] <= audit["valid_deliveries"] <= audit["delivered_status"]):
        raise ValueError("Check order cardinalities.")
    if audit["late_timestamp"] != audit["late_calendar"] + audit["due_day"]:
        raise ValueError("Timestamp reconciliation failed.")
    summary, bands = [], []
    metrics = query("metrics.sql")
    for basket, timing, threshold in product(("all", "single", "multi"), ("all", "after"), (1, 2)):
        params = dict(basket=basket, timing=timing, threshold=threshold)
        result = dict(conn.execute(metrics, params).fetchone())
        if result["on_count"] is None:
            continue
        detail = [dict(row) for row in conn.execute(BANDS, params)]
        for k in ("on", "late"):
            rows = [r for r in detail if (r["band"] == 0) == (k == "on")]
            if (sum(r["orders"] for r in rows) != result[k+"_count"] or
                    sum(r["low"] for r in rows) != result[k+"_low"]):
                raise ValueError("Bands must reconcile to the order totals.")
        summary.append({**params, **{k: round(v, 6) if isinstance(v, float) else v
                                    for k, v in result.items()}})
        bands.extend({**params, **r} for r in detail)
    return {"summary": summary, "bands": bands, "audit": [audit]}


def main():
    db = sqlite3.connect(":memory:")
    try:
        load(db, {key: input_rows(key, fields) for key, fields in FIELDS.items()})
        result = analyze(db)
    finally:
        db.close()
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    for name, rows in result.items():
        with (out / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print(result["audit"][0])
    print(next(row for row in result["summary"]
               if row["basket"] == row["timing"] == "all" and row["threshold"] == 2))


if __name__ == "__main__":
    main()
