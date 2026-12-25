import sqlite3
import tempfile
import unittest
from pathlib import Path

from etl import BASE, clean_order, extract, run, transform


class SalesETLTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = self.root / "sales.sqlite"
        self.out = self.root / "output"

    def tearDown(self):
        self.tmp.cleanup()

    def test_sample_totals(self):
        result = run(BASE / "data/orders.csv", self.db, self.out)
        self.assertEqual(result["source_rows"], 10)
        self.assertEqual(result["accepted_rows"], 6)
        self.assertEqual(result["rejected_rows"], 4)
        self.assertEqual(result["units_sold"], 19)
        self.assertEqual(result["revenue_inr"], "3607.49")
        self.assertTrue((self.out / "sales_by_city.csv").exists())

    def test_rerun_is_idempotent(self):
        first = run(BASE / "data/orders.csv", self.db, self.out)
        second = run(BASE / "data/orders.csv", self.db, self.out)
        self.assertEqual(first, second)
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM sales_orders").fetchone()[0], 6)

    def test_exact_money_and_whitespace(self):
        row = {"order_id": " X1 ", "order_date": "2026-12-01", "product": " Pen ",
               "quantity": "3", "unit_price": "0.10", "city": " hyderabad "}
        self.assertEqual(clean_order(row), ("X1", "2026-12-01", "Pen", 3, 10, "Hyderabad"))

    def test_reject_bad_price(self):
        row = {"order_id": "X1", "order_date": "2026-12-01", "product": "Pen",
               "quantity": "3", "unit_price": "1.001", "city": "Hyderabad"}
        with self.assertRaisesRegex(ValueError, "invalid unit_price"):
            clean_order(row)
        row["unit_price"] = "NaN"
        with self.assertRaises(ValueError):
            clean_order(row)

    def test_conflicting_duplicate(self):
        row = {"order_id": "X1", "order_date": "2026-12-01", "product": "Pen",
               "quantity": "3", "unit_price": "1.00", "city": "Hyderabad"}
        accepted, rejects = transform([(2, row), (3, {**row, "quantity": "4"})])
        self.assertEqual(len(accepted), 1)
        self.assertEqual(rejects[0]["reason"], "conflicting order_id")

    def test_bad_header_does_not_replace_database(self):
        run(BASE / "data/orders.csv", self.db, self.out)
        bad = self.root / "bad.csv"
        bad.write_text("order_id,quantity\nA,2\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "CSV header"):
            run(bad, self.db, self.out)
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM sales_orders").fetchone()[0], 6)

    def test_no_valid_rows_does_not_wipe_snapshot(self):
        run(BASE / "data/orders.csv", self.db, self.out)
        bad = self.root / "bad.csv"
        bad.write_text("order_id,order_date,product,quantity,unit_price,city\n"
                       "X1,2026-12-01,Pen,0,1.00,Hyderabad\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "No valid orders"):
            run(bad, self.db, self.out)
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM sales_orders").fetchone()[0], 6)


if __name__ == "__main__":
    unittest.main()
