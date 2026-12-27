import json
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

import weather_pipeline as w


class WeatherTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.payload = json.loads((Path(__file__).parent / "demo_weather.json").read_text())["Hyderabad"]

    def tearDown(self):
        self.conn.close()

    def test_transform(self):
        row = w.transform("Hyderabad", self.payload, "synthetic_demo")
        self.assertEqual(row, ("synthetic_demo", "Hyderabad", "2026-01-01T06:00:00+00:00", 24.5, 55, 9.2))

    def test_bad_humidity(self):
        self.payload["current"]["relative_humidity_2m"] = 101
        with self.assertRaises(ValueError):
            w.transform("Hyderabad", self.payload, "synthetic_demo")

    def test_null_rejected(self):
        self.payload["current"]["temperature_2m"] = None
        with self.assertRaises(ValueError):
            w.transform("Hyderabad", self.payload, "synthetic_demo")

    def test_wrong_units(self):
        self.payload["current_units"]["temperature_2m"] = "°F"
        with self.assertRaises(ValueError):
            w.transform("Hyderabad", self.payload, "synthetic_demo")

    def test_duplicate_batch(self):
        w.collect(self.conn, True)
        w.collect(self.conn, True)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM weather").fetchone()[0], 3)

    def test_update_same_time(self):
        row = w.transform("Hyderabad", self.payload, "synthetic_demo")
        w.load(self.conn, [row])
        modified = (*row[:3], 25.1, *row[4:])
        w.load(self.conn, [modified])
        self.assertEqual(self.conn.execute("SELECT temperature_c FROM weather").fetchall(), [(25.1,)])

    def test_report_separates_demo(self):
        w.collect(self.conn, True)
        stats = w.report(self.conn, True)
        self.assertEqual(len(stats["rows"]), 3)
        self.assertEqual(stats["rows"][-1]["mean_temperature_c"], 24.5)
        self.assertEqual(w.report(self.conn)["rows"], [])

    @patch("weather_pipeline.extract")
    def test_live_mock(self, extract):
        extract.side_effect = [self.payload] * 3
        w.collect(self.conn)
        self.assertEqual(len(w.report(self.conn)["rows"]), 3)
        self.assertEqual(w.report(self.conn, True)["rows"], [])

    @patch("weather_pipeline.json_request")
    def test_ai_adapter(self, request):
        w.collect(self.conn, True)
        request.return_value = {"response": "Synthetic demo: three city readings."}
        self.assertEqual(w.ai_summary(w.report(self.conn, True)), "Synthetic demo: three city readings.")
        self.assertEqual(request.call_args.args[0], "http://127.0.0.1:11434/api/generate")
        self.assertFalse(request.call_args.args[1]["stream"])

if __name__ == "__main__":
    unittest.main()
