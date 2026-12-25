"""Small reproducible CSV-to-SQLite sales pipeline (learning project)."""

import argparse
import csv
import json
import sqlite3
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

BASE = Path(__file__).resolve().parent
FIELDS = ("order_id", "order_date", "product", "quantity", "unit_price", "city")

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS sales_orders (
    order_id TEXT PRIMARY KEY,
    order_date TEXT NOT NULL,
    product TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_paise INTEGER NOT NULL CHECK (unit_price_paise > 0),
    city TEXT NOT NULL
)
"""
INSERT_ORDER = """
INSERT INTO sales_orders
(order_id, order_date, product, quantity, unit_price_paise, city)
VALUES (?, ?, ?, ?, ?, ?)
"""


def extract(source):
    """Read CSV records; fail on missing columns before modifying any output."""
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("CSV header must be: " + ", ".join(FIELDS))
        return list(enumerate(reader, start=2))


def clean_order(row):
    """Validate one record and return the database columns in correct order."""
    if None in row or any(row.get(field) is None for field in FIELDS):
        raise ValueError("wrong number of columns")
    order_id, order_date, product, quantity, price, city = (
        row[field].strip() for field in FIELDS
    )
    if not order_id or not product or not city:
        raise ValueError("missing order_id, product or city")
    try:
        if date.fromisoformat(order_date).isoformat() != order_date:
            raise ValueError
    except ValueError:
        raise ValueError("invalid order_date; expected YYYY-MM-DD") from None
    try:
        quantity = int(quantity)
    except ValueError:
        raise ValueError("quantity is not an integer") from None
    if not 1 <= quantity <= 100_000:
        raise ValueError("quantity must be between 1 and 100000")
    try:
        price = Decimal(price)
        if not price.is_finite() or not Decimal("0.01") <= price <= Decimal("1000000"):
            raise ValueError
        paise = price * 100
        if paise != paise.to_integral_value():
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError("invalid unit_price; positive INR with at most two decimals") from None
    return order_id, order_date, product, quantity, int(paise), city.title()


def transform(records):
    """Keep the first valid order for each ID; record a reason for rejected rows."""
    accepted = {}
    rejected = []
    for row_number, row in records:
        try:
            order = clean_order(row)
            previous = accepted.get(order[0])
            if previous is not None:
                reason = "duplicate order_id" if previous == order else "conflicting order_id"
                raise ValueError(reason)
            accepted[order[0]] = order
        except ValueError as error:
            rejected.append({
                "source_row": row_number,
                "order_id": (row.get("order_id") or "").strip(),
                "reason": str(error),
            })
    return list(accepted.values()), rejected


def load_snapshot(db_path, accepted):
    """Replace this demo's sales_orders table in a single transaction."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(CREATE_TABLE)
        conn.execute("DELETE FROM sales_orders")
        conn.executemany(INSERT_ORDER, accepted)


def analytics(db_path):
    """Calculate totals and city revenue using SQL, not hard-coded figures."""
    with sqlite3.connect(db_path) as conn:
        count, units, revenue = conn.execute("""
            SELECT COUNT(*), COALESCE(SUM(quantity), 0),
                   COALESCE(SUM(quantity * unit_price_paise), 0)
            FROM sales_orders
        """).fetchone()
        cities = conn.execute("""
            SELECT city, COUNT(*), SUM(quantity * unit_price_paise)
            FROM sales_orders
            GROUP BY city ORDER BY 3 DESC, city
        """).fetchall()
    return count, units, revenue, cities


def inr(paise):
    return f"{Decimal(paise) / 100:.2f}"


def run(source, db_path, output_dir):
    source, db_path, output_dir = map(Path, (source, db_path, output_dir))
    records = extract(source)
    accepted, rejected = transform(records)
    # An empty or wholly invalid file must not wipe an existing snapshot.
    if not accepted:
        raise ValueError("No valid orders; existing database was not replaced")
    load_snapshot(db_path, accepted)
    count, units, total, cities = analytics(db_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "rejected_orders.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["source_row", "order_id", "reason"])
        writer.writeheader()
        writer.writerows(rejected)
    with (output_dir / "sales_by_city.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["city", "orders", "revenue_inr"])
        writer.writerows((city, orders, inr(revenue)) for city, orders, revenue in cities)
    summary = {
        "source_rows": len(records),
        "accepted_rows": count,
        "rejected_rows": len(rejected),
        "rejection_reasons": dict(sorted(Counter(row["reason"] for row in rejected).items())),
        "units_sold": units,
        "revenue_inr": inr(total),
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=BASE / "data/orders.csv")
    parser.add_argument("--db", type=Path, default=BASE / "output/sales.sqlite")
    parser.add_argument("--output", type=Path, default=BASE / "output")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.input, args.db, args.output), indent=2))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"ETL failed: {error}\n")


if __name__ == "__main__":
    main()
