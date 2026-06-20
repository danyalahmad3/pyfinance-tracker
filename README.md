# PyFinance Tracker

A personal finance management CLI built in pure Python — no external
dependencies, just the standard library (`sqlite3`, `argparse`, `csv`,
`json`). Track accounts, log income/expenses, and generate spending
reports straight from your terminal.

## Features

- **Multiple accounts** — checking, savings, credit, cash, investment
- **Transaction ledger** — every income/expense is tied to an account and automatically updates its balance
- **Atomic balance updates** — adding or deleting a transaction updates the account balance in the same database transaction, so the two can never drift out of sync
- **Filtering** — query transactions by account, category, or date range
- **Reports**
  - summary (total income / expenses / net)
  - category breakdown (where your money goes)
  - monthly trend (income vs. expenses over time)
  - single-month summary
- **Export** to CSV or JSON
- **21 unit tests** covering the database layer and analytics module

## Project structure

```
pyfinance-tracker/
├── main.py                 # CLI entry point
├── pyfinance/
│   ├── __init__.py
│   ├── models.py           # Account / Transaction dataclasses + enums
│   ├── database.py         # SQLite persistence layer
│   ├── analytics.py        # Pure reporting/aggregation functions
│   └── cli.py               # argparse-based command line interface
├── tests/
│   ├── test_database.py
│   └── test_analytics.py
├── requirements.txt
└── README.md
```

## Installation

```bash
git clone https://github.com/<your-username>/pyfinance-tracker.git
cd pyfinance-tracker
# No external dependencies — just Python 3.9+
```

## Usage

```bash
# Create an account
python main.py add-account "Main Checking" --type checking --balance 1000

# List accounts
python main.py list-accounts

# Record transactions
python main.py add-transaction 1 250.50 --type expense --category groceries --description "Weekly shop"
python main.py add-transaction 1 2000 --type income --category salary --description "June paycheck"

# List transactions (with optional filters)
python main.py list-transactions --account-id 1
python main.py list-transactions --category groceries --start-date 2026-01-01 --end-date 2026-01-31

# Reports
python main.py report --type summary
python main.py report --type category
python main.py report --type trend
python main.py report --type monthly --year 2026 --month 6

# Export
python main.py export transactions.csv --format csv
python main.py export transactions.json --format json
```

By default everything is stored in `finance.db` in the current
directory. Use `--db path/to/file.db` to point at a different database.

## Running tests

```bash
python -m unittest discover -v
```

All 21 tests should pass.

## Design notes

- **Dataclasses + Enums** (`models.py`) keep account/transaction types
  validated and self-documenting, without pulling in Pydantic.
- **Database layer** wraps every write in an explicit SQLite transaction
  via a context manager, so a crash mid-write can't leave an account
  balance inconsistent with its transaction history.
- **Analytics functions are pure** — they take a list of `Transaction`
  objects and return plain dicts/tuples, with no database access. That
  makes them trivial to unit test and easy to reuse (e.g., in a future
  web dashboard) without touching SQL.

## Possible extensions

- Recurring transactions / scheduled bills
- Multi-currency support
- A small Flask/FastAPI front-end on top of the existing `database.py` and `analytics.py` modules
- Budget alerts via the existing `budget_status()` analytics function

## License

MIT — feel free to use this as a learning reference or starting point.
