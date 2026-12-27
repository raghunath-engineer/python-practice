"""Learning project: periodically collect model-based weather, store it, and report it."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sqlite3
import sys
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CITIES = {"Hyderabad": (17.385, 78.487), "Bengaluru": (12.972, 77.594), "Chennai": (13.083, 80.271)}
VARIABLES = ("temperature_2m", "relative_humidity_2m", "wind_speed_10m")
API = "https://api.open-meteo.com/v1/forecast"
DB = Path("weather.sqlite3")
MODEL = "qwen3.5:4b-q4_K_M"


def json_request(url, payload=None, timeout=20):
    request = Request(url, data=None if payload is None else json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json", "User-Agent": "WeatherLearningProject/1.0"})
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)


def extract(city):
    lat, lon = CITIES[city]
    query = urlencode({"latitude": lat, "longitude": lon, "current": ",".join(VARIABLES),
                       "timezone": "GMT", "temperature_unit": "celsius", "wind_speed_unit": "kmh"})
    return json_request(f"{API}?{query}")


def transform(city, payload, source):
    """Validate the API contract. Reject missing/non-finite values and invalid humidity."""
    current = payload["current"]
    units = payload["current_units"]
    expected = ("°C", "%", "km/h")
    if any(units.get(key) != unit for key, unit in zip(VARIABLES, expected)):
        raise ValueError("Unexpected weather units")
    if payload.get("utc_offset_seconds") != 0:
        raise ValueError("Expected UTC timestamps")
    stamp = datetime.fromisoformat(current["time"])
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    if stamp.utcoffset().total_seconds() != 0:
        raise ValueError("Timestamp is not UTC")
    numbers = [current[key] for key in VARIABLES]
    if any(isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n)
           for n in numbers):
        raise ValueError("Non-numeric or missing weather value")
    temp, humidity, wind = numbers
    if not -90 <= temp <= 65 or not 0 <= humidity <= 100 or not 0 <= wind <= 500:
        raise ValueError("Weather value outside sanity bounds")
    return (source, city, stamp.isoformat(), temp, humidity, wind)


def init_db(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS weather (
      source TEXT NOT NULL, city TEXT NOT NULL, observed_at_utc TEXT NOT NULL,
      temperature_c REAL NOT NULL, humidity_pct REAL NOT NULL, wind_kmh REAL NOT NULL,
      PRIMARY KEY (source, city, observed_at_utc)
    )""")


def load(conn, rows):
    init_db(conn)
    with conn:
        conn.executemany("""INSERT INTO weather VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (source, city, observed_at_utc) DO UPDATE SET
            temperature_c=excluded.temperature_c, humidity_pct=excluded.humidity_pct,
            wind_kmh=excluded.wind_kmh""", rows)


def collect(conn, demo=False):
    if demo:
        fixture = json.loads((Path(__file__).parent / "demo_weather.json").read_text())
        rows = [transform(city, payload, "synthetic_demo") for city, payload in fixture.items()]
    else:
        rows = [transform(city, extract(city), "open_meteo") for city in CITIES]
    load(conn, rows)
    return rows


def report(conn, demo=False):
    init_db(conn)
    source = "synthetic_demo" if demo else "open_meteo"
    rows = conn.execute("""SELECT city, COUNT(*) AS readings,
        ROUND(AVG(temperature_c), 1) AS mean_temperature_c,
        ROUND(MIN(temperature_c), 1) AS min_temperature_c,
        ROUND(MAX(temperature_c), 1) AS max_temperature_c,
        ROUND(AVG(humidity_pct), 1) AS mean_humidity_pct,
        MAX(observed_at_utc) AS latest_model_time_utc
        FROM weather WHERE source=? GROUP BY city ORDER BY city""", (source,))
    fields = [f[0] for f in rows.description]
    return {"source": source, "rows": [dict(zip(fields, row)) for row in rows]}


def ai_summary(stats, model=MODEL):
    if not stats["rows"]:
        raise ValueError("No data to summarize; run collect first")
    prompt = ("Summarize the supplied weather statistics in three short bullets. "
              "Use only the numbers provided. Do not infer causes, forecasts or safety advice. "
              "Explicitly state the source; synthetic_demo means fictional practice data. "
              "The values are model-based readings, not measured station observations.\n"
              + json.dumps(stats))
    result = json_request("http://127.0.0.1:11434/api/generate",
                          {"model": model, "prompt": prompt, "stream": False}, timeout=120)
    summary = result.get("response")
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("Local model returned no summary")
    return summary.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DB, help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)
    once = sub.add_parser("collect")
    once.add_argument("--demo", action="store_true")
    rep = sub.add_parser("report")
    rep.add_argument("--demo", action="store_true")
    rep.add_argument("--ai", action="store_true", help="Optional local Ollama summary")
    rep.add_argument("--model", default=MODEL)
    watch = sub.add_parser("watch")
    watch.add_argument("--interval", type=int, default=900, help="Seconds between collections; minimum 60")
    args = parser.parse_args()
    if args.command == "watch" and args.interval < 60:
        parser.error("interval must be at least 60 seconds")
    try:
        with sqlite3.connect(args.db) as conn:
            if args.command == "report":
                stats = report(conn, args.demo)
                print(json.dumps(stats, indent=2))
                if args.ai:
                    print("\nAI draft (verify against SQL report):\n" + ai_summary(stats, args.model))
            elif args.command == "collect":
                rows = collect(conn, args.demo)
                print(f"Upserted {len(rows)} {rows[0][0]} city readings.")
            else:
                while True:
                    try:
                        rows = collect(conn)
                        print(f"{datetime.now(timezone.utc).isoformat()}: upserted {len(rows)} readings", flush=True)
                    except (URLError, TimeoutError, ValueError, KeyError, OSError) as exc:
                        print(f"Collection failed; no partial batch saved: {exc}", file=sys.stderr, flush=True)
                    time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    except (URLError, TimeoutError, ValueError, KeyError, OSError, sqlite3.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
