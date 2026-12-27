# Python Practice

A growing collection of Python exercises and small utilities focused on practical programming fundamentals.

## Featured projects

- [Live Weather Data Pipeline + Local AI](projects/weather-ai-pipeline) — guided polling ETL project with public Open-Meteo weather, SQLite, SQL reports, nine tests, and an optional local AI adapter.

- [Sales Data ETL Pipeline](projects/sales-etl) — guided Python and SQLite batch ETL example with synthetic data, SQL reports, data-quality checks, and tests.
- SHA-256 Hash Generator — foundational Python utility documented below.

## SHA-256 Hash Generator

`hashing_sha256.py` accepts text, encodes it as UTF-8, computes a SHA-256 digest using the Python standard library, and prints the hexadecimal result and its length.

### Requirements

- Python 3
- No third-party packages required

### Run locally

```bash
git clone https://github.com/raghunath-engineer/python-practice.git
cd python-practice
python3 hashing_sha256.py
```

### Example

```text
Enter your text: hello

Original text: hello
SHA-256 Hash: 2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824
Hash length: 64
```

### Concepts practiced

- Accepting user input
- Encoding text to bytes with UTF-8
- Working with the built-in `hashlib` module
- Understanding deterministic hashes and hexadecimal output

SHA-256 produces a one-way digest; it does not encrypt text. Avoid entering passwords or other sensitive information into this demonstration.

## Project structure

```text
python-practice/
├── hashing_sha256.py
├── projects/
│   ├── sales-etl/
│   └── weather-ai-pipeline/
└── README.md
```

## Next steps

- Practice reusable functions and tests
- Explore Python file handling, CSV parsing, and data validation
- Extend the sales ETL learning project with new transformations and SQL joins

[Return to my GitHub profile](https://github.com/raghunath-engineer)
