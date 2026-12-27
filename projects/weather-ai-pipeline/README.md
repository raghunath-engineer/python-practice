# Weather Data Pipeline + Local AI

A guided, AI-assisted learning project for a beginner data engineer. It polls public model-based current weather from Open-Meteo, validates readings, stores them in SQLite, builds SQL summaries, and optionally sends those summaries to a local Ollama model. This is a polling prototype, not a production streaming platform or a weather warning service.

## Architecture

```text
Open-Meteo API → JSON → validate and normalize → SQLite (upsert)
                                                    ↓
                                              SQL aggregates
                                                    ↓
                                         optional local Ollama
```

## Requirements

Python 3.10+; no third-party Python packages. The optional AI command needs an installed and running local Ollama server with a local model. Running the live collector needs internet; demo mode runs offline.

## Start here

1. Open Terminal in this folder.
2. Run `python3 -m unittest -v` — all nine tests should pass.
3. Run `python3 weather_pipeline.py collect --demo` — three fictional city readings are stored in SQLite.
4. Run the same command again. The primary key prevents duplicate records.
5. Run `python3 weather_pipeline.py report --demo` — see the averages and number of readings by city.
6. Run `python3 weather_pipeline.py collect` — retrieves current model-based weather data for three public city locations.
7. Run `python3 weather_pipeline.py report` — inspect the live-source statistics separately from synthetic demo data.
8. (Optional) Start the Ollama app, then run `python3 weather_pipeline.py report --ai`. The local model summarizes only SQL-produced statistics; verify the AI output against the JSON report.
9. (Optional) Run `python3 weather_pipeline.py watch --interval 900` to poll every 15 minutes while your terminal is open. Stop with Ctrl+C. It may receive the same model timestamp; the unique key replaces that reading instead of duplicating it.

## What the code does

- **Extract:** Sends a GET request to the official public weather API.
- **Transform:** Checks timestamp, units, numeric validity, and reasonable ranges; normalizes time to ISO UTC.
- **Load:** Stores city readings in SQLite with a unique key (source, city, timestamp). The batch is written only after all rows have been validated.
- **Analyze:** SQL counts readings and calculates average/min/max temperature and mean humidity. Readings are cumulative since collection began; averages are unweighted over the records collected, not daily meteorological averages.
- **Generate:** A local model optionally drafts a plain-English summary. The SQL result remains the source of truth; AI output can be incorrect.

## Validation and limitations

Nine automated unit tests (all passed on the development Mac on 27 December 2026) verify validation, duplicate prevention, updates, source separation, and simulated live/AI interfaces. The live collection and SQL report were also run successfully once during preparation. `live_sample_report.json` shows that one run, with UTC model times; it is not a real-time dashboard. AI integration was unit-tested with a mocked local API response, but actual local inference must be run on your Mac. Demo values are deliberately fictional. No claim that a forecast model reading equals an actual weather-station measurement. No guarantee of continuous uptime. Never use AI summaries for safety-critical weather decisions.

## Learning milestones

- [ ] Explain JSON, HTTP GET and ETL
- [ ] Run demo mode and inspect the output
- [ ] Explain primary key and upsert
- [ ] Fetch live data and write a new SQL query
- [ ] Run local AI and compare its claims to SQL results
- [ ] Make an independent improvement and document it
- [x] Review the tested learning starter before sharing publicly

## Data attribution

Weather data by [Open-Meteo](https://open-meteo.com/), licensed under CC BY 4.0. The free API is intended for non-commercial use; see [API documentation](https://open-meteo.com/en/docs) and [pricing/terms](https://open-meteo.com/en/pricing) before commercial use. Local inference uses [Ollama](https://docs.ollama.com/api/generate).

This is AI-assisted learning code, designed for the learner to run, understand, test, and extend. It is not evidence of independent production experience. No secrets, personal records, or user-specific locations are included.
