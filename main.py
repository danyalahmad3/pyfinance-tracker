#!/usr/bin/env python3
"""
main.py
-------
Entry point for the PyFinance Tracker CLI.

Usage examples:
    python main.py add-account "Main Checking" --type checking --balance 1000
    python main.py add-transaction 1 250.00 --type expense --category groceries
    python main.py list-transactions --account-id 1
    python main.py report --type summary
    python main.py export transactions.csv --format csv
"""

from pyfinance.cli import main

if __name__ == "__main__":
    main()
