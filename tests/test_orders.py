import sqlite3
import unittest
from analyze import analyze, load

PROMISED = "2018-02-10 00:00:00"
DUE = "2018-02-10 11:00:00"
LATE = "2018-02-11 11:00:00"
AFTER = "2018-02-17 20:00:00"
BEFORE = "2018-02-07 08:00:00"


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.raw = {k: [] for k in ("orders", "items", "customers", "reviews")}

    def add(self, delivered, score=5, state="SP", items=1, answered=AFTER, status="delivered"):
        key = str(len(self.raw["orders"]))
        self.raw["orders"].append((key, key, status, "2018-02-01 13:00:00", delivered, PROMISED))
        self.raw["customers"].append((key, state))
        self.raw["items"].extend((key, i+1) for i in range(items))
        if score:
            self.raw["reviews"].append((key, key, score, answered))
        return key

    def run_case(self):
        load(self.conn, self.raw)
        return analyze(self.conn)

    @staticmethod
    def summary(result, timing="all", threshold=2, basket="all"):
        return next(r for r in result["summary"] if r["basket"] == basket
                    and r["timing"] == timing and r["threshold"] == threshold)

    def test_calendar_not_midnight(self):
        self.add(DUE)
        self.add(LATE)
        out = self.run_case()["audit"][0]
        self.assertEqual((out["late_timestamp"], out["late_calendar"], out["due_day"]), (2, 1, 1))

    def test_duplicate_reviews_and_multiple_items(self):
        k = self.add(DUE, 5, items=3)
        self.raw["reviews"].append(("old", k, 1, BEFORE))
        result = self.run_case()
        self.assertEqual(result["audit"][0]["naive_join_rows"], 6)
        r = self.summary(result, basket="multi")
        self.assertEqual((r["on_count"], r["on_low"]), (1, 0))

    def test_review_timing_and_threshold(self):
        self.add(LATE, 1, answered=BEFORE)
        self.add(LATE, 2)
        self.add(DUE, 5)
        result = self.run_case()
        self.assertEqual(self.summary(result)["late_low"], 2)
        self.assertEqual(self.summary(result, timing="after")["late_low"], 1)
        self.assertEqual(self.summary(result, timing="after", threshold=1)["late_low"], 0)

    def test_missing_reviews_dates_and_cancelled_orders(self):
        self.add(DUE, 5)
        self.add(LATE, None)
        self.add(None)
        self.add(DUE, 1, status="canceled")
        a = self.run_case()["audit"][0]
        self.assertEqual((a["total_orders"], a["valid_deliveries"], a["reviewed"]), (4, 2, 1))

    def test_delay_bands(self):
        for d in (10, 11, 13, 14, 17, 18):
            self.add(f"2018-02-{d} 11:00:00")
        rows = [r for r in self.run_case()["bands"] if r["threshold"] == 2 and r["basket"] == r["timing"] == "all"]
        self.assertEqual([r["orders"] for r in rows], [1, 2, 2, 1])

    def test_standardization_weights_by_late_orders(self):
        for i in range(5):
            self.add(DUE, 1, "SP")
            self.add(LATE, 5, "SP")
            self.add(DUE, 5, "RJ")
        for i in range(15):
            self.add(LATE, 1, "RJ")
        self.add(LATE, 1, "MG")  # no matched controls
        r = self.summary(self.run_case())
        self.assertEqual((r["matched_cells"], r["matched_late"]), (2, 20))
        self.assertEqual((r["std_late_pct"], r["std_on_pct"]), (75, 25))

    def test_no_comparable_cell_does_not_report_zero(self):
        self.add(DUE)
        self.add(LATE)
        r = self.summary(self.run_case())
        self.assertIsNone(r["std_late_pct"])
        self.assertIsNone(r["std_on_pct"])
