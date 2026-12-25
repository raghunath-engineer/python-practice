# Sales Data ETL Pipeline

A guided, AI-assisted learning project for entry-level data engineering. It demonstrates a complete batch pipeline on a small, entirely synthetic retail sales dataset. It is a practice project, not a production system or a claim of professional experience.

## Overview

The pipeline reads a CSV, cleans and validates each order, rejects bad records with a reason, and loads valid orders into a SQLite database. SQL queries turn the database into useful summary reports.

```text
Synthetic CSV
     |
     v
 EXTRACT (csv.DictReader)
     |
     v
 TRANSFORM (validate, clean, deduplicate) -----> rejected_orders.csv
     |
     v
 LOAD (SQLite transaction)
     |
     v
 SQL REPORTS (GROUP BY, SUM, COUNT) ------------> summary.json + sales_by_city.csv
```

### Skills practiced

- Python functions, file handling, error handling, dictionaries, and command-line arguments
- Data quality: valid dates, positive quantities, money precision, non-empty values, and duplicate order IDs
- SQLite relational database, primary keys, transaction, parameterized insert, and SQL aggregation
- Reproducible runs and unit testing

## Quick start

Prerequisite: Python 3.10 or newer. No third-party libraries or accounts are needed.

```bash
git clone https://github.com/raghunath-engineer/python-practice.git
cd python-practice/projects/sales-etl
python3 etl.py
python3 -m unittest discover -v
```

If the repository is already cloned, start with `cd projects/sales-etl` from its root.

The script creates the `output/` folder locally. It is ignored by Git, so generated reports and databases stay out of the published repository.

| Output | Purpose |
| --- | --- |
| `sales.sqlite` | Cleaned sales orders in the database |
| `summary.json` | Input/accepted/rejected counts, total units, and exact revenue |
| `rejected_orders.csv` | Bad or duplicate records, with CSV row numbers and reasons |
| `sales_by_city.csv` | Revenue and order count by city |

Optional: if the SQLite command-line tool is installed, run the included analytics queries:

```bash
sqlite3 -header -column output/sales.sqlite < queries.sql
```

## Sample results

The provided sample includes six valid orders and four intentionally invalid or duplicate records.

| Metric | Verified result |
| --- | ---: |
| Source rows | 10 |
| Accepted orders | 6 |
| Rejected rows | 4 |
| Units sold | 19 |
| Total revenue | INR 3,607.49 |

| City | Orders | Revenue (INR) |
| --- | ---: | ---: |
| Chennai | 1 | 1,497.00 |
| Hyderabad | 3 | 1,261.49 |
| Bengaluru | 1 | 699.00 |
| Vijayawada | 1 | 150.00 |

One exact duplicate, one negative quantity, one invalid date, and one missing product are rejected. The data is fictional; no customer or business records appear here.

## Database design

The `sales_orders` table stores `order_id` (primary key), `order_date`, `product`, `quantity`, `unit_price_paise`, and `city`. Total sales revenue is computed in SQL as `SUM(quantity * unit_price_paise)`. Currency is stored as integer paise (100 paise = 1 INR) to avoid floating-point rounding errors.

The pipeline treats its input as a complete snapshot, not an incremental feed. On each successful run it replaces only the demo table in one database transaction, so rerunning the same input does not duplicate orders. The first valid occurrence of an ID wins; subsequent exact or conflicting duplicates are reported. If no row is valid, or the CSV header is wrong, the old snapshot is preserved. Keep the default database separate from any production database.

## Tests

Seven automated tests cover verified sample totals, repeat runs, precise currency, whitespace cleanup, invalid prices, conflicting duplicate orders, and safeguards against replacing a database with an invalid file.

## Learn it yourself

1. Open `data/orders.csv` and identify the four rejected rows.
2. Read `extract()`, `transform()`, and `load_snapshot()` in `etl.py`.
3. Explain why a primary key prevents duplicate orders and why money is stored as paise.
4. Add a new valid order to a copy of the CSV and run the pipeline with `--input` pointing to that copy. Before running it, predict the new revenue.
5. Write a SQL query to find the product with the most units sold, then compare with `queries.sql`.

Next extensions: add an incremental-load strategy, joins to a product dimension, larger datasets and orchestration. This version intentionally stays small and understandable.
