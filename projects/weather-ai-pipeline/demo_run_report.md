# Lab 1 — Weather Pipeline Demo

Guided demonstration verified on the development Mac; the learner's independent practice is still in progress.

## Test result

9 automated tests passed.

## Demo collection

The same 3 fictional readings were collected twice. The database keeps one row per city and timestamp.

| City | Temperature | Humidity | Records |
| --- | ---: | ---: | ---: |
| Bengaluru | 22.2 °C | 68.0% | 1 |
| Chennai | 28.1 °C | 78.0% | 1 |
| Hyderabad | 24.5 °C | 55.0% | 1 |

**Total unique records: 3 (not 6).**

The primary key (source, city, observed_at_utc) prevents duplicates.

These are synthetic practice readings, not live weather.

## What to learn

Extract: read JSON. Transform: check the values and units. Load: save them in SQLite. Report: query the database with SQL.

Interview explanation: My pipeline validates weather records and uses an upsert to avoid duplicate rows.
